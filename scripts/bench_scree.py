"""Stone placement and vegetation clearance for the continuous study, in mm."""

import numpy as np


def scatter(seed):
    """Millimetres. Blend fine scree into a field of roughly constant density."""
    rng = np.random.default_rng([seed, 981])
    near = np.exp(rng.uniform(np.log(4), np.log(1800), 780))
    far = 14000 * np.sqrt(rng.random(6800))
    r = np.r_[near, far]
    angle = rng.uniform(0, 2 * np.pi, len(r))
    xy = r[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
    size = np.r_[
        near * rng.uniform(0.003, 0.019, len(near)), rng.uniform(4, 23, len(far))
    ]
    size *= np.clip(r / 6, 0, 1) * np.clip((14000 - r) / 5500, 0, 1)
    # Reserve the seed and the main landmark stone.
    keep = (np.linalg.norm(xy - [24, 9], axis=1) > 16 + 1.6 * size) & (
        r > 3 + 1.6 * size
    )
    return xy[keep], size[keep]


def stone_bounds(meshes):
    points = meshes.reshape(len(meshes), -1, 3)
    return np.c_[points.min(1)[:, :2], points.max(1)]


def clear_stones(sites, bounds):
    """Keep crowns on soil. Store nearby rock faces for bending mature blades."""
    order = np.argsort(sites[:, 0])
    sites = sites[order]
    xy = sites[:, :2]
    free = np.ones(len(xy), bool)
    neighbours = []
    planes = []
    for left, bottom, right, top, z in bounds:
        a, b = xy[:, 0].searchsorted([left - 84, right + 84])
        local = xy[a:b]
        delta = local - np.clip(local, [left, bottom], [right, top])
        gap = np.hypot(*delta.T)
        free[a:b] &= gap > 1
        near = np.flatnonzero((gap > 1) & (gap < 84))
        if not len(near):
            continue
        normal = delta[near] / gap[near, None]
        neighbours.append(near + a)
        planes.append(np.c_[normal, gap[near], np.full(len(near), z)])
    ids = np.concatenate(neighbours) if neighbours else np.empty(0, int)
    contacts = np.concatenate(planes) if planes else np.empty((0, 4))
    counts = np.bincount(ids, minlength=len(sites))
    result = np.c_[sites, counts.cumsum() - counts, counts]
    restore = np.argsort(order)
    return result[restore[free[restore]]].astype("f"), np.ascontiguousarray(
        contacts[ids.argsort()], "f"
    )


def margin_grass(ground, bounds):
    """Seed staggered grass clumps in pockets of soil along larger stones."""
    rng = np.random.default_rng([ground.seed, 543])
    widths = bounds[:, 2:4] - bounds[:, :2]
    eligible = (widths.min(1) > 6) & (np.linalg.norm(bounds[:, :2], axis=1) < 8000)
    ids = np.repeat(
        np.flatnonzero(eligible), np.ceil(widths[eligible].sum(1) / 3.5).astype(int)
    )
    radius = widths[ids] / 2
    theta = np.arange(len(ids)) * 2.39996 + rng.uniform(-0.25, 0.25, len(ids))
    ray = np.column_stack([np.cos(theta), np.sin(theta)])
    distance = 1 / np.max(abs(ray) / radius, axis=1) + rng.uniform(2, 7, len(ids))
    xy = bounds[ids, :2] + radius + ray * distance[:, None]
    x, y = xy[np.linalg.norm(xy, axis=1) > 13].T
    h = ground.height(x / 1000, y / 1000) * 1000 + 13
    rich = ground.fertility(x / 1000, y / 1000)
    kind = rng.choice([2, 3], len(x), p=[0.75, 0.25])
    return np.c_[
        x,
        y,
        h,
        kind,
        rng.uniform(0, 2 * np.pi, len(x)),
        rng.uniform(2, 5, len(x)) + 1 - rich,
        rng.uniform(0.97, 1.29, len(x)) + 0.18 * rich,
        rich,
    ]
