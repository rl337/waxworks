"""Explicit evaluated-coordinate planes for local mesh editing."""

import math
from dataclasses import dataclass

from waxworks.models.mesh_transform import _vector


@dataclass(frozen=True)
class MeshPlane:
    """Plane through point_m with a normalized dimensionless normal.

    XYZ uses evaluated mesh metres, right-handed Z up. Defaults define X=0,
    positive side X>0. Inputs are copied to tuples; finite nonzero normals are
    normalized with scale-safe arithmetic. Invalid vectors raise ValueError.
    This is geometric data, not object-local state, CSG or a device handle.

    >>> from waxworks.mesh import MeshPlane
    >>> MeshPlane(normal=(2, 0, 0)).normal
    (1.0, 0.0, 0.0)
    """

    point_m: tuple[float, float, float] = (0, 0, 0)
    normal: tuple[float, float, float] = (1, 0, 0)

    def __post_init__(self):
        point = _vector(self.point_m, "plane point_m")
        normal = _vector(self.normal, "plane normal")
        scale = max(abs(v) for v in normal)
        if scale == 0:
            raise ValueError("Plane normal must be nonzero")
        unit = tuple(v / scale for v in normal)
        length = math.hypot(*unit)
        object.__setattr__(self, "point_m", point)
        object.__setattr__(self, "normal", tuple(v / length for v in unit))

    def to_dict(self) -> dict:
        """Return JSON-compatible point/normal data without side effects."""
        return dict(point_m=list(self.point_m), normal=list(self.normal))
