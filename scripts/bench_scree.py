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
    xy = meshes.reshape(len(meshes), -1, 3)[:, :, :2]
    return np.c_[xy.min(1), xy.max(1)]


def clear_stones(sites, bounds):
    """Limit grass reach to free ground, including offsets of lateral tillers."""
    order = np.argsort(sites[:, 0])
    xy = sites[order, :2]
    gap = np.full(len(xy), 64.0)
    # Sweep only the x interval that can affect a mature plant.
    for left, bottom, right, top in bounds:
        a, b = xy[:, 0].searchsorted([left - 64, right + 64])
        x, y = xy[a:b].T
        dx = np.maximum(0, np.maximum(left - x, x - right))
        dy = np.maximum(0, np.maximum(bottom - y, y - top))
        gap[a:b] = np.minimum(gap[a:b], np.hypot(dx, dy))
    clearance = np.empty_like(gap)
    clearance[order] = gap
    result = sites.copy()
    grass = result[:, 3] >= 2
    # Maximum horizontal reach in bench_camera.c is under 2 blade lengths
    # including wind, blade width and the outermost offset tiller.
    reach = 2 * 1.46 * np.where(result[:, 3] == 2, 11, 8.5)
    result[grass, 6] = np.minimum(result[grass, 6], clearance[grass] / reach[grass])
    return result[(clearance > 1) & (~grass | (result[:, 6] > 0.22))]
