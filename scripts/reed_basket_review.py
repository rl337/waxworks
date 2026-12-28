"""Directed basket and stone comparisons in a central UHD crop."""

import json
from dataclasses import asdict
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from bench_bee_sequence import Board
from reed_lens import defocus, resolve_depth, tone_map
from soil_litter import river_pebble

from waxworks.environment.bumblebee import basket_load
from waxworks.rendering.detail_transition import compare_transition
from waxworks.rendering.macro_surface import SurfaceFootprint


def review(*, stone=False):
    out = bt.OUT / "review-3-3" / ("stone" if stone else "basket")
    out.mkdir(parents=True, exist_ok=True)
    V = bt.V
    bee = object.__new__(bt.Take if stone else Board)
    bee.n = bt.native()
    x, y, z = np.eye(3)
    part = basket_load("hind/", -z, z, x, y, z, 0.6, 1)
    xyz = part.triangles
    if stone:
        xyz, normals = river_pebble(16, 0.65, np.zeros(3), x, y, z)
        radius = np.linalg.norm(xyz - xyz.mean((0, 1)), axis=-1).max()
    sun = V(*bt.normalize(np.array([0.4, 0.72, 0.5])))
    rgb = np.empty((1280, 1280, 3), "f")
    depth = np.empty((1280, 1280), "f")
    results = []

    def frame(scale, held=None):
        start = perf_counter()
        d = 3840 / (edge * (2 if rack else scale))
        eye = xyz.mean((0, 1)) + y * d
        rgb.fill(0.04)
        depth.fill(1e8)
        v = bt.View(
            1280,
            1280,
            V(*eye),
            V(-1, 0, 0),
            V(0, 0, 1),
            V(0, -1, 0),
            sun,
            sun,
            7680,
            1,
            0.14,
            0,
            0,
            0,
            rgb.ctypes.data,
            depth.ctypes.data,
        )
        v.focus = 1 / (1 / d + 2 / 3840 / scale) if rack else d
        v.pupil = 2 if rack else 0
        bee.view = v
        if stone:
            # Solve for the nearest point of the sphere in resolved_radius.
            v.focus = 1 / (1 / (d - radius) + 4 / 7680 / scale)
            focus = v.focus
            if held is not None:
                v.focus = held
            bee.draw_pebbles(xyz[None], normals, [0.24, 0.19, 0.16], keys=[2])
            v.focus = focus
        else:
            if held is not None:
                v.detail_density = held
            bee.worker_surface(part, xyz, part.colors, 1)
        im = defocus(
            bee.n,
            cv2.resize(rgb, (640, 640), interpolation=cv2.INTER_AREA),
            resolve_depth(depth, (640, 640)),
            v.focus,
            3840,
            pupil=v.pupil,
            view=v,
        )
        return (
            tone_map(im[64:-64, 64:-64]),
            v.focus if stone else SurfaceFootprint.project(xyz, eye, v, 2).density,
            perf_counter() - start,
        )

    for pitch in (12, 28, 36, 44, 68, 101, 164) if stone else (1, 1.5, 2):
        edge = pitch / (2 * radius) if stone else pitch / 0.022
        for rack in (True,) if stone else (False, True):
            a, lo, t = frame(0.99)
            b, hi, u = frame(1.01)
            c, _, _ = frame(1.01, lo)
            d, _, _ = frame(0.99, hi)
            cv2.imwrite(
                str(out / f"{pitch}-{rack}.png"), np.hstack([a, b, c])[:, :, ::-1]
            )
            for reverse, e in enumerate(
                (compare_transition(a, b, a, c), compare_transition(b, a, b, d))
            ):
                row = dict(
                    pitch=pitch,
                    rack=rack,
                    reverse=reverse,
                    seconds=[t, u],
                    passed=e.passes(),
                    **asdict(e),
                )
                results.append(row)
                print(row, flush=True)
    (out / "report.json").write_text(json.dumps(results, indent=2) + "\n")
    return all(r["passed"] for r in results)


if __name__ == "__main__":
    raise SystemExit(not all([review(), review(stone=True)]))
