"""Private production Git history must remain outside the shared repository."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True,
                          capture_output=True, text=True).stdout


def test_private_sources_are_trackable_only_in_local_repository(tmp_path):
    git(tmp_path, 'init', '-b', 'main')
    (tmp_path / '.gitignore').write_bytes((ROOT / '.gitignore').read_bytes())
    private = tmp_path / 'local-assets'
    private.mkdir()
    git(private, 'init', '-b', 'main')
    files = [
        'local-assets/README.md',
        'local-assets/meshes/cup/mesh.obj',
        'local-assets/shaders/metal/shader.glsl',
        'local-assets/textures/metal/grain.png',
        'local-assets/decals/label/decal.json',
        'assets/shared-cup/mesh.obj',
        'examples/study/scene.json',
        'tests/fixtures/mesh.json',
        'build/assets/study/preview.html',
        'projects/existing/source.json',
    ]
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('test source\n')
    ignored = git(tmp_path, 'check-ignore', '--no-index', *files).splitlines()
    assert set(ignored) == set(files[:5] + files[8:])
    git(tmp_path, 'add', '.')
    staged = set(git(tmp_path, 'diff', '--cached', '--name-only').splitlines())
    assert staged == {'.gitignore', *files[5:8]}
    assert not any(line.startswith('160000') for line in git(tmp_path, 'ls-files', '--stage').splitlines())
    git(private, 'add', 'meshes', 'shaders', 'textures', 'decals')
    assert set(git(private, 'diff', '--cached', '--name-only').splitlines()) == {
        name.removeprefix('local-assets/') for name in files[1:5]
    }
    assert git(private, 'remote') == ''
