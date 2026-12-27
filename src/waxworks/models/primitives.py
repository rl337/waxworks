"""Preferred shape-intent primitives; sparse cages are derived implementation data.

Sphere(radius_m), Cylinder(radius_m,height_m) and Box(size_m) describe intended
surfaces. Existing sampled/root and raw subdivision-cage APIs stay compatible.
No inference provider, global mesh registry, renderer or configuration lookup.
"""

from dataclasses import dataclass
from math import cos, sin, sqrt, tau

from waxworks.models.mesh_primitives import _positive
from waxworks.models.subdivision_primitives import (
    Sphere,
    SubdivisionBox,
    SubdivisionCylinder,
    SubdivisionPrimitive,
)

__all__ = ["Sphere", "Box", "Cylinder"]


def _circular_profile(n):
    points = [(cos(tau * j / n), sin(tau * j / n)) for j in range(n)]
    for _ in range(3):
        refined = []
        for j, p in enumerate(points):
            a, b = points[j - 1], points[(j + 1) % len(points)]
            refined.extend(
                [
                    tuple((a[k] + 6 * p[k] + b[k]) / 8 for k in range(2)),
                    tuple((p[k] + b[k]) / 2 for k in range(2)),
                ]
            )
        points = refined
    maximum = max(sqrt(x * x + y * y) for x, y in points)
    minimum = maximum
    for j, a in enumerate(points):
        b = points[(j + 1) % len(points)]
        d = tuple(b[k] - a[k] for k in range(2))
        t = max(0, min(1, -sum(a[k] * d[k] for k in range(2)) / sum(v * v for v in d)))
        minimum = min(minimum, sqrt(sum((a[k] + t * d[k]) ** 2 for k in range(2))))
    return minimum, maximum


@dataclass(frozen=True)
class Box(SubdivisionBox):
    """Box intent: size_m is positive total XYZ size in metres, Z-up.

    Inherits the explicit sharp flag; defaultTrue keeps the requested box bounds
    exactly. sharpFalse intentionally requests a rounded/shrinking modification.
    The control cage is derived directly from the requested dimensions.

    >>> from waxworks.models.primitives import Box
    >>> box = Box(size_m=(2, 4, 6))
    >>> box.subdivision_modifier(levels=1).control_vertex_count
    8
    """


@dataclass(frozen=True)
class Cylinder(SubdivisionPrimitive):
    """Cylinder intent: nominal radius_m and exact height_m derive a sparse cage.

    Args:
        radius_m: Positive nominal surface radius, metres; default0.1.
        height_m: Positive total height, metres; default0.2, axisZ and centered.
        ring_vertices: Integer4..64controls per ring; default8. Low counts give
            visibly approximate circular profiles, not analytical cylinders.

    Infinite-sharp rims and flat triangle-fan caps preserve total height. Control
    radius is derived using three uniform cubic crease refinements of a unit
    regular ring, then a minimax radial scale over its finite edges. This uses
    closest points on every edge, not an assumed midpoint. It is bounded geometry,
    not a runtime optimizer. Default evaluation is3finite Catmull–Clark levels;
    other levels have different error. At level3 eight-point rings have less than
    0.13percent delivered radial error, four-point rings less than1.7percent.
    Qualified whole-side and cap tests are separate from this derivation.
    No evaluated projection, source mutation, files, renderer or GPU. Invalid
    dimensions/resolution raise ValueError; evaluation budgets/stops propagate.

    >>> from waxworks.models.primitives import Cylinder
    >>> cylinder = Cylinder(radius_m=1, height_m=2, ring_vertices=8)
    >>> round(cylinder.control_radius_m, 5)
    1.10766
    >>> cylinder.subdivision_modifier().levels
    3
    """

    radius_m: float = 0.1
    height_m: float = 0.2
    ring_vertices: int = 8

    def __post_init__(self):
        _positive(self.radius_m, "radius_m")
        _positive(self.height_m, "height_m")
        if type(self.ring_vertices) is not int or not 4 <= self.ring_vertices <= 64:
            raise ValueError("ring_vertices must be an integer4..64")

    @property
    def control_radius_m(self) -> float:
        """Derived cage radius in metres; radius_m remains the nominal surface intent."""
        lower, upper = _circular_profile(self.ring_vertices)
        return self.radius_m * 2 / (lower + upper)

    def _base_spans(self):
        return self.ring_vertices

    def control_mesh(self):
        """Return fresh2n+2control points derived from radius/height, with no groups."""
        return SubdivisionCylinder(
            self.control_radius_m, self.height_m, self.ring_vertices
        ).control_mesh()

    def sharp_edges(self):
        """Return the two infinite-sharp rim loops, independently of vertex sets."""
        return SubdivisionCylinder(ring_vertices=self.ring_vertices).sharp_edges()

    def subdivision_modifier(
        self, *, levels=3, vertex_set_name=None, membership="add", budget=None
    ):
        """Capture a nominal-radius cage; default3levels, standard explicit naming/budget."""
        return super().subdivision_modifier(
            levels=levels,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        )
