"""Render a constant-surface material study through DI; optionally compare real Metal.

Run from an installed checkout with Python 3.12. Output is confined to build/ by
its default; no reference images or external assets are loaded. Native inspection
explicitly removes procedural grain from the existing material definitions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from dataclasses import replace
from pathlib import Path
from time import perf_counter

from waxworks.assets.container_look import container_look
from waxworks.assets.meta_object import camera_parameters
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh_preview.container_mesh import lathe
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.render_contract import (
    RenderRequest,
    RenderService,
    RenderUnavailable,
)


def study_request(role='glass', size=128):
    """Return a fixed 100 mm sphere, perspective camera, constant authored colour/PBR."""
    look = container_look()
    shaders = tuple(replace(s, texture_id='', parameters=tuple(
        replace(p, default=0.) if p.name == 'bump' else p for p in s.parameters)) for s in look.shaders)
    camera = replace(look.camera, parameters=camera_parameters(
        lens_mm=45, location=(0, -.23, .09), target=(0, 0, .05)))
    look = replace(look, textures=(), shaders=shaders, camera=camera)
    profile = [(0, 0)] + [(.05*math.sin(math.pi*i/16), .05*(1-math.cos(math.pi*i/16))) for i in range(1, 16)] + [(0, .1)]
    return RenderRequest((lathe('study', role, profile, 24),), look, size, size, max_seconds=30.)


class ReferenceConfig(WaxworksConfig):
    """Explicit CPU selection for the comparison baseline and offline checks."""

    def get_renderer_class(self):
        """Return the deterministic reference implementation."""
        return PythonRenderer


def main():
    """Write cold/warm timings, PNGs and optional cross-backend image differences."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metal', action='store_true', help='Also require real Metal rendering and parity')
    parser.add_argument('--output', type=Path, default=Path('build/render-study'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {'schema': 'waxworks.render-study/1', 'host': platform.platform(),
              'quality': '128px constant surfaces, headlight, nearest-surface transparency',
              'acceptance': {'pixel_mean_absolute_error': 1., 'fraction_channels_over_8': .01,
                             'cpu_seconds': 30., 'metal_cold_seconds': 30., 'metal_warm_seconds': 5.},
              'seed': 0, 'animation_time_seconds': 0,
              'peak_memory': 'not measured; work bounded to 64M pixel-triangle operations',
              'visual_review': 'pending', 'samples': []}
    report['source_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in Path('src/waxworks/rendering').glob('*') if p.is_file()}
    cpu = build_injector(ReferenceConfig()).inject(RenderService)
    metal = build_injector(WaxworksConfig()).inject(RenderService) if args.metal else None
    failed = False
    for role in ('glass', 'amber', 'steel'):
        request = study_request(role)
        reference = PythonRenderer().render(request)
        for backend, service in [('python', cpu), *([('metal', metal)] if metal else [])]:
            for run in range(3):
                try:
                    result = service.render(request)
                except RenderUnavailable as exc:
                    report['metal_unavailable'] = str(exc)
                    failed = True
                    break
                encode_start = perf_counter()
                png = result.png_bytes()
                encode_seconds = perf_counter()-encode_start
                path = args.output / f'{role}-{backend}-{run}.png'
                path.write_bytes(png)
                delta = [abs(a-b) for a, b in zip(reference.rgba, result.rgba, strict=True)]
                mae = sum(delta)/len(delta)
                fraction = sum(d > 8 for d in delta)/len(delta)
                budget = 5. if backend == 'metal' and run else 30.
                passed = mae <= 1. and fraction <= .01 and result.timings['total']+encode_seconds <= budget
                failed |= not passed
                report['samples'].append({'role': role, 'backend': backend, 'device': result.device,
                                          'run': run, 'pipeline_state': 'cold' if role == 'glass' and run == 0 else 'warm', 'timings': result.timings, 'encode': encode_seconds,
                                          'mae': mae, 'fraction_over_8': fraction, 'passed': passed,
                                          'sha256': hashlib.sha256(png).hexdigest()})
    (args.output/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(args.output/'report.json')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
