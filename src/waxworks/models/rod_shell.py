"""Directed curves and surfaces in metres, right-handed Z up."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from math import cos, dist, hypot, isfinite, sin, tau
from typing import TypeAlias

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.base import MeshObject, validate_segments

Vector: TypeAlias = tuple[float, float, float]
Face: TypeAlias = tuple[int, int, int]


def _unit(v):
    length = hypot(*v)
    if not isfinite(length) or not length:
        raise ValueError("Expected a finite nonzero direction")
    return tuple(x / length for x in v)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def _cross(a, b):
    x, y, z = a
    i, j, k = b
    return y * k - z * j, z * i - x * k, x * j - y * i


def _points(points, minimum):
    out = tuple(tuple(map(float, p)) for p in points)
    if len(out) < minimum or any(len(p) != 3 or not all(map(isfinite, p)) for p in out):
        raise ValueError("Expected finite 3-D points")
    return out


def _field(value, n):
    field = (
        (float(value),) * n
        if isinstance(value, (float, int))
        else tuple(map(float, value))
    )
    if len(field) != n or not all(isfinite(x) and x > 0 for x in field):
        raise ValueError("Expected a positive finite value per vertex")
    return field


@dataclass(frozen=True)
class Rod(MeshObject):
    """Open centreline with elliptical sections and flat end caps.

    Supply points and positive semi-axes in metres, constant or per station.
    The optional axis seeds the first section. Twist is in radians per
    station relative to the transported frame. Invalid sections or a
    reversing path raise ValueError. Check tight bends for self-contact.

    >>> from waxworks.models import Rod
    >>> rod = Rod([(0,0,0), (0,0,1)], .02, [.01,.02])
    >>> len(rod.mesh(12)[0].triangles)
    48
    """

    points: Sequence[Vector]
    radius: float | Sequence[float]
    depth: float | Sequence[float] | None = None
    axis: Vector | None = None
    twist: float | Sequence[float] = 0.0
    role: str = "rod"

    def __post_init__(self):
        p = _points(self.points, 2)
        if any(not dist(a, b) for a, b in zip(p, p[1:])) or p[0] == p[-1]:
            raise ValueError("Expected an open path with distinct neighbours")
        for a, b, c in zip(p, p[1:], p[2:]):
            if _dot(_unit(_sub(b, a)), _unit(_sub(c, b))) <= -1 + 1e-12:
                raise ValueError("Centreline cannot reverse at a station")
        object.__setattr__(self, "points", p)
        object.__setattr__(self, "radius", _field(self.radius, len(p)))
        object.__setattr__(
            self,
            "depth",
            _field(self.radius if self.depth is None else self.depth, len(p)),
        )
        angles = (
            (float(self.twist),) * len(p)
            if isinstance(self.twist, (float, int))
            else tuple(map(float, self.twist))
        )
        if len(angles) != len(p) or not all(map(isfinite, angles)):
            raise ValueError("Expected a finite angle per station")
        object.__setattr__(self, "twist", angles)
        if self.axis is not None:
            object.__setattr__(self, "axis", _unit(_points([self.axis], 1)[0]))

    def sections(self, segments: int = 64) -> list[list[Vector]]:
        """Sample rings in metres with 12–256 vertices, without caps."""
        validate_segments(segments)
        rings = []
        p = self.points
        axis = self.axis
        previous = None
        for i, center in enumerate(p):
            tangent = _unit(_sub(p[min(i + 1, len(p) - 1)], p[max(i - 1, 0)]))
            if axis is None:
                axis = min(
                    ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
                    key=lambda a: abs(_dot(tangent, a)),
                )
            if previous is not None:
                # Two reflections parallel-transport the section without roll.
                bisector = _unit(tuple(a + b for a, b in zip(previous, tangent)))
                axis = _sub(axis, tuple(2 * _dot(axis, bisector) * x for x in bisector))
            y = _unit(_cross(tangent, axis))
            axis = _cross(y, tangent)
            previous = tangent
            turn = self.twist[i]
            u = [a * cos(turn) + b * sin(turn) for a, b in zip(axis, y)]
            v = [b * cos(turn) - a * sin(turn) for a, b in zip(axis, y)]
            ring = []
            for j in range(segments):
                angle = tau * j / segments
                ring.append(
                    tuple(
                        c
                        + self.radius[i] * cos(angle) * a
                        + self.depth[i] * sin(angle) * b
                        for c, a, b in zip(center, u, v)
                    )
                )
            rings.append(ring)
        return rings

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Build a fresh capped sweep with the requested radial resolution."""
        vertices = [v for ring in self.sections(segments) for v in ring]
        n = segments
        end = len(vertices)
        vertices.extend((self.points[0], self.points[-1]))
        faces = []
        for a in range(end - n):
            b = a + 1 if (a + 1) % n else a + 1 - n
            faces.extend([(a, b, a + n), (b, b + n, a + n)])
        for a in range(n):
            b = (a + 1) % n
            faces.extend([(end, b, a), (end + 1, end - n + a, end - n + b)])
        return [Mesh("rod", self.role, vertices, faces)]


@dataclass(frozen=True)
class Shell(MeshObject):
    """Thicken a consistently oriented triangle patch along local directions.

    Points and positive thicknesses are in metres. Supply one direction per
    point, facing out of the reference triangles. Invalid indices, winding,
    collapsed triangles or tangential offsets raise ValueError. The bonded
    face stays fixed. Global self-intersection testing belongs to the caller.

    >>> from waxworks.models import Shell
    >>> shell = Shell([(0,0,0),(1,0,0),(0,1,0)], [(0,1,2)], [(0,0,1)]*3, .01)
    >>> len(shell.mesh()[0].triangles)
    8
    """

    points: Sequence[Vector]
    faces: Sequence[Face]
    directors: Sequence[Vector]
    thickness: float | Sequence[float]
    role: str = "shell"

    def __post_init__(self):
        p = _points(self.points, 3)
        dirs = tuple(map(_unit, _points(self.directors, len(p))))
        faces = tuple(tuple(f) for f in self.faces)
        if len(dirs) != len(p) or not faces:
            raise ValueError("Expected faces and one direction per vertex")
        edges = Counter()
        for face in faces:
            if len(face) != 3 or any(
                type(i) is not int or not 0 <= i < len(p) for i in face
            ):
                raise ValueError("Invalid triangle")
            a, b, c = face
            normal = _unit(_cross(_sub(p[b], p[a]), _sub(p[c], p[a])))
            if any(_dot(normal, dirs[i]) <= 0 for i in face):
                raise ValueError("Directors must face out of the reference surface")
            edges.update(((a, b), (b, c), (c, a)))
        if max(edges.values()) > 1 or len({a for a, b in edges}) != len(p):
            raise ValueError("Repeated directed edge or unused vertex")
        object.__setattr__(self, "points", p)
        object.__setattr__(self, "directors", dirs)
        object.__setattr__(self, "faces", faces)
        object.__setattr__(self, "thickness", _field(self.thickness, len(p)))

    def surface(self, scale: float | Sequence[float] = 1.0) -> list[Vector]:
        """Displace the outer face with positive dimensionless thickness scales."""
        result = [
            tuple(x + t * s * y for x, y in zip(p, d))
            for p, d, t, s in zip(
                self.points,
                self.directors,
                self.thickness,
                _field(scale, len(self.points)),
            )
        ]
        for a, b, c in self.faces:
            normal = _cross(_sub(result[b], result[a]), _sub(result[c], result[a]))
            if any(not _dot(normal, self.directors[i]) > 0 for i in (a, b, c)):
                raise ValueError("Collapsed or inverted offset face")
        return result

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Close boundary loops with walls. Valid segments leave authored topology intact."""
        validate_segments(segments)
        vertices = list(self.points) + self.surface()
        n = len(self.points)
        faces = []
        edges = set()
        for a, b, c in self.faces:
            faces.extend([(c, b, a), (a + n, b + n, c + n)])
            edges.update(((a, b), (b, c), (c, a)))
        for a, b in sorted(edges):
            if (b, a) not in edges:
                faces.extend([(a, b, a + n), (b, b + n, a + n)])
        return [Mesh("shell", self.role, vertices, faces)]
