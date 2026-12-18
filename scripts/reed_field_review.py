"""Compare background bloom detail against the same exposure with selection held."""

import json
from dataclasses import asdict
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from reed_lens import defocus, field_flowers, resolve_depth, tone_map

from waxworks.rendering.detail_transition import compare_transition


def review(samples=2):
    out = bt.OUT / "review-3-2" / f"field-{samples}"
    out.mkdir(parents=True, exist_ok=True)
    w, h = 3840 * samples, 2160 * samples
    n = bt.native()
    xyz = np.array([[0, 0, -25], [0, 0, 0]], "f")
    V = bt.V
    sun = V(*bt.normalize(np.array([-0.6, -0.2, 0.7])))
    results = []
    for edge in (9, 42, 155):
        distance = w * 6 / (2 * edge)
        half = 2 * edge + 16
        region = np.s_[1080 - half : 1080 + half, 1920 - half : 1920 + half]

        def render(scale, held=None, role=0):
            start = perf_counter()
            rgb = np.full((h, w, 3), (0.035, 0.058, 0.021), "f")
            depth = np.full((h, w), 1e8, "f")
            v = bt.View(
                w,
                h,
                V(0, 0, distance),
                V(1, 0, 0),
                V(0, 1, 0),
                V(0, 0, -1),
                sun,
                sun,
                w,
                1,
                0,
                0,
                0,
                0,
                rgb.ctypes.data,
                depth.ctypes.data,
            )

            def focus(s):
                return 1 / (1 / (distance - 6) + 2 / s / w)

            v.focus = focus(held or scale)
            v.flower_role = role
            v.pupil = 2
            field_flowers(n, v, xyz, 1, 0, samples=samples)
            if samples == 2:
                rgb = cv2.resize(rgb, (3840, 2160), interpolation=cv2.INTER_AREA)
                depth = resolve_depth(depth, (3840, 2160))
            im = tone_map(defocus(n, rgb, depth, focus(scale), 3840, pupil=2, view=v))
            elapsed = perf_counter() - start
            if held is None:
                cv2.imwrite(str(out / f"{edge}-{scale:.3f}-{role}.png"), im[:, :, ::-1])
            return im[region].copy(), elapsed

        for role in (1, 3, 4):
            control, cost = render(0.82, role=role)
            print("control", edge, role, cost, float(control.mean()), flush=True)
        for boundary in (0.64, 0.82, 0.88, 0.94, 1):
            lo, hi = boundary - 0.005, boundary + 0.005
            a, t = render(lo)
            b, u = render(hi)
            c, m = render(hi, lo)
            d, k = render(lo, hi)
            cv2.imwrite(
                str(out / f"crop-{edge}-{boundary}.png"),
                np.hstack([a, b, c])[:, :, ::-1],
            )
            for reverse, e in enumerate(
                (compare_transition(a, b, a, c), compare_transition(b, a, b, d))
            ):
                results.append(
                    dict(
                        edge=edge,
                        boundary=boundary,
                        reverse=reverse,
                        seconds=[t, u, m, k],
                        passed=e.passes(),
                        **asdict(e),
                    )
                )
                print(edge, boundary, reverse, e.passes(), e, flush=True)
    (out / "report.json").write_text(json.dumps(results, indent=2) + "\n")
    return all(r["passed"] for r in results)


if __name__ == "__main__":
    raise SystemExit(not review())
