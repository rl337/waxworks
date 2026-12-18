"""One-sided contact between two layers of deformable quad grids in mm.

The layers retain their order along a shared normal. Projected quad bounds
cover both constituent triangles, including edge crossings between vertices.
"""

import numpy as np


def _bins(points, origin, pitch, margin):
    corners = np.stack(
        [
            points[:, :-1, :-1],
            points[:, 1:, :-1],
            points[:, :-1, 1:],
            points[:, 1:, 1:],
        ],
        axis=-2,
    ).reshape(-1, 4, 3)
    lo = np.floor((corners[:, :, :2].min(1) - margin - origin) / pitch).astype(int)
    hi = np.floor((corners[:, :, :2].max(1) + margin - origin) / pitch).astype(int)
    widths = hi - lo + 1
    counts = widths[:, 0] * widths[:, 1]
    ids = np.repeat(np.arange(len(counts)), counts)
    offset = np.arange(len(ids)) - (np.cumsum(counts) - counts)[ids]
    row, col = np.divmod(offset, widths[ids, 1])
    return ids, lo[ids, 0] + row, lo[ids, 1] + col, corners[:, :, 2]


def _bend(shape, ids, depth):
    # Project each quad's largest required separation onto its shared vertices.
    required = np.zeros((shape[0], shape[1] - 1, shape[2] - 1))
    np.maximum.at(required.ravel(), ids, depth)
    minimum = np.zeros(shape[:-1])
    for i in range(2):
        for j in range(2):
            region = minimum[:, i : i + shape[1] - 1, j : j + shape[2] - 1]
            np.maximum(region, required, out=region)
    # A cantilever mode distributes the contact reaction across each blade.
    # The base has low compliance and the free edge bends most readily.
    u = np.linspace(0, 1, minimum.shape[1])[None, :, None]
    mode = 0.035 + 0.965 * u**1.4
    amplitude = (minimum / mode).max(axis=(1, 2), keepdims=True)
    # Cap extrapolation when contact is close to the attachment.
    return np.minimum(
        amplitude * mode, minimum.max(axis=(1, 2), keepdims=True) * (1 + 0.15 * u)
    )


def _envelope(field, pitch):
    # Continue the support surface just beyond its edge with a declining
    # contact force so a sliding petal releases progressively.
    out = field
    for _ in range(round(1.0 / pitch)):
        p = np.pad(out, 1, constant_values=-np.inf)
        out = np.maximum(
            out,
            np.maximum(
                np.maximum(p[1:-1, :-2], p[1:-1, 2:]),
                np.maximum(p[2:, 1:-1], p[:-2, 1:-1]),
            )
            - pitch,
        )
    return out


def separate(upper, lower, frame, clearance=0.06, upper_share=0.8):
    """Position-based contact with an inverse-mass split and finite thickness.

    Each grid starts at its attached edge. Columns of frame are the in-plane
    axes and the allowed contact direction. Recompute from the authored pose
    on every seek so the result is independent of playback order.
    """
    if clearance <= 0 or not 0 <= upper_share <= 1:
        raise ValueError("Invalid shell thickness or mass split")
    top, bottom = upper @ frame, lower @ frame
    pitch = 0.05
    origin = pitch * np.floor(
        (np.minimum(top.min((0, 1, 2)), bottom.min((0, 1, 2)))[:2] - clearance) / pitch
    )
    a, x, y, az = _bins(top, origin, pitch, clearance / 2)
    b, u, v, bz = _bins(bottom, origin, pitch, clearance / 2)
    shape = (max(x.max(), u.max()) + 1, max(y.max(), v.max()) + 1)
    floor = np.full(shape, -np.inf)
    ceiling = np.full(shape, np.inf)
    np.maximum.at(floor, (u, v), bz.max(1)[b])
    np.minimum.at(ceiling, (x, y), az.min(1)[a])
    penetration = floor - ceiling + clearance
    if penetration.max() <= 0:
        return upper, lower
    lift = _bend(
        top.shape, a, _envelope(floor, pitch)[x, y] - ceiling[x, y] + clearance
    )
    press = _bend(
        bottom.shape, b, floor[u, v] + _envelope(-ceiling, pitch)[u, v] + clearance
    )
    axis = frame[:, 2]
    return upper + upper_share * lift[..., None] * axis, lower - (
        1 - upper_share
    ) * press[..., None] * axis
