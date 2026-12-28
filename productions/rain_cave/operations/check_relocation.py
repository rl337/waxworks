"""Bounded copied-source relocation checks; never move real productions or render."""
import ast
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace


def main():
    root = repo_root()
    results = []
    with tempfile.TemporaryDirectory(prefix='waxworks-relocation-') as temp:
        workspace = Path(temp)
        env = dict(os.environ, MECHA_WORKSPACE=str(workspace), PYTHONDONTWRITEBYTECODE='1')
        env['PYTHONPATH'] = str(root/'src')
        destinations = {}
        for name, renamed in [('001_tasklight', 'renamed-light'), ('rain_cave', 'renamed-river')]:
            source = ProductionManager(ProductionWorkspace(root)).source({'001_tasklight':'first-light','rain_cave':'riverbed-resonance'}[name])
            destination = workspace/'local-assets/productions'/renamed
            shutil.copytree(source, destination, ignore=shutil.ignore_patterns('__pycache__', 'handoff*'))
            for file in destination.rglob('*.py'):
                ast.parse(file.read_text(), filename=str(file))
            destinations[name] = destination
        # Only a path fixture is needed: no audio decoding or GPU work is performed.
        score = workspace/'build/productions/riverbed-resonance/handoff-v5-camera'
        score.mkdir(parents=True); (score/'master.wav').write_bytes(b'path-fixture')
        kernel = workspace/'build/scenes/rain_cave/dielectric.glsl'
        kernel.parent.mkdir(parents=True)
        shutil.copy2(root/'build/scenes/rain_cave/dielectric.glsl', kernel)
        def run(name, command):
            result = subprocess.run([sys.executable, *command], cwd=workspace, env=env,
                                    capture_output=True, text=True, timeout=60)
            if result.returncode:
                raise RuntimeError(f'{name}: {result.stdout}\n{result.stderr}')
            results.append(name)
            return result.stdout.strip()
        light = destinations['001_tasklight']
        river = destinations['rain_cave']
        run('renamed-private-cli', ['-m', 'waxworks.cli', 'production', 'help'])
        run('renamed-label-dependencies', ['-c', f"import sys;sys.path.insert(0,{str(light)!r});import surface_label,masthead_tin;assert masthead_tin.LABEL.is_file()"])
        run('renamed-pipeline', [str(river/'native_pipeline/study.py'), '--help'])
        run('renamed-overnight', [str(river/'native_pipeline/overnight.py'), '--help'])
        run('renamed-watcher', [str(river/'operations/watcher.py'), '--help'])
        shader_code = "import sys,hashlib;sys.path.insert(0,{!r});import build_shader;print(hashlib.sha256(build_shader.build().read_bytes()).hexdigest())"
        shader_before = run('renamed-shader-build', ['-c', shader_code.format(str(river/'native'))])
        # Move only fixture sources to the shallower public root; source rights are not asserted.
        public = workspace/'productions/renamed-river'
        public.parent.mkdir();river.rename(public)
        run('public-cli', ['-m', 'waxworks.cli', 'production', 'help'])
        run('private-to-public-dependency', ['-c', f"import sys;sys.path.insert(0,{str(light)!r});import masthead_tin;assert '/productions/renamed-river/' in str(masthead_tin.LABEL)"])
        run('public-pipeline', [str(public/'native_pipeline/study.py'), '--help'])
        run('public-watcher', [str(public/'operations/watcher.py'), '--help'])
        run('public-overnight', [str(public/'native_pipeline/overnight.py'), '--help'])
        shader_after = run('public-shader-build', ['-c', shader_code.format(str(public/'native'))])
        assert shader_before == shader_after, 'Relocation changed generated shader bytes'
        results.append('identical-shader-bytes')
    report = root/'build/production-relocation-checks.json'
    report.write_text(json.dumps({'passed': results, 'scope': 'Copied-source imports and CLI startup; no GPU render or archived Submediant rebuild'}, indent=2)+'\n')
    print(report.read_text())


if __name__ == '__main__':
    main()
