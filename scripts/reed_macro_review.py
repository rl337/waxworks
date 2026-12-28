"""Paired UHD detail crossings, with the same lens and pose in each control."""

import json
from dataclasses import asdict

import bench_seed as seed
import bench_take as bt
import cv2
import numpy as np
from reed_lens import defocus, resolve_depth, tone_map

from waxworks.environment.pimpernel import coat
from waxworks.environment.pimpernel_fruit import reproductive
from waxworks.rendering.detail_transition import compare_transition
from waxworks.rendering.macro_surface import SurfaceFootprint


def review(*, petals=False):
    out = bt.OUT / ("review-3-7" if petals else "review-3-1") / "crossings"
    out.mkdir(parents=True, exist_ok=True)
    native = bt.native()
    w, h = 1280, 1280  # centred crop of the 2x UHD raster
    sun = bt.normalize(np.array([0.3, -0.55, 0.79]))
    V = bt.V
    rgb = np.empty((h, w, 3), "f")
    depth = np.empty((h, w), "f")
    results = []
    flower = next(o for o in reproductive(1, 5, np.zeros(12)) if o[0] == "bud1-anther0")
    cases = [
        (
            flower,
            [
                14 / 0.249,
                21 / 0.249,
                1.25 / 0.022,
                2.15 / 0.022,
                2 / 0.022,
                7 / 0.022,
                7.075 / 0.022,
                12 / 0.022,
                76.97,
                4.0 / 0.022,
                119.02,
                171.0,
                219.83,
                411.0,
                9.5 / 0.022,
            ],
        ),
        (coat(4, 1), [1 / 0.036, 2 / 0.036, 1 / 0.006, 2 / 0.006]),
    ]
    if petals:
        from waxworks.environment.meadow_macro import GLAND, PETAL

        flower = next(
            o for o in reproductive(1, 5, np.zeros(12)) if o[0] == "bud1-lobe0"
        )
        cases = [
            (
                flower,
                [
                    level / feature.pitch
                    for feature in (PETAL, GLAND)
                    for level in (feature.start, 1.5, feature.end)
                ],
            )
        ]
    for organ, edges in cases:
        name, tri, col, *_ = organ
        for edge in edges:
            for rack in (False, True):

                def frame(scale, held=None):
                    d = 3840 / (edge * (2 if rack else scale))
                    eye = tri.mean((0, 1)) + np.array([0, 0, d])
                    rgb.fill(0.04)
                    depth.fill(1e8)
                    v = bt.View(
                        w,
                        h,
                        V(*eye),
                        V(1, 0, 0),
                        V(0, 1, 0),
                        V(0, 0, -1),
                        V(*sun),
                        V(*sun),
                        7680,
                        1,
                        0,
                        0,
                        0,
                        0,
                        rgb.ctypes.data,
                        depth.ctypes.data,
                    )
                    v.focus = 1 / (1 / d + 2 / 3840 / scale) if rack else d
                    v.pupil = 2 if rack else 0
                    density = SurfaceFootprint.project(tri, eye, v, 2).density
                    if held:
                        v.detail_density, v.projected_density = held
                    if organ is flower:
                        meshes = [
                            seed.bloom_surface(
                                name, tri, col, eye, sun, view=v, samples=2
                            )
                        ]
                    else:
                        meshes = seed.seed_surfaces(
                            [organ], tri, sun, 4, d, np.eye(3), view=v, samples=2
                        )
                    for m in meshes:
                        m = np.ascontiguousarray(m, "f")
                        seed.draw_surface(native, v, m)
                    roi = np.s_[:, :]
                    if depth[roi].min() > 1e6:
                        raise ValueError(name)
                    size = (640, 640)
                    im = defocus(
                        native,
                        cv2.resize(rgb, size, interpolation=cv2.INTER_AREA),
                        resolve_depth(depth, size),
                        v.focus,
                        3840,
                        pupil=v.pupil,
                        view=v,
                    )
                    return tone_map(im[64:-64, 64:-64]), (density, 3840 / d)

                a, lo = frame(0.99)
                b, hi = frame(1.01)
                c, _ = frame(1.01, lo)
                e, _ = frame(0.99, hi)
                key = f"{name}-{'focus' if rack else 'zoom'}-{edge:.2f}"
                cv2.imwrite(str(out / (key + ".png")), np.hstack([a, b, c])[:, :, ::-1])
                for direction, err in enumerate(
                    [compare_transition(a, b, a, c), compare_transition(b, a, b, e)]
                ):
                    row = dict(
                        case=key,
                        reverse=bool(direction),
                        passed=err.passes(),
                        **asdict(err),
                    )
                    results.append(row)
                    if not err.passes():
                        print(row, flush=True)
    (out / "report.json").write_text(json.dumps(results, indent=2) + "\n")
    print(len(results), "checked", flush=True)
    return all(r["passed"] for r in results)


def film_pair(start=3054, take=None):
    """Hold each hero anther at its previous resolved density through the actual pullback."""
    from time import perf_counter
    from unittest.mock import patch

    import reed_production as rp

    from waxworks.environment import meadow_macro

    if take is None:
        take = prepare_film()
    out = bt.OUT / "review-3-1" / "film"
    out.mkdir(parents=True, exist_ok=True)
    project = meadow_macro.footprint_for

    def render(frame, held=None):
        trace = {}

        def record(points, eye, view, samples):
            fp = project(points, eye, view, samples)
            name = getattr(view, "organ_name", "")
            if name.startswith("bud1-anther") and getattr(view, "rgb", None):
                trace[name] = float(fp.density)
                if held is not None and name in held:
                    return SurfaceFootprint(held[name])
            return fp

        t = perf_counter()
        with patch.object(meadow_macro, "footprint_for", record):
            rgb = take.frame(frame / rp.FPS)
        print(frame, perf_counter() - t, trace, flush=True)
        if not trace:
            raise RuntimeError("No hero anther samples")
        cv2.imwrite(str(out / f"{frame}{'-held' if held else ''}.png"), rgb[:, :, ::-1])
        return rgb, trace

    a, lo = render(start)
    b, hi = render(start + 1)
    c, _ = render(start + 1, lo)
    d, _ = render(start, hi)
    errors = [compare_transition(a, b, a, c), compare_transition(b, a, b, d)]
    data = dict(
        start=start, fps=rp.FPS, before=lo, after=hi, errors=[asdict(e) for e in errors]
    )
    (out / f"{start}.json").write_text(json.dumps(data, indent=2) + "\n")
    print(errors, flush=True)
    return all(e.passes() for e in errors)


def prepare_film():
    import reed_production as rp

    take = bt.Take(plate_factory=None, size=(3840, 2160), ss=2)
    take.approach = rp.Approach(take, rp.visit_board(take.size))
    take.approach.prepare()
    return take


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, nargs="+")
    args = parser.parse_args()
    if args.frames:
        take = prepare_film()
        raise SystemExit(not all([film_pair(f, take) for f in args.frames]))
    raise SystemExit(not review())
