"""Sparse fracture displacements on the existing bed triangles, in mm."""

import ctypes as ct
from functools import lru_cache

import cv2
import numpy as np
from reed_runoff import bank_lift, storm_fork

from waxworks.environment.dry_soil import dust


@lru_cache(maxsize=2)
def fork_grains(land):
    """Recover fine mineral relief on the storm transect without changing contact."""
    axis = np.arange(-32, 545) / 80
    x, y = np.meshgrid((4 + axis) * 0.001, (5.8 + axis) * 0.001)
    depth, _ = land.fracture(x, y)
    # Sediment at the foot of the cut buries a subset of the same grains.
    floor = np.clip((depth * 1000 - 0.15) / 0.92, 0, 1)
    fine = dust(x, y, 0.0000125, land.seed, grain_fraction=1 - 0.55 * floor)
    # Filter first so the clay boundary itself cannot introduce a false ridge.
    exposure = 0.78 - 0.2 * floor

    def detail(field):
        return field - cv2.GaussianBlur(field, (0, 0), 7)

    dy, dx = np.gradient(detail(fine.height), 0.0000125)
    pigment = fine.albedo[:, :, 1]
    low = cv2.GaussianBlur(pigment, (0, 0), 7)
    tile = np.stack(
        (-dx * exposure, -dy * exposure, (pigment / low - 1) * (0.76 - 0.18 * floor)),
        axis=-1,
    )
    tile = np.ascontiguousarray(tile[32:-32, 32:-32], dtype="f")
    tile.setflags(write=False)
    return tile


def fork_visible(view):
    """Conservatively reject the whole transect before preparing any grains."""
    # Project a box covering the 6.4 mm square and the deepest cut.
    offset = np.array([7.2, 9.0, 0.0]) - view.eye
    extent = np.array([3.2, 3.2, 4.0])
    z = np.dot(offset, view.front)
    dz = np.dot(extent, np.abs(view.front))
    near, far = z - dz, z + dz
    if far <= 0 or near >= 0.0016 * view.f:
        return False
    for direction, size in [(view.right, view.w), (view.up, view.h)]:
        distance = abs(np.dot(offset, direction)) - np.dot(extent, np.abs(direction))
        if distance * view.f > far * size * 0.5:
            return False
    if view.focus > 0:
        closest = np.clip(view.focus, near, far)
        if 0.5 * view.pupil * abs(1 - closest / view.focus) >= 0.03:
            return False
    return True


class BankDetail:
    def __init__(self, grid, land, opening):
        self.land = land
        self.lookup = np.zeros(grid.shape[:2], np.int32)
        if opening is not None:
            axis, retained, _ = storm_fork(land, opening)

        def relief(x, y):
            z = -1000 * land.fracture(x / 1000, y / 1000)[0]
            if opening is not None:
                maps = [
                    np.interp(a, axis, np.arange(len(axis))).astype("f") for a in (x, y)
                ]
                water = cv2.remap(
                    retained,
                    *[
                        m.reshape(-1, 9) if m.ndim == 3 else m.reshape(-1, 1)
                        for m in maps
                    ],
                    cv2.INTER_LINEAR,
                ).reshape(x.shape)
                z += bank_lift(land, x, y, water, opening)
            return z

        x, y = grid[:, :, 0].astype(float), grid[:, :, 1].astype(float)
        r = np.hypot(x, y)
        region = (r > 4) & (r < 15)
        z = np.zeros_like(x)
        jj, ii = np.nonzero(region)
        for k in range(0, len(jj), 16000):
            ix = jj[k : k + 16000], ii[k : k + 16000]
            z[ix] = relief(x[ix], y[ix])
        corners = [
            z[j : j + len(z) - 1, i : i + z.shape[1] - 1]
            for j in range(2)
            for i in range(2)
        ]
        active = cv2.dilate(
            (np.ptp(corners, axis=0) > 0.025).astype("uint8"), np.ones((3, 3), "B")
        )
        active &= (r[:-1, :-1] > 4.5) & (r[:-1, :-1] < 14.5)
        rows, cols = np.nonzero(active)
        self.lookup[rows, cols] = np.arange(1, len(rows) + 1)
        self.delta = np.zeros((len(rows), 9, 9), "f")
        t, u = np.mgrid[:9, :9] / 8
        h = np.maximum(0, t + u - 1)
        for start in range(0, len(rows), 512):
            batch = slice(start, start + 512)
            j, i = rows[batch, None, None], cols[batch, None, None]
            a = x[j, i] + u * (x[j, i + 1] - x[j, i])
            b = y[j, i] + t * (y[j + 1, i] - y[j, i])
            base = sum(
                c[j, i] * w for c, w in zip(corners, (1 - u - t + h, u - h, t - h, h))
            )
            radius = np.hypot(a, b)
            self.delta[batch] = (
                (relief(a, b) - base)
                * np.clip((radius - 5) / 2, 0, 1)
                * np.clip((14 - radius) / 2, 0, 1)
            )
        # Boundary edges meet the original planar triangle exactly.
        mask = np.pad(active, 1)
        for dy, dx, edge in [
            (-1, 0, (0, slice(None))),
            (1, 0, (-1, slice(None))),
            (0, -1, (slice(None), 0)),
            (0, 1, (slice(None), -1)),
        ]:
            self.delta[(mask[rows + 1 + dy, cols + 1 + dx] == 0, *edge)] = 0
        self.delta[:, ::8, ::8] = 0

    def draw(self, n, args, samples, bands=1, offset=0, selector=None, *, view):
        _, w, h, _ = args
        table = np.ascontiguousarray(
            self.lookup[offset : offset + h, offset : offset + w]
        )
        assert table.shape == (h, w)
        view = selector if selector is not None else view
        grains = fork_grains(self.land) if fork_visible(view) else None
        return n.terrain_refined(
            *args,
            bands,
            table.ctypes.data,
            self.delta.ctypes.data,
            samples,
            ct.byref(selector) if selector is not None else None,
            grains.ctypes.data if grains is not None else None,
        )
