"""Exercise grain selection over the actual fork, even when off the film axis."""

import ctypes as ct

import bench_take as bt
import cv2
import numpy as np
from reed_lens import resolve_depth
from reed_terrain import BankDetail

from waxworks.rendering.detail_transition import compare_transition


def review():
    land = bt.Grassland()
    n = bt.native()
    bed = bt.ground(land)
    axis = bed[0, :, 0]
    patch = np.ascontiguousarray(
        bed[
            axis.searchsorted(7) : axis.searchsorted(11),
            axis.searchsorted(5) : axis.searchsorted(9),
        ]
    )
    detail = BankDetail(patch, land, None)
    V = bt.V
    sun = V(*bt.normalize(np.array([0.2, 0.9, 0.32])))

    def frame(spacing, blur, held=None):
        rgb = np.zeros((1024, 1024, 3), "f")
        z = np.full((1024, 1024), 1e8, "f")
        v = bt.View(
            1024,
            1024,
            V(6.76, 9, 12),
            V(1, 0, 0),
            V(0, 1, 0),
            V(0, 0, -1),
            sun,
            sun,
            13.5 / spacing,
            1,
            0,
            0,
            0,
            0,
            rgb.ctypes.data,
            z.ctypes.data,
        )
        v.focus = 12
        v.pupil = 16 * blur
        args = ct.byref(v), patch.shape[1], patch.shape[0], patch.ctypes.data
        detail.draw(n, args, 2, selector=held, view=v)
        assert z.max() < 20
        size = 512, 512
        linear = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        depth = resolve_depth(z, size)
        im = bt.tone_map(bt.defocus(n, linear, depth, v.focus, v.f / 2, pupil=v.pupil))
        return im, v

    passed = True
    for mode, values in [
        ("zoom", (0.00065, 0.001125, 0.0016)),
        ("focus", (0.006, 0.015, 0.024)),
    ]:
        for value in values:
            params = [
                (value * k, 0) if mode == "zoom" else (0.00054, value * k)
                for k in (0.99, 1.01)
            ]
            a, va = frame(*params[0])
            b, vb = frame(*params[1])
            for x, y, target, held in [(a, b, params[1], va), (b, a, params[0], vb)]:
                c, _ = frame(*target, held)
                err = compare_transition(x, y, x, c)
                print(mode, value, err, err.passes(), flush=True)
                passed &= err.passes()
    return passed


if __name__ == "__main__":
    raise SystemExit(not review())
