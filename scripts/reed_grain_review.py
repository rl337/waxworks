"""Register a diagnostic relief mesh against the native painted mineral bed."""

import ctypes as ct
import json
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from reed_lens import defocus, resolve_depth, tone_map

from waxworks.environment.pimpernel import grid
from waxworks.rendering.detail_transition import compare_transition

IDS = (89628, 90402, 90999)


def chip(native, index):
    """Invert the cubic footprint along rays and retain the painted mineral key."""
    row = np.empty(9, "f")
    native.chip_frame(index, ct.c_void_p(row.ctypes.data))
    x, y, r, aspect, c, s, bevel, tone, key = row
    theta = np.arange(40) * np.pi / 20
    u, v = np.cos(theta), np.sin(theta)
    b = bevel * u * v * (u - v)
    radius = np.ones_like(b)
    for _ in range(6):
        radius -= (radius**2 * (1 + b * radius) - 1) / (2 * radius + 3 * b * radius**2)
    t = np.linspace(0.001, np.pi / 2, 13)[:, None]
    a = r * np.sin(t) * radius * u
    d = r * np.sin(t) * radius * v / aspect
    points = np.stack(
        [
            x + a * c - d * s,
            y + a * s + d * c,
            np.broadcast_to(0.32 * r * np.cos(t), a.shape),
        ],
        axis=-1,
    )
    normals = np.cross(
        np.gradient(points, axis=0), np.roll(points, -1, 1) - np.roll(points, 1, 1)
    )
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    faces = grid(13, 40, True)
    return (
        points.reshape(-1, 3)[faces],
        np.rint(127 * normals.reshape(-1, 3)[faces]).astype("i1"),
        int(key),
        row,
    )


def review(*, shoulder=False):
    out = bt.OUT / "review-3-5" / "grains"
    if shoulder:
        out = bt.OUT / "review-3-12" / "grains"
    out.mkdir(parents=True, exist_ok=True)
    board = object.__new__(bt.Take)
    board.n = bt.native()
    chips, normals, keys, rows = map(np.asarray, zip(*(chip(board.n, i) for i in IDS)))
    ground = np.array(
        [
            [x, y, 0, 0.408, 0.274, 0.169, 0, 0, 1, 0, 0, 0]
            for y in (-3, 3)
            for x in (-3, 3)
        ],
        "f",
    )
    target = np.array([-1.177, -0.278, 0.0])
    if shoulder:
        # Inverse of the outer layer's tangent transform, one tile west.
        rotate = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
        offset = 3 * 0.0028 * 1024 * np.array([0.6, -0.8, 0])
        chips = 3 * (chips @ rotate) + offset
        normals = (normals @ rotate).astype("i1")
        target = 3 * (target @ rotate) + offset
        ground[:, :3] += target
    V = bt.V
    records = []

    def frame(wet, mesh, span, blur, held=None, shift=0, full=True, shadow=False):
        start = perf_counter()
        w, h = (7680, 4320) if full else (1280, 1280)
        rgb = np.zeros((h, w, 3), "f")
        depth = np.full((h, w), 1e8, "f")
        sun = V(*bt.normalize(np.array([0.15, 0.85, 0.45])))
        sine, cosine = (0.6, 0.8) if shoulder else (0, 1)
        eye = V(*(target + [shift, -sine * span, cosine * span]))
        view = bt.View(
            w,
            h,
            eye,
            V(1, 0, 0),
            V(0, cosine, sine),
            V(0, sine, -cosine),
            sun,
            sun,
            7680,
            1,
            wet,
            0,
            0,
            0,
            rgb.ctypes.data,
            depth.ctypes.data,
        )
        view.focus = span / 1.25
        view.pupil = 8 * (blur if held is None else held)
        board.view = view
        bed = ground.copy()
        if shoulder and full:
            # Keep all four corners ahead of the oblique near plane.
            bed[:, :3] = target + .3 * (ground[:, :3] - target)
        board.n.terrain(ct.byref(view), 2, 2, bed.ctypes.data)
        assert depth.max() < 100
        view.pupil = 8 * blur
        if mesh:
            board.draw_pebbles(chips, normals, [0.34, 0.22, 0.14], keys=keys)
        size = w // 2, h // 2
        z = resolve_depth(depth, size)
        linear = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        if shadow:
            mask = np.zeros_like(z)
            view.w, view.h, view.f = *size, 3840
            view.depth = z.ctypes.data
            board.n.shadows(ct.byref(view), mask.ctypes.data)
            linear *= 1 - 0.49 * bt.shadow_filter(mask, 1.45)[..., None]
        im = tone_map(
            defocus(
                board.n,
                linear,
                z,
                view.focus,
                3840,
                pupil=view.pupil,
            )
        )
        return im, z, perf_counter() - start

    for wet in (0, 0.5, 1):
        for blur in (0, 0.005):
            span = 0.96 if shoulder else 0.32
            a, za, ta = frame(wet, False, span, blur)
            b, zb, tb = frame(wet, True, span, blur)
            mask = zb < za - 1e-5
            assert mask.any()
            for name, im in [("paint", a), ("mesh", b)]:
                cv2.imwrite(str(out / f"{name}-{wet}-{blur}.png"), im[:, :, ::-1])
            outside = cv2.dilate(mask.astype("uint8"), np.ones((7, 7), "uint8")) == 0
            delta = cv2.absdiff(a, b)
            record = dict(
                wet=wet,
                blur=blur,
                seconds=[ta, tb],
                paint=float(a[mask].mean()),
                mesh=float(b[mask].mean()),
                height=float((za - zb).max()),
                outside=int(delta[outside].max()),
                mae=float(delta[mask].mean()),
            )
            if not blur:
                shaded = frame(wet, True, span, blur, shadow=True)[0]
                loss = cv2.subtract(b, shaded)
                record["receiver_peak"] = int(loss[~mask].max())
                record["receiver_pixels"] = int(np.any(loss[~mask], axis=1).sum())
                cv2.imwrite(str(out / f"contact-{wet}.png"), shaded[:, :, ::-1])
            records.append(record)
            print(record, flush=True)
    for pitch in (
        (0.003, 0.009, 0.013, 0.0195, 0.03) if shoulder else (0.003, 0.008, 0.013)
    ):
        lo, hi = 0.99 * pitch, 1.01 * pitch

        def sample(b, held=None):
            return frame(
                0.5,
                True,
                6 * (b / pitch),
                b,
                held,
                shift=(b / pitch - 1) * 0.08,
                full=False,
            )[0][64:-64, 64:-64]

        a, b = sample(lo), sample(hi)
        for reverse, e in enumerate(
            [
                compare_transition(a, b, a, sample(hi, lo)),
                compare_transition(b, a, b, sample(lo, hi)),
            ]
        ):
            records.append(
                dict(
                    pitch=pitch,
                    reverse=reverse,
                    passed=e.passes(),
                    peak=e.peak,
                    rms=e.residual,
                )
            )
            print(records[-1], flush=True)
    (out / "report.json").write_text(json.dumps(records, indent=2) + "\n")
    return all(r.get("passed", True) for r in records)


if __name__ == "__main__":
    raise SystemExit(not review())
