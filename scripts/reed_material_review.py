"""Native UHD matched material controls for the split coat and mineral edges."""

import ctypes as ct
import json
from time import perf_counter

import bench_seed as seed
import bench_take as bt
import cv2
import numpy as np
from reed_lens import defocus, resolve_depth, tone_map
from soil_litter import river_pebble

from waxworks.environment.pimpernel import coat


def review():
    out = bt.OUT / "review-3-3" / "material"
    out.mkdir(parents=True, exist_ok=True)
    board = object.__new__(bt.Take)
    board.n = bt.native()
    w, h = 7680, 4320
    V = bt.V
    rgb = np.empty((h, w, 3), "f")
    depth = np.empty((h, w), "f")
    records = []

    def camera(centre, direction, span, sun, wet):
        rgb[:] = [0.04, 0.054, 0.061]
        depth.fill(1e8)
        front = bt.normalize(np.array(direction, float))
        right = bt.normalize(np.cross(front, [0, 0, 1]))
        sun = bt.normalize(np.array(sun, float))
        eye = centre - front * span * 2
        board.view = bt.View(
            w,
            h,
            V(*eye),
            V(*right),
            V(*np.cross(right, front)),
            V(*front),
            V(*sun),
            V(*sun),
            2 * w,
            1,
            wet,
            0,
            0,
            0,
            rgb.ctypes.data,
            depth.ctypes.data,
        )
        board.view.focus = span * 2
        board.view.pupil = 0.006
        return sun

    def save(name, start, faces):
        z = resolve_depth(depth, (3840, 2160))
        v = board.view
        light = cv2.resize(rgb, (3840, 2160), interpolation=cv2.INTER_AREA)
        im = tone_map(defocus(board.n, light, z, v.focus, w, pupil=v.pupil))
        rec = dict(
            name=name,
            seconds=perf_counter() - start,
            faces=faces,
            coverage=int((z < 1e7).sum()),
        )
        records.append(rec)
        cv2.imwrite(str(out / (name + ".png")), im[:, :, ::-1])
        print(rec, flush=True)
        return light[..., 0].copy(), z < 1e7

    for age in (2.5, 5.5, 8):
        parts = [coat(age, sign) for sign in (-1, 1)]
        pts = np.concatenate([o[1] for o in parts])
        centre = (pts.max((0, 1)) + pts.min((0, 1))) / 2
        span = max(3.6, 2.45 * np.ptp(pts, (0, 1)).max())
        for k in (0, 1, 2):
            start = perf_counter()
            sun = camera(centre, [0.38, 1, -0.67], span, [-0.6, -0.25, 0.66], 0.48)
            if k != 1:
                board.view.detail_density = 0 if k == 0 else 1000
            count = 0
            for m in seed.seed_surfaces(
                parts, pts, sun, age, span * 2, np.eye(3), view=board.view, samples=2
            ):
                data = np.ascontiguousarray(m, "f")
                board.n.seed_mesh(ct.byref(board.view), len(m), data.ctypes.data)
                count += len(m)
            save(f"coat-{age}-{k}", start, count)
    for wet in (0, 0.5, 1):
        for angle in (-0.22, 0, 0.22):
            axis = np.array([np.cos(angle), np.sin(angle), 0])
            xyz, n = river_pebble(
                16,
                0.65,
                np.zeros(3),
                axis,
                np.cross([0, 0, 1], axis),
                np.array([0, 0, 1]),
            )
            for back in (-1, 1):
                for key in (0, 2):
                    start = perf_counter()
                    camera(np.zeros(3), [0, 1, -0.16], 1.35, [0.15, back, 0.42], wet)
                    board.draw_pebbles(xyz[None], n, [0.24, 0.19, 0.16], keys=[key])
                    r, mask = save(f"rock-{wet}-{angle}-{back}-{key}", start, len(xyz))
                    if key == 0:
                        base = r
                        silhouette = mask
                    else:
                        assert np.array_equal(silhouette, mask)
                        distance = cv2.distanceTransform(
                            mask.astype("uint8"), cv2.DIST_L2, 3
                        )
                        delta = r - base
                        rim = (distance > 0) & (distance < 24)
                        centre = distance > 0.75 * distance.max()
                        records[-1].update(
                            rim=float(delta[rim].mean()),
                            core=float(delta[centre].mean()),
                            leak=float(np.abs(delta[~mask]).max()),
                        )
    (out / "report.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    review()
