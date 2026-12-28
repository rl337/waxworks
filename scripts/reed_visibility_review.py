"""Measure the fork's possible screen contribution on the growth camera."""

from unittest.mock import patch

import bench_take as bt
import cv2
import numpy as np
import reed_terrain
from reed_lens import pimpernel_lens
from reed_terrain import fork_visible


def candidate(view, points, radius):
    """Conservative sphere/plane bounds before occlusion or surface slope."""
    delta = points - view.eye
    z = delta @ view.front
    near = np.maximum(0, z - radius)
    far = np.minimum(z + radius, 0.0016 * view.f)
    # The shader divides blur by an incidence term bounded by ray length.
    max_ray = np.sqrt(1 + (view.w**2 + view.h**2) / (4 * view.f**2))
    if view.pupil > 0 and view.focus > 0:
        limit = 0.060 * max_ray / view.pupil
        near = np.maximum(near, view.focus * (1 - limit))
        far = np.minimum(far, view.focus * (1 + limit))
    possible = near <= far
    for direction, width in [(view.right, view.w), (view.up, view.h)]:
        possible &= (np.abs(delta @ direction) - radius) * view.f <= far * width * 0.5
    return bool(possible.any())


def scan(take):
    # Cover the entire fork_visible volume with overlapping bounding spheres.
    points = np.stack(
        np.meshgrid(
            np.linspace(4, 10.4, 33), np.linspace(5.8, 12.2, 33), np.linspace(-4, 4, 33)
        ),
        axis=-1,
    ).reshape(-1, 3)
    radius = np.linalg.norm([0.1, 0.1, 0.125]) + 1e-5
    possible = []
    hits = []
    for frame in range(38 * 24, 126 * 24 + 14):
        t = frame / 24
        age = bt.spring(t)
        dr = bt.dr
        stem, bolt, stretch = dr.scape(
            53, np.random.default_rng(22).uniform(-6, 6), age, 1.4 * dr.UP
        )

        def bloom(i):
            base, bud = dr.attachment(i, age, stem, bolt, stretch, 53)
            return take.draba + dr.pedicel(i, base, bud, stretch)[0][-1]

        flower = bloom(0)
        if 110 < t < 126:
            flower += (bloom(2) - flower) * 0.36 * bt.ramp(t, 110, 118)
        target, d, tilt, yaw, focal = take.framing(t, flower, take.landing)
        front = np.array([0, np.cos(tilt), -np.sin(tilt)]) @ bt.rotation(yaw)
        right = bt.normalize(np.cross(front, [0, 0, 1]))
        v = bt.View(
            7680,
            4320,
            bt.V(*(target - d * front)),
            bt.V(*right),
            bt.V(*np.cross(right, front)),
            bt.V(*front),
        )
        v.f = 7680 * focal
        v.focus, pupil = pimpernel_lens(d, t)
        v.pupil = pupil * (1 - bt.ramp(t, 120, 122.75) * (1 - bt.ramp(t, 124, 126)))
        if fork_visible(v):
            hits.append(frame)
            if candidate(v, points, radius):
                possible.append(frame)
    print("Frames requiring visual fork review", possible, flush=True)
    print(
        "candidate ranges",
        [
            (a[0] / 24, a[-1] / 24)
            for a in np.split(hits, np.where(np.diff(hits) > 1)[0] + 1)
            if len(a)
        ],
        flush=True,
    )


def controls(take):
    """Compare final display codes with one contribution removed per take."""
    out = bt.OUT / "review-3-15"
    out.mkdir(parents=True, exist_ok=True)
    for frame in [1089, 1092, 1104, 1176, 1296, 1385, 1704]:
        t = frame / 24
        a = take.frame(t)
        cv2.imwrite(
            str(out / f"{t}.jpg"), a[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 97]
        )
        for label, control in [
            ("fork", patch.object(reed_terrain, "fork_visible", return_value=False)),
            ("shadows", patch.object(take.n, "rock_shadows", lambda *args: None)),
        ]:
            with control:
                b = take.frame(t)
            delta = cv2.absdiff(a, b).max(2)
            print(
                t,
                label,
                delta.max(),
                np.count_nonzero(delta),
                (delta > 4).sum(),
                flush=True,
            )


if __name__ == "__main__":
    take = bt.Take(
        plate_factory=lambda: [
            cv2.imread(str(bt.OUT / "review-3-10" / "storm" / "911.png"))[:, :, ::-1]
        ],
        size=(3840, 2160),
        ss=2,
    )
    scan(take)
    controls(take)
