"""Sparse owned cages for finite subdivision; sampled primitives remain compatible."""

from abc import abstractmethod
from dataclasses import dataclass
from math import ceil, cos, log2, sin, sqrt, tau

from waxworks.models.base import MeshObject, validate_segments
from waxworks.models.mesh_primitives import _positive
from waxworks.models.polygon_mesh import PolygonMesh
from waxworks.models.subdivision_surface import SubdivisionSurface


class SubdivisionPrimitive(MeshObject):
    """Semantic primitive with an editable cage and explicit deferred refinement.

    mesh(segments) is a compatibility adapter:12..256 target edge/radial spans,
    rounded up to a power-of-two refinement of the base spans, at most6levels.
    Prefer subdivision_modifier(levels=...) for explicit topology budgets/counts.
    Dimensions describe the cage, not an analytic limit-surface fit. No files/GPU.
    """

    @abstractmethod
    def control_mesh(self) -> PolygonMesh:
        """Return a fresh owned PolygonMesh cage, in metres/Z-up."""
        raise NotImplementedError

    def sharp_edges(self) -> tuple[tuple[int, int], ...]:
        """Return explicitly infinite-sharp cage edges; default smooth everywhere."""
        return ()

    def subdivision_modifier(
        self, *, levels=2, vertex_set_name=None, membership="add", budget=None
    ):
        """Capture a sparse recipe; optional name captures only new logical IDs.

        add unions and remove subtracts; no implicit set inheritance for generated
        vertices. Invalid parameters raise ValueError; budget cancellation raises
        MeshTopologyStopped. Evaluation is explicit and does not change this model.
        """
        return SubdivisionSurface(
            self.control_mesh(),
            levels=levels,
            sharp_edges=self.sharp_edges(),
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        )

    def _base_spans(self):
        return 4

    def mesh(self, segments: int = 64):
        """Allocate one finite delivery mesh at the rounded-up span target12..256."""
        validate_segments(segments)
        spans = self._base_spans()
        levels = max(0, ceil(log2(segments / spans)))
        return [self.subdivision_modifier(levels=levels).triangulated()]


def _box(half, name):
    x, y, z = half
    return PolygonMesh(
        name,
        "primitive",
        [
            (-x, -y, -z),
            (x, -y, -z),
            (x, y, -z),
            (-x, y, -z),
            (-x, -y, z),
            (x, -y, z),
            (x, y, z),
            (-x, y, z),
        ],
        [
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ],
    )


@dataclass(frozen=True)
class SubdivisionBox(SubdivisionPrimitive):
    """Eight-vertex box cage; size_m is positive XYZ total size in metres.

    sharp=True preserves every box edge and corner exactly under refinement.
    sharp=False produces a rounded, shrinking cube-like form. No limit sampling.

    >>> from waxworks.models import SubdivisionBox
    >>> box = SubdivisionBox((2, 4, 6))
    >>> box.subdivision_modifier(levels=1).logical_vertex_count
    26
    >>> len(box.sharp_edges())
    12
    """

    size_m: tuple = (0.2, 0.2, 0.2)
    sharp: bool = True

    def __post_init__(self):
        try:
            size = tuple(self.size_m)
        except TypeError as exc:
            raise ValueError("size_m must contain three positive dimensions") from exc
        if len(size) != 3 or type(self.sharp) is not bool:
            raise ValueError("Expected XYZ dimensions and boolean sharp")
        for value in size:
            _positive(value, "size_m")
        object.__setattr__(self, "size_m", size)

    def control_mesh(self) -> PolygonMesh:
        """Fresh six-quad cage with exact declared box dimensions."""
        return _box(tuple(v / 2 for v in self.size_m), "subdivision-box")

    def sharp_edges(self) -> tuple[tuple[int, int], ...]:
        """Twelve infinite-sharp edges, or none when explicitly rounded."""
        if not self.sharp:
            return ()
        return tuple(
            sorted(
                {
                    tuple(sorted((f[j], f[(j + 1) % 4])))
                    for f in self.control_mesh().faces
                    for j in range(4)
                }
            )
        )


@dataclass(frozen=True)
class SubdivisionSphere(SubdivisionPrimitive):
    """Smooth eight-vertex cube cage, a deliberately sparse sphere-like form.

    cage_radius_m is the positive circumradius of the CONTROL cage, default0.1m.
    Finite Catmull–Clark refinement shrinks it and is not an analytic sphere.
    Neither radius fitting nor radial projection is hidden in evaluation. Use
    UVSphere/QuadSphere when exact sampled sphere radius is the required contract.

    >>> from waxworks.models import SubdivisionSphere
    >>> sphere = SubdivisionSphere(1).subdivision_modifier(levels=2)
    >>> sphere.stored_vertex_count, sphere.logical_vertex_count
    (8, 98)
    """

    cage_radius_m: float = 0.1

    def __post_init__(self):
        _positive(self.cage_radius_m, "cage_radius_m")

    def control_mesh(self) -> PolygonMesh:
        """Fresh six-quad smooth cage; no crease edges or generated membership."""
        h = self.cage_radius_m / sqrt(3)
        return _box((h, h, h), "subdivision-sphere")


@dataclass(frozen=True)
class SubdivisionCylinder(SubdivisionPrimitive):
    """Closed sparse cylinder cage, axis Z, with explicit sharp cap rims.

    cage_radius_m is radial CONTROL-ring radius, height_m total height, metres.
    ring_vertices is integer4..64, default8; caps are planar triangle fans.
    Refinement rounds and shrinks each polygonal ring; sharp rims preserve height
    and cap/side normal separation. The refined radius is not an analytic fit.

    >>> from waxworks.models import SubdivisionCylinder
    >>> cylinder = SubdivisionCylinder(ring_vertices=4)
    >>> len(cylinder.control_mesh().vertices), len(cylinder.control_mesh().faces)
    (10, 12)
    >>> cylinder.subdivision_modifier(levels=2).logical_vertex_count
    162
    """

    cage_radius_m: float = 0.1
    height_m: float = 0.2
    ring_vertices: int = 8

    def __post_init__(self):
        _positive(self.cage_radius_m, "cage_radius_m")
        _positive(self.height_m, "height_m")
        if type(self.ring_vertices) is not int or not 4 <= self.ring_vertices <= 64:
            raise ValueError("ring_vertices must be an integer4..64")

    def _base_spans(self):
        return self.ring_vertices

    def control_mesh(self) -> PolygonMesh:
        """Fresh2n+2vertices, nside quads and2ncap triangles, outward winding."""
        n = self.ring_vertices
        points = [
            (
                self.cage_radius_m * cos(tau * j / n),
                self.cage_radius_m * sin(tau * j / n),
                z,
            )
            for z in (-self.height_m / 2, self.height_m / 2)
            for j in range(n)
        ]
        points.extend([(0, 0, -self.height_m / 2), (0, 0, self.height_m / 2)])
        faces = []
        for j in range(n):
            k = (j + 1) % n
            faces.extend(
                [(j, k, n + k, n + j), (2 * n, k, j), (2 * n + 1, n + j, n + k)]
            )
        return PolygonMesh("subdivision-cylinder", "primitive", points, faces)

    def sharp_edges(self) -> tuple[tuple[int, int], ...]:
        """Two closed infinite-sharp rim loops; cap spokes remain smooth."""
        n = self.ring_vertices
        return tuple(
            sorted(
                tuple(sorted((base + j, base + (j + 1) % n)))
                for base in (0, n)
                for j in range(n)
            )
        )


# Generic unit-sphere least-squares profile, not fitted to a tutorial/person.
# Reproducible fixed8-step,3-orbit derivation: tests/test_primitive_intent.py.
_SPHERE_ORBIT_SCALES = (1.1186137535637117, 1.2028290887207949, 1.2338020897353035)


@dataclass(frozen=True)
class Sphere(SubdivisionPrimitive):
    """Sphere intent: nominal radius_m derives a26-control subdivision cage.

    Args:
        radius_m: Positive finite target surface radius, metres; default0.1.

    A unit raw cube cage is refined once to26points, then its8corner,12edge and
    6axis directions receive fixed independently qualified radial scales. The
    construction runs no fit and performs no evaluated radial projection.
    subdivision_modifier defaults to3finite levels; levels0..6 remain explicit.
    At level3 the delivered polygon surface is within0.35percent radial error;
    this is a nominal sphere, not exact analytical geometry. Coarser/finer levels
    have different errors; see the qualified level table in the modelling guide.
    Radius scaling scales the cage and absolute error. mesh(segments12..256)
    rounds a base8span target to uniform refinement, with ordinary budget limits.
    Box inputs keep their own literal dimensions. Raw SubdivisionSphere retains
    its distinct cage_radius_m contract. No renderer/files/GPU or private inputs.
    ValueError rejects invalid radius; finite-budget errors propagate.

    >>> from waxworks.models import Sphere
    >>> sphere = Sphere(radius_m=1)
    >>> surface = sphere.subdivision_modifier()
    >>> surface.control_vertex_count, surface.levels
    (26, 3)
    >>> len(sphere.control_mesh().faces)
    24
    """

    radius_m: float = 0.1

    def __post_init__(self):
        _positive(self.radius_m, "radius_m")

    def _base_spans(self):
        return 8

    def control_mesh(self) -> PolygonMesh:
        """Derive a fresh nominal-radius cage; no automatic named memberships."""
        base = SubdivisionSurface(
            SubdivisionSphere(1).control_mesh(), levels=1
        ).materialize()
        scales = (
            (_SPHERE_ORBIT_SCALES[0],) * 8
            + (_SPHERE_ORBIT_SCALES[1],) * 12
            + (_SPHERE_ORBIT_SCALES[2],) * 6
        )
        points = []
        for p, scale in zip(base.vertices, scales, strict=True):
            norm = sqrt(sum(v * v for v in p))
            points.append(tuple(v / norm * scale * self.radius_m for v in p))
        return PolygonMesh("sphere", "primitive", points, list(base.faces))

    def subdivision_modifier(
        self, *, levels=3, vertex_set_name=None, membership="add", budget=None
    ):
        """Capture a finite surface, defaulting to the qualified level3 profile.

        Same budget, optional generated-ID naming and add/remove semantics as
        SubdivisionPrimitive. Radius refers to the target, not a cage vertex.
        """
        return super().subdivision_modifier(
            levels=levels,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        )
