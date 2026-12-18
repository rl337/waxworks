"""Reusable, stem-local representations of Reed Bed plants, in millimetres."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from waxworks.models.detail import AdaptableDetailObject, DetailLevel, DetailProfile
from waxworks.models.exhibition import Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class MeadowPlant(AdaptableDetailObject):
    species: str

    detail_profile = DetailProfile(
        (
            (0, DetailLevel.DISTANT),
            (9, DetailLevel.MEDIUM),
            (42, DetailLevel.CLOSE),
            (155, DetailLevel.FULL),
        )
    )
    leaf_rows = (2, 5, 10, 18)
    stem_sides = (0, 5, 8, 12)

    @lru_cache(maxsize=8)
    def bloom(self, level):
        """Downsample the actual open flower's parameter grids, including pigment and normals."""
        from waxworks.environment import pimpernel_fruit as fruit
        from waxworks.environment import spring_draba as draba

        if level == DetailLevel.MACRO:
            return self.bloom(DetailLevel.FULL)
        if self.species == "pimpernel":
            stem, x, y, z = fruit.flower_frame(1, 5)
            organs = fruit.reproductive(1, 5, None)
            petals = "lobe"
            columns = 19
        elif self.species == "draba":
            base = np.zeros(3)
            stem, _, x, y, z = draba.pedicel(0, base, 1.5, 1)
            organs = draba.flower(0, base, 1.5, 1, 53, 2, sparse=True)
            petals = "petal"
            columns = 33
        else:
            raise ValueError("Expected a flowering meadow plant")
        basis = np.stack([x, y, z], axis=1)
        pieces = []
        radius = 0
        for name, tri, rgb, n, _ in organs:
            if petals in name:
                width, closed = columns, False
                radius = max(
                    radius,
                    np.linalg.norm((tri - stem[-1]) @ basis[:, :2], axis=-1).max(),
                )
            elif level == DetailLevel.DISTANT:
                continue
            elif "filament" in name or "receptacle" in name:
                width, closed = 16, True
            elif "anther" in name:
                width, closed = (16 if self.species == "pimpernel" else 24), True
            elif name.endswith(("-bowl", "-lid", "/ovary", "/stigma")):
                width, closed = (64 if self.species == "pimpernel" else 32), True
            else:
                continue
            pieces.append(_surface(tri, rgb, n, width, closed, level))
        result = np.concatenate(pieces)
        result[..., :3] = ((result[..., :3] - stem[-1]) @ basis) / radius
        result[..., 3:6] = result[..., 3:6] @ basis / 127
        result = np.ascontiguousarray(result, "f")
        result.flags.writeable = False
        return result


def _surface(tri, rgb, n, width, closed, level):
    from waxworks.environment.pimpernel import grid

    rows = 1 + len(tri) // (2 * (width - int(not closed)))
    faces = grid(rows, width, closed)
    data = np.empty((rows * width, 9))
    data[faces, :3] = tri
    data[faces, 3:6] = n
    data[faces, 6:] = rgb[:, None, :]
    # Always retain endpoints, the central cleft and the rounded petal tips.
    nr, nc = ((5, 7), (6, 9), (10, 17), (rows, width))[level]
    if closed:
        nr, nc = ((2, 3), (3, 4), (5, 6), (9, 12))[level]
    u = np.linspace(0, rows - 1, min(rows, nr)).round().astype(int)
    v = (
        np.linspace(0, width - int(not closed), min(width, nc), endpoint=not closed)
        .round()
        .astype(int)
    )
    points = data.reshape(rows, width, 9)[np.ix_(u, v)]
    return points.reshape(-1, 9)[grid(len(u), len(v), closed)]
