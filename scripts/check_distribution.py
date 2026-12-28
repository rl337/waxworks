"""Check the built wheel's entry point and resources away from the checkout."""

from __future__ import annotations

import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    wheel = max((root / "build/dist").glob("waxworks-*.whl"), key=lambda p: p.stat().st_mtime)
    sdist = max((root / "build/dist").glob("waxworks-*.tar.gz"), key=lambda p: p.stat().st_mtime)
    with tarfile.open(sdist) as archive:
        names = {name.split("/", 1)[1] for name in archive.getnames() if "/" in name}
        assert {"LICENSE", "LICENSE-ASSETS.md"} <= names
        assert "tests/fixtures/parameterized_assets/desk_lamp_defaults.json" in names
        assert "docs/requirements/development-workflow.md" in names
        assert ".cursor/skills/development-lifecycle/SKILL.md" in names
        assert not any(name.startswith(("local-assets/", "projects/")) for name in names)
        assert not any("human_pose_extract" in name or "pose_extract.py" in name for name in names)
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        for license_name in ("LICENSE", "LICENSE-ASSETS.md"):
            member = next(name for name in names if name.endswith(".dist-info/licenses/" + license_name))
            assert archive.read(member) == (root / license_name).read_bytes()
        assert not any(name.startswith(("local-assets/", "projects/")) for name in names)
        for resource in (
            "waxworks/py.typed",
            "waxworks/asset_pack/LICENSE",
            "waxworks/asset_pack/LICENSE-ASSETS.md",
            "waxworks/mesh_preview/container_viewer.html",
            "waxworks/mesh_preview/material_renderer.js",
        ):
            assert resource in names, resource
        assert not any(name.startswith("smithy/") or "mcp_server" in name
                       or "human_pose_extract" in name or "pose_extract.py" in name for name in names)
    with tempfile.TemporaryDirectory(prefix="waxworks-wheel-") as temporary:
        work = Path(temporary)
        target = work / "installed"
        env = {k: v for k, v in os.environ.items() if not k.startswith(("MECHA_", "PYTHON"))}
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--no-deps", "--no-index",
             "--target", str(target), str(wheel)],
            cwd=work, env=env, check=True, capture_output=True, text=True,
        )
        smoke = '''
import json
import sys
from pathlib import Path
from importlib.metadata import distributions
sys.path.insert(0, sys.argv[1])
import waxworks
from waxworks.cli import main
from waxworks.commands import ROOT_COMMANDS
assert "pose-extract" not in ROOT_COMMANDS
from waxworks.paths import repo_root
assert Path(waxworks.__file__).is_relative_to(Path(sys.argv[1]))
assert repo_root() == Path.cwd()
dist = next(d for d in distributions(path=[sys.argv[1]]) if d.metadata['Name'] == 'waxworks')
assert dist.metadata['License-Expression'] == 'MIT'
assert 'pose' not in dist.metadata.get_all('Provides-Extra', [])
assert not any(name in requirement.lower() for requirement in (dist.requires or [])
               for name in ('mediapipe', 'opencv'))
# NumPy is explicitly scoped to CSG/surface/dev extras, never a pose dependency
# or an eager import of the default CLI. Preserve the original default boundary.
from packaging.requirements import Requirement
optional = [Requirement(r) for r in (dist.requires or [])
            if Requirement(r).name.lower() in ('numpy', 'manifold3d')]
assert {r.name.lower() for r in optional} == {'numpy', 'manifold3d'}
assert all(r.marker and not r.marker.evaluate({'extra': ''}) for r in optional)
assert all(r.marker.evaluate({'extra': 'csg'}) or r.marker.evaluate({'extra': 'dev'})
           or (r.name.lower() == 'numpy' and r.marker.evaluate({'extra': 'surface'}))
           for r in optional)
assert any(r.name.lower() == 'numpy' and r.marker.evaluate({'extra': 'surface'}) for r in optional)
assert not any(r.name.lower() == 'manifold3d' and r.marker.evaluate({'extra': 'surface'}) for r in optional)
assert 'numpy' not in sys.modules and 'manifold3d' not in sys.modules
entries = {e.name: e for e in dist.entry_points if e.group == 'console_scripts'}
assert set(entries) == {'waxworks'}, entries
sys.argv = ['waxworks', 'info']
try:
    entries['waxworks'].load()()
except SystemExit as exc:
    assert exc.code == 0, exc.code
assert main(['assets', 'preview-containers', '--output', 'build/preview']) == 0
payload = json.loads(Path('build/preview/container_meshes.json').read_text())
assert payload['schema'] == 'waxworks.mesh_preview/1'
assert len(payload['assets']) == 6
html = Path('build/preview/index.html').read_text()
assert '__MESH_DATA__' not in html and '__MATERIAL_RENDERER__' not in html
assert len(list(Path('build/preview').glob('*.obj'))) == 6
assert main(['assets', 'build-pack', '--segments', '12', '--output', 'build/pack.zip']) == 0
import zipfile
with zipfile.ZipFile('build/pack.zip') as pack:
    assert len([n for n in pack.namelist() if n.endswith('.glb')]) == 6
    assert b'CC BY 4.0' in pack.read('ATTRIBUTION.md')
'''
        result = subprocess.run(
            [sys.executable, "-I", "-c", smoke, str(target)],
            cwd=work, env=env, capture_output=True, text=True, timeout=60,
        )
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
    print("Wheel smoke passed: installed CLI, six OBJ meshes, viewer resources, local workspace.")


if __name__ == "__main__":
    from waxworks.cli import main as cli
    raise SystemExit(cli(["check", "distribution", *sys.argv[1:]]))
