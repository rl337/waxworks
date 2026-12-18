"""UHD inspection of remaining leaf tissue and opaque veins in the seed bed."""

import json
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from reed_lens import defocus, resolve_depth, tone_map
from soil_litter import LitterDetail, litter
from soil_macro import soil

from waxworks.rendering.detail_transition import compare_transition


def review(kind="leaf"):
    out = bt.OUT / "review-3-6" / kind
    out.mkdir(parents=True, exist_ok=True)
    centres, off, _ = soil(np.empty(0))
    spans = []
    ids, tri, tint, _ = litter(
        centres, off, organic_only=True, spans=spans, detail=LitterDetail(decay=0.8)
    )
    assert [x[0] for x in spans[:3]] == ["twig", "membrane", "leaf"]
    first = {"leaf": 1, "twig": 0, "root": 3}[kind]
    selected = spans[first : first + (2 if kind == "leaf" else 1)]
    assert selected[-1][0] == kind
    start = sum(x[1] for x in spans[:first])
    count = sum(x[1] for x in selected)
    piece = slice(start, start + count)
    points = tri[piece] + centres[ids[piece], None, :]
    center = points[: selected[0][1]].mean((0, 1))
    board = object.__new__(bt.Take)
    board.n = bt.native()
    V = bt.V
    records = []

    def frame(wet, back, level=None, scale=None, held=None):
        begin = perf_counter()
        w, h = (7680, 4320) if scale is None else (1280, 1280)
        rgb = np.full((h, w, 3), 0.04, "f")
        depth = np.full((h, w), 1e8, "f")
        d = (
            5
            if scale is None
            else 3840 * {"twig": 0.045, "root": 0.018, "leaf": 0.032}[kind] / 3
        )
        eye = center + np.array([0, 0, d])
        sun = V(*bt.normalize(np.array([0.5, 0.2, back])))
        v = bt.View(
            w,
            h,
            V(*eye),
            V(1, 0, 0),
            V(0, 1, 0),
            V(0, 0, -1),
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
        v.focus = d if scale is None else 1 / (1 / d + 3 / 3840 / scale)
        v.pupil = 0.01 if scale is None else 2
        if level is not None:
            v.detail_density = level
        if held is not None:
            v.focus = 1 / (1 / d + 3 / 3840 / held)
        board.view = v
        faces, payload = board.draw_litter(
            selected, np.ones(count, bool), points, tint[piece], 2
        )
        if held is not None:
            v.focus = 1 / (1 / d + 3 / 3840 / scale)
        size = w // 2, h // 2
        z = resolve_depth(depth, size)
        im = tone_map(
            defocus(
                board.n,
                cv2.resize(rgb, size, interpolation=cv2.INTER_AREA),
                z,
                v.focus,
                3840,
                pupil=v.pupil,
            )
        )
        if scale is not None:
            return im[64:-64, 64:-64]
        records.append(
            dict(
                wet=wet,
                back=back,
                level=level,
                seconds=perf_counter() - begin,
                faces=faces,
                payload_bytes=payload,
                mean=float(im[z < 1e6].mean()),
            )
        )
        cv2.imwrite(str(out / f"{wet}-{back}-{level}.png"), im[:, :, ::-1])
        return im

    for wet in (0, 0.5, 1):
        for back in (1, -1):
            frame(wet, back, 0)
            assert np.array_equal(frame(wet, back), frame(wet, back, 1000))
    for edge in (1, 1.5, 2):
        lo, hi = 0.99 * edge, 1.01 * edge
        a, b = frame(1, -1, scale=lo), frame(1, -1, scale=hi)
        for e in (
            compare_transition(a, b, a, frame(1, -1, scale=hi, held=lo)),
            compare_transition(b, a, b, frame(1, -1, scale=lo, held=hi)),
        ):
            records.append(
                dict(edge=edge, passed=e.passes(), peak=e.peak, rms=e.residual)
            )
    (out / "report.json").write_text(json.dumps(records, indent=2) + "\n")
    print(records, flush=True)
    return all(r.get("passed", True) for r in records)


if __name__ == "__main__":
    raise SystemExit(not all([review(k) for k in ("leaf", "twig", "root")]))
