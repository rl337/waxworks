"""Distant clusters shared by the growth and visit studies."""

import numpy as np

from waxworks.environment.california_poppy import GREEN, UP, Poppy, divided_leaf
from waxworks.environment.pimpernel import ramp


def stand(floor):
    rng = np.random.default_rng(448)
    centers = rng.uniform([-900, 230], [2900, 3100], (61, 2))
    xy = np.vstack(
        [rng.normal(c, [128, 95], (23, 2)) for c in centers]
        + [rng.uniform([-280, 90], [850, 370], (39, 2))]
    )
    x, y = xy[(xy[:, 1] > 85) & (np.linalg.norm(xy - [465, 53], axis=1) > 85)].T
    base = np.c_[x, y, floor(x, y)]
    return base, rng.uniform([-26, -16, 90], [26, 22, 194], base.shape)


def batches(layout, day, light):
    if day <= 5:
        return
    roots, vectors = layout
    for k in range(20):
        base = roots[k::20]
        p = Poppy.sample(k)
        # Select a flowering shoot from successive branches in this patch.
        start = p.bloom_day
        for delay in [7, 16]:
            if p.bloom_day + delay <= 142:
                start = p.bloom_day + delay
        age = day - start
        size = ramp(day, 5 + k % 4, 65 + k)
        if size <= 0:
            continue
        parts = [
            next(divided_leaf(UP * 0.4, i * 2.4 + k, 44, GREEN, 1, size, False))
            for i in range(3)
        ]

        def instances(organs, pos):
            tri = np.concatenate([o.triangles for o in organs])
            rgb = np.concatenate([o.colors for o in organs])
            return (tri + pos[:, None, None, :]).reshape(-1, 3, 3), np.tile(
                rgb, (len(pos), 1)
            )

        yield instances(parts, base)
        bolt = ramp(age, -55, -2)
        if not bolt:
            continue
        tips = base + vectors[k::20] * bolt
        w = np.array([1, 0, 0]) * bolt
        yield (
            np.stack(
                [base - w, base + w, tips - w, tips - w, tips + w, base + w], 1
            ).reshape(-1, 3, 3),
            GREEN,
        )
        organs = list(p.flower(age, light, False))
        if organs:
            yield instances(organs, tips)
