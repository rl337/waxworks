"""Build public documentation and execute its API/action examples and URL checks."""
from __future__ import annotations

import contextlib
import doctest
import importlib
import inspect
import io
import json
import pkgutil
import runpy
import shutil
import struct
import subprocess
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import waxworks
from waxworks import assets
from waxworks.cli import main as cli
from waxworks.commands import ROOT_COMMANDS

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build/docs'


class Targets(HTMLParser):
    """Collect generated HTML anchors and local hrefs."""

    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids[attrs['id']] += 1
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])


def command_paths():
    """Discover actual command groups and leaves, preventing CLI reference drift."""
    def walk(cls, prefix):
        path = [*prefix, cls.get_name()]
        yield path
        if hasattr(cls, 'get_subcommands'):
            for child in cls.get_subcommands():
                yield from walk(child, path)
    for cls in ROOT_COMMANDS.values():
        yield from walk(cls, [])


def check_sources():
    """Audit exported contracts and run every discovered package docstring example."""
    names = json.loads((ROOT / 'tests/fixtures/documentation-api.json').read_text())
    for name in assets.__all__:
        obj = getattr(assets, name)
        assert f'{obj.__module__}.{obj.__name__}' in names, f'Unlisted export: {name}'
    for name in names:
        module, attr = name.rsplit('.', 1)
        obj = getattr(importlib.import_module(module), attr)
        assert inspect.getdoc(obj), f'Missing docstring: {name}'
        if inspect.isclass(obj):
            for member, value in vars(obj).items():
                if member.startswith('_'):
                    continue
                if isinstance(value, (staticmethod, classmethod)):
                    value = value.__func__
                if inspect.isfunction(value):
                    assert value.__doc__, f'Missing method docstring: {name}.{member}'
    attempted = 0
    modules_with_examples = set()
    for info in pkgutil.walk_packages(waxworks.__path__, 'waxworks.'):
        module = importlib.import_module(info.name)
        failed, count = doctest.testmod(module, optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE)
        assert failed == 0, f'Doctests failed: {info.name}'
        attempted += count
        if count:
            modules_with_examples.add(info.name)
    required = {'waxworks.assets.meta_object', 'waxworks.assets.minimalist_office_look',
                'waxworks.assets.compile_foundry_request', 'waxworks.mesh_preview.container_preview'}
    assert required <= modules_with_examples, required - modules_with_examples
    print(f'Checked {len(names)} API/action contracts and {attempted} source doctest examples.')


def check_html(html):
    """Check retained targets and every local HTML/document link in the built site."""
    pages = {}
    for path in html.rglob('*.html'):
        parsed = Targets()
        parsed.feed(path.read_text())
        pages[path.relative_to(html).as_posix()] = parsed
    inventory = json.loads((ROOT / 'tests/fixtures/documentation-urls.json').read_text())
    for name, anchors in inventory.items():
        assert name in pages, f'Missing page: {name}'
        for anchor in anchors:
            assert pages[name].ids[anchor] == 1, f'Missing/duplicate anchor: {name}#{anchor}'
    base = 'https://rl337.org/waxworks/'
    for name, page in pages.items():
        for href in page.links:
            canonical = href.startswith(base)
            parsed = urlsplit(href[len(base):] if canonical else href)
            if parsed.scheme or parsed.netloc:
                continue
            destination = ((html if canonical else (html / name).parent) / unquote(parsed.path)).resolve() if parsed.path else html / name
            if destination.is_dir():
                destination /= 'index.html'
            assert destination.is_relative_to(html.resolve()), href
            assert destination.exists(), f'Broken link in {name}: {href}'
            if parsed.fragment and destination.suffix == '.html':
                target = destination.relative_to(html).as_posix()
                assert unquote(parsed.fragment) in pages[target].ids, f'Broken fragment: {name}: {href}'
    print(f'Checked {len(pages)} pages and retained URL inventory.')


def main(source_only=False):
    """Run full checks; --source-only is diagnostic and never a deployment gate."""
    check_sources()
    if source_only:
        return
    source = BUILD / 'source'
    html = BUILD / 'html'
    for path in (source, html):
        if path.exists():
            shutil.rmtree(path)
    shutil.copytree(ROOT / 'docs/sphinx', source)
    build_gallery = runpy.run_path(str(ROOT / "scripts/build_gallery.py"))["build_gallery"]
    gallery_ids = build_gallery(source)
    assert gallery_ids == {a.asset_id for a in assets.builtin_catalog().assets}
    sections = ['CLI reference\n=============\n\nGenerated from the installed public parser; no copied option lists.\n']
    for path in command_paths():
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                cli([*path, '--help'])
            except SystemExit as error:
                assert error.code == 0
        title = 'waxworks ' + ' '.join(path)
        sections.append('\n' + title + '\n' + '-' * len(title) + '\n\n::\n\n' + '\n'.join('   ' + line for line in output.getvalue().splitlines()) + '\n')
    (source / 'cli.rst').write_text('\n'.join(sections))
    example = runpy.run_path(str(ROOT / 'docs/sphinx/examples/preview_containers.py'))
    page = example['main'](BUILD / 'examples/containers')
    data = json.loads((page.parent / 'container_meshes.json').read_text())
    assert len(list(page.parent.glob('*.obj'))) == len(data['assets']) == 6
    assert data['schema'] == 'waxworks.mesh_preview/1'
    assert '__MESH_DATA__' not in page.read_text() and '__MATERIAL_RENDERER__' not in page.read_text()
    for obj in page.parent.glob('*.obj'):
        text = obj.read_text()
        assert '\nv ' in text and '\nf ' in text, obj
    regional = runpy.run_path(str(ROOT / 'docs/sphinx/examples/region_edit.py'))
    regional_output = regional['main'](BUILD / 'examples/region-edit')
    before = json.loads((regional_output / 'before.json').read_text())
    after = json.loads((regional_output / 'after.json').read_text())
    region_review = json.loads((regional_output / 'review.json').read_text())
    selected_ids = set(region_review['selected_vertices'])
    assert len(selected_ids) == 25
    assert set(before['vertex_sets']['bottom']) == selected_ids
    assert set(after['vertex_sets']['bottom']) == set(after['vertex_sets']['edited']) == selected_ids
    assert before['triangles'] == after['triangles'] and len(after['triangles']) == 96
    assert all(before['vertices'][i] == after['vertices'][i] for i in range(len(before['vertices'])) if i not in selected_ids)
    assert any(before['vertices'][i] != after['vertices'][i] for i in selected_ids)
    for version in ('before', 'after'):
        delivered = (regional_output / (version + '.glb')).read_bytes()
        assert delivered[:4] == b'glTF'
        json_size = struct.unpack_from('<I', delivered, 12)[0]
        gltf = json.loads(delivered[20:20 + json_size])
        assert set(gltf['meshes'][0]['extras']['waxworks_vertex_sets']['bottom']) == selected_ids
        for view in ('front', 'oblique', 'side'):
            assert (regional_output / (version + '-' + view + '.png')).read_bytes()[:8] == b'\x89PNG\r\n\x1a\n'
    assert all(v['backend'] == 'python' for v in region_review['views'])
    loop = runpy.run_path(str(ROOT / 'docs/sphinx/examples/loop_cut.py'))
    loop_output = loop['main'](BUILD / 'examples/loop-cut')
    original = json.loads((loop_output / 'before.json').read_text())
    inserted = json.loads((loop_output / 'inserted.json').read_text())
    assert len(original['vertices']) == 26 and len(inserted['vertices']) == 38
    assert inserted['vertices'][:26] == original['vertices']
    assert inserted['vertex_sets']['original'] == original['vertex_sets']['original']
    assert inserted['vertex_sets']['jaw_loop'] == list(range(26,38))
    assert '<svg ' in (loop_output / 'control-edges.svg').read_text()
    for state in ('before', 'inserted', 'shaped'):
        assert (loop_output / (state + '.glb')).read_bytes()[:4] == b'glTF'
        for view in ('front', 'oblique', 'side'):
            assert (loop_output / (state + '-' + view + '.png')).read_bytes()[:8] == b'\x89PNG\r\n\x1a\n'
    for builder, output in [('html', html), ('doctest', BUILD / 'doctest')]:
        subprocess.run([sys.executable, '-m', 'sphinx', '-E', '-a', '-W', '--keep-going', '-b', builder, str(source), str(output)], check=True)
    check_html(html)
    assert (html / '.nojekyll').exists()
    downloaded = list((html / '_downloads').glob('*/preview_containers.py'))
    assert len(downloaded) == 1
    assert downloaded[0].read_bytes() == (ROOT / 'docs/sphinx/examples/preview_containers.py').read_bytes()
    region_download = list((html / '_downloads').glob('*/region_edit.py'))
    assert len(region_download) == 1
    assert region_download[0].read_bytes() == (ROOT / 'docs/sphinx/examples/region_edit.py').read_bytes()
    loop_download = list((html / '_downloads').glob('*/loop_cut.py'))
    assert len(loop_download) == 1
    assert loop_download[0].read_bytes() == (ROOT / 'docs/sphinx/examples/loop_cut.py').read_bytes()
    print('Documentation checks passed: source, guides, actions, CLI, artifacts, URLs.')


if __name__ == '__main__':
    raise SystemExit(cli(['check', 'documentation', *sys.argv[1:]]))
