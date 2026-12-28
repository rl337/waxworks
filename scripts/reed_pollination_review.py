"""UHD petal and landing comparisons, using local visit frame numbers."""

import ctypes as ct
import json
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from bench_seed import bloom_surface, draw_surface
from reed_lens import resolve_depth, shadow_filter, tone_map

from waxworks.environment import pimpernel_fruit as f

OUT = bt.OUT / "review-3-7"


def flowers():
    out = OUT / "flower"
    parts = list(f.reproductive(1, 5, np.zeros(12)))
    stem, x, y, z = f.flower_frame(1, 5)
    views = [
        (label, axis, span, center, parts, y, 0.4 * z - 0.8 * x + 0.3 * y)
        for label, axis, span, center in [
            ("top", z + 0.12 * x, 16, stem[-1]),
            ("side", x + 0.33 * z, 14, stem[-1] + z),
            ("eye", z + 0.65 * x, 5, stem[-1] + z),
        ]
    ]
    plates(out, views, (0, None, 1000))


def plates(out, views, levels):
    out.mkdir(parents=True, exist_ok=True)
    board = object.__new__(bt.Take)
    board.n = bt.native()
    V = bt.V
    records = []
    for label, axis, span, center, parts, y, light in views:
        front = -bt.normalize(axis)
        right = bt.normalize(np.cross(front, y))
        eye = center - front * span * 2
        sun = bt.normalize(light)
        for level in levels:
            start = perf_counter()
            rgb = np.full((4320, 7680, 3), 0.04, "f")
            depth = np.full(rgb.shape[:2], 1e8, "f")
            v = bt.View(
                7680,
                4320,
                V(*eye),
                V(*right),
                V(*np.cross(right, front)),
                V(*front),
                V(*sun),
                V(*sun),
                15360,
                1,
                0,
                0,
                0,
                0,
                rgb.ctypes.data,
                depth.ctypes.data,
            )
            board.view = v
            v.focus = 2 * span
            v.pupil = 0
            if level is not None:
                v.detail_density = level
            faces = 0
            for name, tri, col, *_ in parts:
                mesh = bloom_surface(name, tri, col, eye, sun, view=v, samples=2)
                if mesh is None:
                    board.draw(tri, col, 0.13)
                    faces += len(tri)
                else:
                    draw_surface(board.n, v, mesh)
                    faces += len(mesh)
            size = 3840, 2160
            d = resolve_depth(depth, size)
            linear = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
            v.w, v.h, v.f = 3840, 2160, 7680
            v.depth = d.ctypes.data
            mask = np.zeros_like(d)
            board.n.shadows(ct.byref(v), mask.ctypes.data)
            im = tone_map(linear * (1 - 0.38 * shadow_filter(mask, 1.8)[..., None]))
            cv2.imwrite(str(out / f"{label}-{level}.png"), im[:, :, ::-1])
            records.append(
                dict(
                    view=label, level=level, faces=faces, seconds=perf_counter() - start
                )
            )
            print(records[-1], flush=True)
    (out / "report.json").write_text(json.dumps(records, indent=2) + "\n")


def landing():
    from reed_exposure import wings
    from reed_production import visit_board

    out = OUT / "landing"
    out.mkdir(parents=True, exist_ok=True)
    board = visit_board((3840, 2160))
    wings(board, 1)
    for frame in (48, 200, 201, 202):
        image = board.render(frame / 24)
        cv2.imwrite(str(out / f"{frame}.png"), image[:, :, ::-1])


if __name__ == "__main__":
    from reed_macro_review import review

    flowers()
    landing()
    raise SystemExit(not review(petals=True))
