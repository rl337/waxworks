"""Original metric primitives producing welded, triangulated explicit surfaces."""

import math
from dataclasses import dataclass

from waxworks.mesh_preview.container_mesh import Mesh, lathe
from waxworks.models.base import MeshObject, validate_segments


def _positive(value: float, name: str) -> None:
    valid = not (
        isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0
    )
    try:
        valid = valid and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f"{name} must be positive and finite")


def _sphere_profile(radius, segments):
    latitude = segments // 2
    profile = [(0, -radius)]
    for i in range(1, latitude):
        angle = -math.pi / 2 + math.pi * i / latitude
        profile.append((radius * math.cos(angle), radius * math.sin(angle)))
    profile.append((0, radius))
    return profile


@dataclass(frozen=True)
class UVSphere(MeshObject):
    """Latitude/longitude sphere centered at the origin; metres, Z up.

    Args:
        radius_m: Positive finite radius in metres; default 0.1.

    ``mesh(segments)`` uses that many longitude divisions and ``segments // 2``
    latitude divisions. Each pole has one vertex and the longitude seam is
    welded. UV describes the topology; texture UV coordinates are not supplied.
    Each evaluation returns fresh geometry. Invalid dimensions/resolutions raise
    ValueError; no files, renderer or external application are accessed.

    >>> from waxworks.models import UVSphere
    >>> part = UVSphere(.2).mesh(12)[0]
    >>> (len(part.vertices), len(part.triangles))
    (62, 120)
    >>> min(v[2] for v in part.vertices), max(v[2] for v in part.vertices)
    (-0.2, 0.2)
    """

    radius_m: float = 0.1

    def __post_init__(self):
        _positive(self.radius_m, "radius_m")

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Return one outward sphere; segments is an integer from 12 to 256."""
        validate_segments(segments)
        profile = _sphere_profile(self.radius_m, segments)
        part = lathe("sphere", "primitive", profile, segments)
        from waxworks.models.mesh_transform import _faces

        _faces(part.triangles, part.vertices)
        return [part]

    def control_mesh(
        self, segments: int = 64, *, vertex_set_name=None, membership="add"
    ):
        """Return explicit latitude quad bands and welded triangle pole fans.

        segments is12..256 longitude divisions; latitude divisions=segments//2.
        Radius is metres and axis Z. The ring profile and vertex order share
        mesh(); triangulated() reproduces its exact positions/triangle sequence.
        Zero-radius endpoint rings become one vertex each, not collapsed quads.
        Optional naming captures all IDs (add) or an explicit empty set (remove).
        Invalid dimensions/resolution/names/mode raise ValueError. No source
        mutation/files/GPU/subdivision evaluation or crease semantics are implied.

        >>> from waxworks.models import UVSphere
        >>> control = UVSphere(1).control_mesh(12)
        >>> len(control.vertices), sum(len(f) == 4 for f in control.faces)
        (62, 48)
        """
        from waxworks.models.mesh_selection import _updated_sets
        from waxworks.models.polygon_mesh import PolygonMesh

        validate_segments(segments)
        part = self.mesh(segments)[0]
        rings, offset = [], 0
        for radius, _ in _sphere_profile(self.radius_m, segments):
            count = 1 if radius == 0 else segments
            rings.append(tuple(range(offset, offset + count)))
            offset += count
        faces = []
        for a, b in zip(rings, rings[1:]):
            for j in range(segments):
                k = (j + 1) % segments
                if len(a) == 1:
                    faces.append((a[0], b[k], b[j]))
                elif len(b) == 1:
                    faces.append((a[j], a[k], b[0]))
                else:
                    faces.append((a[j], a[k], b[k], b[j]))
        sets = _updated_sets((), None, len(part.vertices), vertex_set_name, membership)
        return PolygonMesh(part.name, part.role, list(part.vertices), faces, dict(sets))


@dataclass(frozen=True)
class Cylinder(MeshObject):
    """Capped cylinder centered at the origin with its axis along Z; metres.

    Args:
        radius_m: Positive finite radial dimension, default 0.1 metres.
        height_m: Positive finite total height, default 0.2 metres.

    ``mesh(segments)`` uses 12–256 integer radial divisions. Side vertices are
    shared by cap triangles; each cap has one center vertex. Fresh geometry is
    returned without side effects. Invalid dimensions/resolutions raise ValueError.

    >>> from waxworks.models import Cylinder
    >>> part = Cylinder(.1, .3).mesh(12)[0]
    >>> (len(part.vertices), len(part.triangles))
    (26, 48)
    >>> sorted({v[2] for v in part.vertices})
    [-0.15, 0.15]
    """

    radius_m: float = 0.1
    height_m: float = 0.2

    def __post_init__(self):
        _positive(self.radius_m, "radius_m")
        _positive(self.height_m, "height_m")

    def control_mesh(self, segments: int = 64):
        """Return fresh explicit side quads and cap triangles for native loop cuts.

        Same metric positions/IDs as mesh(); radial segments is12–256. Polygon
        faces are authoritative and triangulated() is explicit delivery. Naming
        is opt-in through the returned mesh methods. No imported geometry/files.
        """
        from waxworks.models.polygon_mesh import PolygonMesh

        validate_segments(segments)
        h = self.height_m / 2
        points = [(0, 0, -h)]
        for z in (-h, h):
            for j in range(segments):
                angle = j * math.tau / segments
                points.append(
                    (
                        self.radius_m * math.cos(angle),
                        self.radius_m * math.sin(angle),
                        z,
                    )
                )
        top = len(points)
        points.append((0, 0, h))
        faces = []
        for j in range(segments):
            k = (j + 1) % segments
            faces.append((0, 1 + k, 1 + j))
        for j in range(segments):
            k = (j + 1) % segments
            faces.append((1 + j, 1 + k, 1 + segments + k, 1 + segments + j))
        for j in range(segments):
            k = (j + 1) % segments
            faces.append((1 + segments + j, 1 + segments + k, top))
        result = PolygonMesh("cylinder", "primitive", points, faces)
        result.triangulated()
        return result

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Return one closed outward cylinder at the requested radial resolution."""
        validate_segments(segments)
        h = self.height_m / 2
        part = lathe(
            "cylinder",
            "primitive",
            [(0, -h), (self.radius_m, -h), (self.radius_m, h), (0, h)],
            segments,
        )
        from waxworks.models.mesh_transform import _faces

        _faces(part.triangles, part.vertices)
        return [part]
