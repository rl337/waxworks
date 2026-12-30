"""Bounded closed-triangle refinement and explicit surface-aware native strokes."""

import json
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from enum import StrEnum
from heapq import heappop, heappush
from time import perf_counter

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models._sculpt_tolerances import motion_cap_roundoff
from waxworks.models.mesh_brush_heads import BrushHead, RoundedSquareBrushHead
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import VertexIndices, _destination, _updated_sets
from waxworks.models.mesh_transform import MeshSnapshot, _finite_number, _vector
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _edge(a, b):
    return (min(a, b), max(a, b))


def _split_shared_edges(points, faces, owners, marked, budget, checkpoint):
    """One deterministic conforming pass; no unrequested midpoint allocation."""
    points = list(points)
    parents = []
    mids = {e: len(points) + i for i, e in enumerate(marked)}
    nf = sum(
        1 + sum(_edge(f[j], f[(j + 1) % 3]) in mids for j in range(3)) for f in faces
    )
    if len(points) + len(marked) > budget.max_vertices or nf > min(
        budget.max_faces, budget.max_triangles
    ):
        raise ValueError("Refinement output budget exceeded")
    for (a, b), i in mids.items():
        points.append(
            tuple(points[a][k] + (points[b][k] - points[a][k]) / 2 for k in range(3))
        )
        parents.append((i, a, b))
    output = []
    mapped = []
    for fi, f in enumerate(faces):
        if fi % 128 == 0:
            checkpoint()
        a, b, c = f
        ab = mids.get(_edge(a, b))
        bc = mids.get(_edge(b, c))
        ca = mids.get(_edge(c, a))
        count = sum(x is not None for x in (ab, bc, ca))
        if count == 0:
            children = [f]
        elif count == 3:
            children = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        else:
            cycle = [a, b, c]
            mid = [ab, bc, ca]
            # Rotate to first marked edge; with2marks its successor is marked.
            start = next(
                j
                for j in range(3)
                if mid[j] is not None and (count == 1 or mid[(j + 1) % 3] is not None)
            )
            a, b, c = [cycle[(start + j) % 3] for j in range(3)]
            ab, bc, ca = [mid[(start + j) % 3] for j in range(3)]
            children = (
                [(a, ab, c), (ab, b, c)]
                if count == 1
                else [(b, bc, ab), (a, ab, c), (ab, bc, c)]
            )
        output.extend(children)
        mapped.extend([owners[fi]] * len(children))
    return points, output, mapped, parents


def _requested_edges(request, existing, count, budget, checkpoint):
    if type(request) not in (list, tuple) or len(request) > min(
        1000000, 3 * budget.max_triangles
    ):
        raise ValueError("Edge request budget or container invalid")
    selected = set()
    for i, pair in enumerate(request):
        if i % 128 == 0:
            checkpoint()
        if (
            type(pair) not in (list, tuple)
            or len(pair) != 2
            or any(type(v) is not int or not 0 <= v < count for v in pair)
            or pair[0] == pair[1]
        ):
            raise ValueError("Expected distinct builtin vertex IDs for each edge")
        edge = _edge(*pair)
        if edge not in existing:
            raise ValueError("Requested edge is not in source")
        selected.add(edge)
    return sorted(selected)


def _work(budget):
    from waxworks.models.mesh_modifiers import _work as work

    return work(budget)


def _capture(source, budget, checkpoint):
    from waxworks.models.subdivision_surface import _topology

    s = _capture_polygon(source, checkpoint, budget)
    if any(len(f) != 3 for f in s.faces):
        raise ValueError("Surface operations require explicit triangle faces")
    edges, _, neighbors = _topology(s.faces, len(s.vertices), checkpoint)
    return s, edges, neighbors


def _quality(points, faces, checkpoint):
    edges = set()
    minimum = math.inf
    worst = 0.0
    volume = 0.0
    for fi, (a, b, c) in enumerate(faces):
        if fi % 512 == 0:
            checkpoint()
        p, q, r = points[a], points[b], points[c]
        area = math.hypot(*_cross(_sub(q, p), _sub(r, p)))
        minimum = min(minimum, area)
        lengths = [math.dist(points[x], points[y]) for x, y in ((a, b), (b, c), (c, a))]
        if area <= 0:
            raise ValueError("Collapsed surface triangle")
        worst = max(worst, max(lengths) ** 2 / area)
        edges.update((_edge(a, b), _edge(b, c), _edge(c, a)))
        volume += _dot(p, _cross(q, r)) / 6
    lengths = sorted(math.dist(points[a], points[b]) for a, b in edges)
    return dict(
        vertices=len(points),
        triangles=len(faces),
        edges=len(edges),
        minimum_double_area_m2=minimum,
        max_edge_m=lengths[-1],
        median_edge_m=lengths[len(lengths) // 2],
        min_edge_m=lengths[0],
        max_edge_squared_over_double_area=worst,
        volume_m3=volume,
    )


@dataclass(frozen=True, init=False)
class SurfaceResult:
    """Captured independent geometry and explicit surface-operation provenance.

    Created by SurfaceKernel. materialize returns fresh PolygonMesh triangles.
    diagnostics report counts/quality/displacement and limitations; face_sources
    maps output faces to this operation's source faces. edge_parents records
    generated vertex and its two parent IDs, which may refer to earlier generated
    points. Named sets do not inherit onto generated vertices. No shaded fields
    are retained: callers must explicitly recompute normals after sculpting.
    """

    _snapshot: MeshSnapshot
    _diagnostics_json: str
    face_sources: tuple
    edge_parents: tuple

    def materialize(self):
        """Allocate fresh explicit triangle polygons with captured IDs and groups."""
        s = self._snapshot
        return PolygonMesh.from_mesh(s._materialize(s.vertices, False))

    def to_dict(self):
        """Return independent geometry, parent correspondence and diagnostics."""
        return dict(
            schema="waxworks.surface-result/1",
            mesh=self.materialize().to_dict(),
            diagnostics=json.loads(self._diagnostics_json),
            face_sources=list(self.face_sources),
            edge_parents=[list(p) for p in self.edge_parents],
        )


def _result(points, faces, s, sets, report, owners, parents, budget, checkpoint):
    mesh = Mesh(s.name, s.role, points, faces, dict(sets))
    snapshot = MeshSnapshot._capture(
        mesh,
        checkpoint,
        vertex_limit=budget.max_vertices,
        triangle_limit=budget.max_triangles,
        membership_limit=budget.max_vertex_set_memberships,
    )
    result = object.__new__(SurfaceResult)
    object.__setattr__(result, "_snapshot", snapshot)
    object.__setattr__(result, "_diagnostics_json", json.dumps(report, allow_nan=False))
    object.__setattr__(result, "face_sources", tuple(owners))
    object.__setattr__(result, "edge_parents", tuple(parents))
    checkpoint()
    return result


class SurfaceDistance(StrEnum):
    """Explicit brush footprint distance: edge-path or ambient Euclidean metres."""

    GEODESIC = "geodesic"
    EUCLIDEAN = "euclidean"


class SurfaceNormalWeight(StrEnum):
    """Legacy hard angular eligibility or continuous max(dot(normal,direction),0)."""

    HARD = "hard"
    FRONT_FACING = "front-facing"


class SurfaceVertexNormal(StrEnum):
    """Geometric vertex normals for input angular influence, independent of shading.

    AREA retains legacy triangle-area weighting. ANGLE weights each delivered
    triangle's unit normal by its geometric corner angle. Zero/cancelling sums
    exclude that normal-filtered point; no direction is invented. This affects
    angular influence only, not supplied directions, plane sampling or neighbour
    stencils. It does not imply general retessellation invariance.

    >>> from waxworks.mesh import SurfaceVertexNormal
    >>> SurfaceVertexNormal.AREA.value
    'area'
    >>> SurfaceVertexNormal.ANGLE.value
    'angle'
    """

    AREA = "area"
    ANGLE = "angle"


def _geometric_vertex_normals(points, faces, estimation, checkpoint):
    """Unnormalized geometric sums; callers handle zero/cancelling vertices."""
    normals = [[0.0, 0.0, 0.0] for _ in points]
    for index, (a, b, c) in enumerate(faces):
        if index % 512 == 0:
            checkpoint()
        n = _cross(_sub(points[b], points[a]), _sub(points[c], points[a]))
        if estimation is SurfaceVertexNormal.AREA:
            for i in (a, b, c):
                for k in range(3):
                    normals[i][k] += n[k]
        else:
            length = math.hypot(*n)
            if not length or not math.isfinite(length):
                raise ValueError("Undefined geometric triangle normal")
            unit = tuple(x / length for x in n)
            for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
                u, v = _sub(points[j], points[i]), _sub(points[k], points[i])
                angle = math.atan2(math.hypot(*_cross(u, v)), _dot(u, v))
                for axis in range(3):
                    normals[i][axis] += angle * unit[axis]
    return normals


class SmoothResponse(StrEnum):
    """Explicit native smoothing semantics; defaults retain frozen-weight Jacobi.

    SCHEDULED_LAPLACIAN uses B=4*strength**2: floor(B) full Jacobi substeps
    followed by a nonzero fractional remainder. Zero strength executes one no-op
    support capture. Recompute Euclidean support/cubic falloff from current
    positions at each substep, with fixed centre/radius and protected IDs. This
    response is measured against a warmed Blender5.2.2 background configuration,
    not general/historical brush parity. Caps and guards can change that response.
    """

    JACOBI = "jacobi"
    SCHEDULED_LAPLACIAN = "scheduled-laplacian"


class SmoothStencil(StrEnum):
    """Geometric neighbour weights, independent of brush scheduling and shading.

    UNIFORM preserves arithmetic edge-neighbour averaging. MEAN_VALUE uses
    positive corner half-angle weights divided by edge length. Its planar
    linear precision requires an interior disk; boundaries and nonplanar rings
    remain sampling dependent. Neither choice certifies collision or shape.

    >>> from waxworks.mesh import SmoothStencil
    >>> SmoothStencil.UNIFORM.value, SmoothStencil.MEAN_VALUE.value
    ('uniform', 'mean-value')
    """

    UNIFORM = "uniform"
    MEAN_VALUE = "mean-value"


def _mean_value_displacements(points, faces, participants, checkpoint):
    """Positive local weights in log scale; no alternate stencil on failure."""
    contributions = {i: [] for i in participants}
    for index, face in enumerate(faces):
        if index % 512 == 0:
            checkpoint()
        for corner in range(3):
            i, j, k = (face[(corner + n) % 3] for n in range(3))
            if i not in contributions:
                continue
            u, v = _sub(points[j], points[i]), _sub(points[k], points[i])
            lu, lv = math.hypot(*u), math.hypot(*v)
            if not lu or not lv or not math.isfinite(lu + lv):
                raise ValueError("Undefined mean-value edge length")
            u, v = tuple(x / lu for x in u), tuple(x / lv for x in v)
            sine, cosine = math.hypot(*_cross(u, v)), _dot(u, v)
            if not sine or not math.isfinite(sine + cosine):
                raise ValueError("Undefined mean-value corner")
            # tan(theta/2) = sin/(1+cos) or (1-cos)/sin. Choose the
            # noncancelling branch, then normalize all contributions in log scale.
            log_half = (
                math.log(sine) - math.log1p(cosine)
                if cosine >= 0
                else math.log1p(-cosine) - math.log(sine)
            )
            contributions[i].extend(
                ((log_half - math.log(lu), j), (log_half - math.log(lv), k))
            )
    result = {}
    for index, (i, row) in enumerate(contributions.items()):
        if index % 512 == 0:
            checkpoint()
        if not row:
            raise ValueError("Undefined mean-value one-ring")
        maximum = max(log_weight for log_weight, _ in row)
        weights = [(math.exp(log_weight - maximum), j) for log_weight, j in row]
        total = math.fsum(w for w, _ in weights)
        if not math.isfinite(total) or total <= 0:
            raise ValueError("Undefined mean-value normalization")
        try:
            delta = tuple(
                math.fsum(w * (points[j][k] - points[i][k]) for w, j in weights) / total
                for k in range(3)
            )
        except (OverflowError, ValueError) as error:
            raise ValueError("Nonfinite mean-value displacement") from error
        if not all(math.isfinite(x) for x in delta):
            raise ValueError("Nonfinite mean-value displacement")
        result[i] = delta
    return result


@dataclass(frozen=True, kw_only=True)
class SurfaceStroke(ABC):
    """Native stroke with explicit footprint/normal policy and fixed topology.

    Args:
        seed_vertex: Source vertex ID at the centre of the affected surface patch.
        radius_m: Positive footprint radius in metres, bounded at capture.
        strength: Weight in[0,1]. Explicit strokes use cubic radial falloff;
            FairingStroke incorporates support into the solve and uses a scalar.
        iterations: Integer1..64 steps; legacy region/weights freeze at input.
            Scheduled Smooth requires1 and determines its own substeps.
        max_displacement_m: Positive cap on total per-vertex motion from input.
        protected_vertices: Explicit IDs that must not move or join capture.
        normal_m: Optional outward direction filtering input vertex normals.
        normal_min_dot: Accepted normalized direction dot threshold in[-1,1].
        distance_mode: SurfaceDistance.GEODESIC by default; EUCLIDEAN uses a
            spatial sphere and can include nearby disconnected surfaces.
        normal_weighting: HARD retains legacy eligibility. FRONT_FACING
            multiplies radial strength by max(dot,0), using input geometric
            vertex normals and normal_m; normal_min_dot must be0.
        normal_estimation: AREA retains legacy triangle-area sums. ANGLE opts
            into triangle-corner angle sums for angular influence only. Renderer
            normals and supplied directions/planes are independent. Cancelling
            sums exclude that normal-filtered point without a fallback direction.
        centre_m: Optional explicit footprint/brush centre in evaluated metres.
            Default None uses the seed vertex position; explicit centre requires
            EUCLIDEAN mode. No surface projection.

    Geodesic support cannot jump disconnected/nearby surfaces. Edge-path distance
    and uniform-neighbor smoothing depend on sampling. Local orientation checks
    are not a global self-intersection certificate. No automatic symmetry or
    Elastic Deform model; callers compose explicit strokes/regions. Unsupported
    attributes reject through the plain triangle-mesh boundary.
    """

    seed_vertex: int
    radius_m: float
    strength: float = 0.5
    iterations: int = 1
    max_displacement_m: float = 0.1
    protected_vertices: VertexIndices = field(default_factory=lambda: VertexIndices(()))
    normal_m: tuple | None = None
    normal_min_dot: float = 0.0
    distance_mode: SurfaceDistance = SurfaceDistance.GEODESIC
    normal_weighting: SurfaceNormalWeight = SurfaceNormalWeight.HARD
    normal_estimation: SurfaceVertexNormal = SurfaceVertexNormal.AREA
    centre_m: tuple | None = None

    def __post_init__(self):
        if type(self.seed_vertex) is not int or self.seed_vertex < 0:
            raise ValueError("Stroke seed requires a nonnegative vertex ID")
        if not _finite_number(self.radius_m) or self.radius_m <= 0:
            raise ValueError("Stroke radius must be positive finite metres")
        if not _finite_number(self.strength) or not 0 <= self.strength <= 1:
            raise ValueError("Stroke strength must be in[0,1]")
        if type(self.iterations) is not int or not 1 <= self.iterations <= 64:
            raise ValueError("Stroke iterations must be1..64")
        if not _finite_number(self.max_displacement_m) or self.max_displacement_m <= 0:
            raise ValueError("Stroke displacement cap must be positive finite metres")
        if type(self.protected_vertices) is not VertexIndices:
            raise ValueError("Expected explicit protected VertexIndices")
        if (
            not _finite_number(self.normal_min_dot)
            or not -1 <= self.normal_min_dot <= 1
        ):
            raise ValueError("Normal threshold must be in[-1,1]")
        if self.normal_m is not None:
            v = _vector(self.normal_m, "normal_m")
            length = math.hypot(*v)
            if not length:
                raise ValueError("Stroke direction must be nonzero")
            object.__setattr__(self, "normal_m", tuple(x / length for x in v))
        if (
            type(self.distance_mode) is not SurfaceDistance
            or type(self.normal_weighting) is not SurfaceNormalWeight
            or type(self.normal_estimation) is not SurfaceVertexNormal
        ):
            raise ValueError("Expected typed surface distance and normal weighting")
        if self.normal_weighting is SurfaceNormalWeight.FRONT_FACING and (
            self.normal_m is None or self.normal_min_dot != 0
        ):
            raise ValueError(
                "Front-facing weighting requires a direction and zero hard threshold"
            )
        if self.centre_m is not None:
            if self.distance_mode is not SurfaceDistance.EUCLIDEAN:
                raise ValueError("Explicit centre requires a Euclidean footprint")
            object.__setattr__(self, "centre_m", _vector(self.centre_m, "centre_m"))

    @abstractmethod
    def _delta(self, index, points, neighbors, centre, context):
        pass

    def _radial_weight(self, distance):
        t = 1 - distance / self.radius_m
        return t * t * (3 - 2 * t)

    def _support_radius(self):
        return self.radius_m

    def _influence(self, point, centre, distance):
        return self._radial_weight(distance)

    def to_dict(self):
        """Serialize supported native stroke parameters, without geometry/evaluation."""
        result = {k: v for k, v in vars(self).items()}
        result["protected_vertices"] = list(self.protected_vertices.indices)
        if "plane" in result:
            result["plane"] = self.plane.to_dict()
        if "brush_head" in result:
            result["brush_head"] = self.brush_head.to_dict()
        if isinstance(self, ScrapeStroke) and self.falloff_samples is None:
            result.pop("falloff_samples")
        if isinstance(self, SmoothStroke) and self.response is SmoothResponse.JACOBI:
            result.pop("response")
        if isinstance(self, SmoothStroke) and self.stencil is SmoothStencil.UNIFORM:
            result.pop("stencil")
        # Preserve legacy recipe identities when the additive controls are unused.
        if self.distance_mode is SurfaceDistance.GEODESIC:
            result.pop("distance_mode")
        if self.normal_weighting is SurfaceNormalWeight.HARD:
            result.pop("normal_weighting")
        if self.normal_estimation is SurfaceVertexNormal.AREA:
            result.pop("normal_estimation")
        if self.centre_m is None:
            result.pop("centre_m")
        return dict(
            schema="waxworks.surface-stroke/1",
            type=type(self).__name__,
            parameters=result,
        )

    @staticmethod
    def from_dict(record):
        """Restore an exact supported stroke type; invalid/versioned records reject."""
        if (
            type(record) is not dict
            or set(record) != {"schema", "type", "parameters"}
            or record["schema"] != "waxworks.surface-stroke/1"
        ):
            raise ValueError("Expected surface stroke record")
        types = (
            SmoothStroke,
            FairingStroke,
            ScrapeStroke,
            DrawStroke,
            GrabStroke,
            HookStroke,
            CreaseStroke,
            ClayStripsStroke,
        )
        cls = next((c for c in types if c.__name__ == record["type"]), None)
        if cls is None or type(record["parameters"]) is not dict:
            raise ValueError("Unsupported native stroke")
        args = dict(record["parameters"])
        if "brush_head" in args:
            args["brush_head"] = BrushHead.from_dict(args["brush_head"])
        if "response" in args:
            args["response"] = SmoothResponse(args["response"])
        if "stencil" in args:
            args["stencil"] = SmoothStencil(args["stencil"])
        if "distance_mode" in args:
            args["distance_mode"] = SurfaceDistance(args["distance_mode"])
        if "normal_weighting" in args:
            args["normal_weighting"] = SurfaceNormalWeight(args["normal_weighting"])
        if "normal_estimation" in args:
            args["normal_estimation"] = SurfaceVertexNormal(args["normal_estimation"])
        args["protected_vertices"] = VertexIndices(args.get("protected_vertices", ()))
        if "plane" in args:
            args["plane"] = MeshPlane(**args["plane"])
        try:
            return cls(**args)
        except TypeError as exc:
            raise ValueError("Invalid stroke parameters") from exc


@dataclass(frozen=True, kw_only=True)
class ClayStripsStroke(SurfaceStroke):
    """One explicitly framed strip dab with an optional lateral brush head.

    centre_m is the unshifted sampled plane point, normal_m its outward unit
    direction, and tangent_m a nonzero perpendicular direction. radius_m is
    nominal lateral half-width in metres, not sigma or diameter. plane_offset_m
    is signed along the normal before inversion. Inversion reverses the active
    depth band and displacement. For signed direction s, normalized depth is
    d=(plane_offset_m-s*dot(p-centre,n))/radius_m. Only0<d<1 participates;
    displacement is s*gain*radius_m*d*(1-d)*strength*head.influence(u,v)*n.
    The head curve and depth factor each apply once. gain defaults.3 and is
    finite nonnegative. The default rounded-square head may be replaced with an
    explicit GaussianBrushHead; its tail changes support but not radius units.

    Require one iteration, explicit centre/normal/tangent and EUCLIDEAN mode.
    No plane estimation, initial-event logic, pressure, resampling, smoothing,
    topology changes or cursor state is inferred. Existing caps, protected IDs,
    normal filtering and orientation guard apply. No collision/parity guarantee.
    Invalid state/derived overflow raises ValueError before source mutation.

    >>> from waxworks.mesh import ClayStripsStroke, SurfaceDistance, SurfaceStroke
    >>> s = ClayStripsStroke(seed_vertex=0, radius_m=1, centre_m=(0,0,0),
    ...     normal_m=(0,0,1), tangent_m=(1,0,0), plane_offset_m=.18,
    ...     distance_mode=SurfaceDistance.EUCLIDEAN)
    >>> SurfaceStroke.from_dict(s.to_dict()) == s
    True
    """

    tangent_m: tuple = (1, 0, 0)
    plane_offset_m: float = 0.0
    gain: float = 0.3
    inverted: bool = False
    brush_head: BrushHead = field(default_factory=RoundedSquareBrushHead)

    def __post_init__(self):
        super().__post_init__()
        if (
            self.iterations != 1
            or self.centre_m is None
            or self.normal_m is None
            or self.distance_mode is not SurfaceDistance.EUCLIDEAN
        ):
            raise ValueError("Clay Strips requires one explicit spatial frame")
        if not math.isfinite(math.hypot(*self.normal_m)) or not math.hypot(
            *self.normal_m
        ):
            raise ValueError("Strip normal normalization overflowed")
        t = _vector(self.tangent_m, "tangent_m")
        length = math.hypot(*t)
        if not length or not math.isfinite(length):
            raise ValueError("Strip tangent must be nonzero")
        t = tuple(v / length for v in t)
        if abs(_dot(t, self.normal_m)) > 1e-8:
            raise ValueError("Strip tangent must be perpendicular to normal")
        object.__setattr__(self, "tangent_m", t)
        if (
            not _finite_number(self.plane_offset_m)
            or not _finite_number(self.gain)
            or self.gain < 0
            or type(self.inverted) is not bool
            or not isinstance(self.brush_head, BrushHead)
        ):
            raise ValueError("Invalid strip offset, gain, inversion or brush head")
        extent = self.brush_head.support_extent
        if not _finite_number(extent) or extent <= 0:
            raise ValueError("Brush head support extent must be positive finite")
        if not math.isfinite(self._support_radius()):
            raise ValueError("Strip support overflows")

    def _support_radius(self):
        return math.hypot(
            self.radius_m * self.brush_head.support_extent,
            self.radius_m + abs(self.plane_offset_m),
        )

    def _depth(self, point, centre):
        sign = -1 if self.inverted else 1
        return (
            self.plane_offset_m - sign * _dot(_sub(point, centre), self.normal_m)
        ) / self.radius_m

    def _influence(self, point, centre, distance):
        rel = _sub(point, centre)
        d = self._depth(point, centre)
        u = _dot(rel, self.tangent_m) / self.radius_m
        v = _dot(rel, _cross(self.normal_m, self.tangent_m)) / self.radius_m
        if not all(math.isfinite(x) for x in (*rel, d, u, v)):
            raise ValueError("Strip coordinates overflow")
        influence = self.brush_head.influence(u, v) if 0 < d < 1 else 0.0
        if not _finite_number(influence) or not 0 <= influence <= 1:
            raise ValueError("Brush head influence must be finite in[0,1]")
        return influence

    def _delta(self, index, points, neighbors, centre, context):
        d = self._depth(points[index], centre)
        sign = -1 if self.inverted else 1
        amount = sign * self.gain * self.radius_m * d * (1 - d)
        if not math.isfinite(amount):
            raise ValueError("Strip displacement overflows")
        return tuple(amount * x for x in self.normal_m)


@dataclass(frozen=True, kw_only=True)
class SmoothStroke(SurfaceStroke):
    """Jacobi smoothing with explicit neighbour stencil and protected IDs.

    Each iteration moves toward the arithmetic mean of edge neighbors, weighted
    by strength/falloff. This generally shrinks volume and is tessellation
    dependent; diagnostics measure actual volume and displacement changes.

    response defaults to SmoothResponse.JACOBI. SCHEDULED_LAPLACIAN follows
    the equation on SmoothResponse, requires iterations=1, Euclidean distance
    and no normal filtering. Its support/weights update each substep and capture
    is their union. The original-dab total motion cap and guards still apply;
    a modified result is not an unguarded measured-response match.

    stencil defaults to SmoothStencil.UNIFORM. MEAN_VALUE recomputes positive
    geometric half-angle/edge-length weights on each accepted substep input.
    It retains planar linear precision on a valid interior disk. Closed topology
    is required by the surface kernel; undefined corners raise ValueError before
    delivery. It may still shrink curved surfaces and depends on nonplanar
    sampling. The scheduled mean-value combination is native; it does not inherit
    the recorded uniform-stencil vendor qualification. Render normals are unused.
    """

    response: SmoothResponse = SmoothResponse.JACOBI
    stencil: SmoothStencil = SmoothStencil.UNIFORM

    def __post_init__(self):
        super().__post_init__()
        if type(self.response) is not SmoothResponse:
            raise ValueError("Expected typed SmoothResponse")
        if type(self.stencil) is not SmoothStencil:
            raise ValueError("Expected typed SmoothStencil")
        if self.response is SmoothResponse.SCHEDULED_LAPLACIAN and (
            self.iterations != 1
            or self.distance_mode is not SurfaceDistance.EUCLIDEAN
            or self.normal_m is not None
        ):
            raise ValueError(
                "Scheduled Smooth requires one spatial dab without normal filtering"
            )

    def _delta(self, index, points, neighbors, centre, context):
        if self.stencil is SmoothStencil.MEAN_VALUE:
            return context["mean_value_delta"][index]
        row = neighbors[index]
        return tuple(
            sum(points[j][k] - points[index][k] for j in row) / len(row)
            for k in range(3)
        )


@dataclass(frozen=True, kw_only=True)
class FairingStroke(SurfaceStroke):
    """Implicit cotangent FEM fairing with fixed support and scalar strength.

    time_step_m2 is nonnegative squared metres per iteration. Positive lumped
    area masses and complete cotangent element stiffness retain negative edge
    weights. Vertices outside input seed-connected support or explicitly protected
    have zero displacement in the solve. Conductivity is constant; this subtype
    uses no post-solve radial falloff. strength is a scalar blend. Total motion
    caps/local backtracking remain explicit and separate from raw solver residuals.

    Require local NumPy (surface extra). Jacobi-PCG is bounded by integer
    solver_max_iterations1..5000 and relative tolerance1e-12..1e-3. Independently
    recompute the raw proposal residual; reject nonconvergence atomically. The
    coordinate-scaled absolute residual floor is scale_m**3*1e-25. Recompute mass
    and stiffness each iteration. No volume/feature preservation, generally zero
    tangential motion, global collision or Blender Smooth parity is promised.
    """

    time_step_m2: float = 0.005
    solver_relative_tolerance: float = 1e-8
    solver_max_iterations: int = 2000

    def __post_init__(self):
        super().__post_init__()
        if not _finite_number(self.time_step_m2) or self.time_step_m2 < 0:
            raise ValueError("Fairing step must be nonnegative finite squared metres")
        if (
            not _finite_number(self.solver_relative_tolerance)
            or not 1e-12 <= self.solver_relative_tolerance <= 1e-3
        ):
            raise ValueError("Fairing relative tolerance must be1e-12..1e-3")
        if (
            type(self.solver_max_iterations) is not int
            or not 1 <= self.solver_max_iterations <= 5000
        ):
            raise ValueError("Fairing solver iterations must be1..5000")

    def _delta(self, index, points, neighbors, centre, context):
        return context["fairing_delta"][index]


@dataclass(frozen=True, kw_only=True)
class ScrapeStroke(SurfaceStroke):
    """Move only points on the positive side toward an explicitly supplied plane.

    plane is a metric MeshPlane; no automatic estimated brush plane. The proposed
    projection is multiplied by strength/falloff and bounded by the total motion
    cap. No inflation on the opposite side and no source-field interpolation.
    Optional falloff_samples supplies2..1025 uniformly spaced finite weights
    in[0,1] over normalized radius, linearly interpolated; outside support is zero.
    None retains cubic falloff and the legacy serialized identity. Sampled curves
    need not end at zero; a nonzero boundary value may create a discontinuity.
    """

    plane: MeshPlane
    falloff_samples: tuple | None = None

    def __post_init__(self):
        super().__post_init__()
        if type(self.plane) is not MeshPlane:
            raise ValueError("Expected scrape MeshPlane")
        if self.falloff_samples is not None:
            values = self.falloff_samples
            if type(values) not in (tuple, list) or not 2 <= len(values) <= 1025:
                raise ValueError("Scrape curve requires2..1025 samples")
            if any(not _finite_number(x) or not 0 <= x <= 1 for x in values):
                raise ValueError("Scrape curve weights must be in[0,1]")
            object.__setattr__(self, "falloff_samples", tuple(values))

    def _radial_weight(self, distance):
        if self.falloff_samples is None:
            return super()._radial_weight(distance)
        t = distance / self.radius_m * (len(self.falloff_samples) - 1)
        if t >= len(self.falloff_samples) - 1:
            return 0.0
        index = math.floor(t)
        fraction = t - index
        return (1 - fraction) * self.falloff_samples[index] + fraction * self.falloff_samples[index + 1]


    def _delta(self, index, points, neighbors, centre, context):
        p = points[index]
        n = self.plane.normal
        distance = max(0, _dot(_sub(p, self.plane.point_m), n))
        return tuple(-distance * x for x in n)


@dataclass(frozen=True, kw_only=True)
class DrawStroke(SurfaceStroke):
    """Deposit a positive height along the explicit normalized brush direction.

    normal_m is required; height_m is positive total stroke height in metres.
    Divide the proposed normal offset across iterations and apply frozen support,
    strength/falloff and total motion cap. This native deposit has no strip tip,
    texture, sampled pressure or Blender Clay Strips parity.
    """

    height_m: float = 0.01

    def __post_init__(self):
        super().__post_init__()
        if self.normal_m is None:
            raise ValueError("Draw requires an explicit outward normal_m")
        if not _finite_number(self.height_m) or self.height_m <= 0:
            raise ValueError("Draw height must be positive finite metres")

    def _delta(self, index, points, neighbors, centre, context):
        return tuple(x * self.height_m / self.iterations for x in self.normal_m)


@dataclass(frozen=True, kw_only=True)
class GrabStroke(SurfaceStroke):
    """Falloff-weighted translation in metres, divided equally across iterations.

    This is a native Grab, not an elastic continuum or Blender Elastic Deform.
    """

    translation_m: tuple

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(
            self, "translation_m", _vector(self.translation_m, "translation_m")
        )

    def _delta(self, index, points, neighbors, centre, context):
        return tuple(x / self.iterations for x in self.translation_m)


@dataclass(frozen=True, kw_only=True)
class HookStroke(SurfaceStroke):
    """One incremental native falloff-hook update, with optional transverse pinch.

    Args:
        translation_m: Requested incremental XYZ drag in metres, before strength
            and radial/angular weighting. Zero is identity.
            The caller supplies the current brush centre in centre_m and composes
            successive updates on the current accepted mesh. No mouse projection,
            centre integration, spacing, pressure inference or automatic symmetry.
        magnify: Finite fraction in[0,1], default0.5 for neutral translation.
            Below0.5 contracts perpendicular to the drag, with extra quadratic
            attenuation near its axis; above0.5 expands without that attenuation.
            Transverse amount scales with drag length divided by radius_m.
        falloff_samples: Optional2..1025 finite samples in[0,1], uniformly spaced
            on normalized radius[0,1], with exact endpoints1 and0. Capture as an
            immutable tuple and interpolate linearly. None uses native cubic
            falloff. Outside the positive spherical support influence is zero.

    Require an explicit centre, EUCLIDEAN distance and iterations=1; invalid
    combinations/curves raise ValueError. Existing protection, total-update cap,
    local orientation guard and participant capture apply. No topology changes,
    file side effects, elastic continuum or historical Blender parity. Angular
    filtering, caps and backtracking may change a measured unfiltered response.
    Numeric
    curve input does not require or load an external modelling application.
    """

    translation_m: tuple
    magnify: float = 0.5
    falloff_samples: tuple | None = None

    def __post_init__(self):
        super().__post_init__()
        object.__setattr__(
            self, "translation_m", _vector(self.translation_m, "translation_m")
        )
        if (
            self.iterations != 1
            or self.centre_m is None
            or self.distance_mode is not SurfaceDistance.EUCLIDEAN
        ):
            raise ValueError(
                "Hook requires one update and an explicit Euclidean centre"
            )
        if not _finite_number(self.magnify) or not 0 <= self.magnify <= 1:
            raise ValueError("Hook magnify must be in[0,1]")
        values = self.falloff_samples
        if values is not None:
            if type(values) not in (list, tuple) or not 2 <= len(values) <= 1025:
                raise ValueError("Hook curve requires2..1025 uniformly spaced samples")
            if (
                any(not _finite_number(v) or not 0 <= v <= 1 for v in values)
                or values[0] != 1
                or values[-1] != 0
            ):
                raise ValueError("Hook curve values must be in[0,1] with endpoints1/0")
            object.__setattr__(self, "falloff_samples", tuple(values))

    def _radial_weight(self, distance):
        if self.falloff_samples is None:
            return super()._radial_weight(distance)
        position = distance / self.radius_m * (len(self.falloff_samples) - 1)
        if position >= len(self.falloff_samples) - 1:
            return 0.0
        index = math.floor(position)
        fraction = position - index
        return (
            self.falloff_samples[index] * (1 - fraction)
            + self.falloff_samples[index + 1] * fraction
        )

    def _delta(self, index, points, neighbors, centre, context):
        drag = self.translation_m
        length = math.hypot(*drag)
        if not length:
            return (0.0, 0.0, 0.0)
        direction = tuple(v / length for v in drag)
        relative = _sub(points[index], centre)
        along = _dot(relative, direction)
        transverse = tuple(relative[k] - along * direction[k] for k in range(3))
        amount = (1 - 2 * self.magnify) * length / self.radius_m
        if amount > 0:
            amount *= min(1.0, math.hypot(*transverse) / self.radius_m) ** 2
        return tuple(drag[k] - amount * transverse[k] for k in range(3))


@dataclass(frozen=True, kw_only=True)
class CreaseStroke(SurfaceStroke):
    """Explicit planar radial pinch plus inward offset, in metres per stroke.

    plane normal defines the inward-offset direction. Pinch contracts tangential
    offsets toward the seed projected onto that plane. pinch is0..1, inset_m is
    nonnegative. Divide both fields across iterations, then apply falloff/strength
    and total displacement cap. This is not vendor brush-strength equivalence.
    """

    plane: MeshPlane
    inset_m: float = 0.01
    pinch: float = 0.1

    def __post_init__(self):
        super().__post_init__()
        if type(self.plane) is not MeshPlane:
            raise ValueError("Expected crease MeshPlane")
        if not _finite_number(self.inset_m) or self.inset_m < 0:
            raise ValueError("Invalid crease inset")
        if not _finite_number(self.pinch) or not 0 <= self.pinch <= 1:
            raise ValueError("Invalid crease pinch")

    def _delta(self, index, points, neighbors, centre, context):
        delta = _sub(points[index], centre)
        n = self.plane.normal
        tangent = tuple(delta[k] - _dot(delta, n) * n[k] for k in range(3))
        return tuple(
            (-self.pinch * tangent[k] - self.inset_m * n[k]) / self.iterations
            for k in range(3)
        )


class SurfaceKernel(ABC):
    """Constructor-injected execution boundary for native triangle surface work."""

    def flip_edges(
        self, source, edges, *, plane, protected_edges=(), fixed_faces=(), budget=None
    ):
        """Execute ordered projected flips or explicitly decline this capability.

        Closed triangle solid, MeshPlane and ordered current vertex-ID pairs.
        Existing providers remain constructible; unsupported flips raise ValueError.
        """
        raise ValueError("This surface kernel does not support explicit edge flips")

    @abstractmethod
    def collapse(
        self,
        source,
        *,
        tolerance_m,
        max_collapses=512,
        edges=None,
        protected_vertices=None,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Return qualified cleanup; optional fixed source edges never retarget.

        edges=None keeps global eligibility; empty selects none. Targeting never
        bypasses length, protected endpoint, topology or static solid checks.
        """

    @abstractmethod
    def refine(
        self,
        source,
        *,
        target_edge_m,
        vertices=None,
        max_passes=8,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Refine eligible shared edges; optional VertexIndices select both endpoints."""

    @abstractmethod
    def split_edges(
        self, source, edges, *, vertex_set_name=None, membership="add", budget=None
    ):
        """Split explicit existing edge pairs once, retaining canonical lineage."""

    @abstractmethod
    def sculpt(
        self, source, stroke, *, vertex_set_name=None, membership="add", budget=None
    ):
        """Return SurfaceResult for bounded connected native displacement strokes."""


@dataclass(frozen=True)
class _SculptStep:
    """Internal immutable substep in metres, before orientation attenuation.

    origin is the cumulative cap reference; before is this substep's input.
    uncapped preserves the authored displacement; proposed includes the authored
    cumulative cap. eligible is the explicit spatial footprint minus protection,
    independent of nonzero_requested and the angular/depth-filtered participants.
    Only immutable stroke kind/radius/cap values are exposed; the caller's stroke
    object has no alias into the packet. A separate packet copy drives essential
    return checks. The full read-only topology supplies every incident halo. Capture/inspection
    belongs to the caller's cumulative budget; no files or optimizer are implied.
    """

    origin: tuple
    before: tuple
    uncapped: tuple
    proposed: tuple
    faces: tuple
    participants: tuple
    nonzero_requested: tuple
    eligible: tuple
    protected: tuple
    stroke_type: str
    support_radius_m: float
    maximum_motion_m: float
    deadline: float
    index: int


@dataclass(frozen=True)
class _SculptDelivery:
    """Internal result; None backtracks means no scalar pressure interpretation."""

    vertices: tuple
    backtracks: int | None = None
    receipt: dict | None = None


class PythonSurfaceKernel(SurfaceKernel):
    """Local CPU reference; collapse/fairing require optional NumPy, no files/GPU/cache."""

    def _deliver_sculpt_proposal(self, step, checkpoint):
        """Retain the legacy orientation search at a protected extension boundary.

        Config-selected experimental subclasses may return a coordinated delivery.
        Core postconditions still enforce footprint/holds, cap and orientation;
        this hook supplies neither an optimizer nor general surface acceptance.
        """
        baseline = [
            _cross(
                _sub(step.before[b], step.before[a]),
                _sub(step.before[c], step.before[a]),
            )
            for a, b, c in step.faces
        ]
        for backtrack in range(25):
            checkpoint()
            scale = 2.0 ** (-backtrack)
            candidate = tuple(
                tuple(p[k] + scale * (q[k] - p[k]) for k in range(3))
                for p, q in zip(step.before, step.proposed)
            )
            accepted = True
            for fi, (a, b, c) in enumerate(step.faces):
                if fi % 512 == 0:
                    checkpoint()
                n = _cross(
                    _sub(candidate[b], candidate[a]), _sub(candidate[c], candidate[a])
                )
                if not all(math.isfinite(x) for x in n) or _dot(
                    n, baseline[fi]
                ) <= 1e-8 * _dot(baseline[fi], baseline[fi]):
                    accepted = False
                    break
            if accepted:
                return _SculptDelivery(candidate, backtrack)
        raise ValueError("Stroke cannot preserve local orientation")

    def _check_sculpt_delivery(self, step, delivery, checkpoint):
        """Independently enforce essential guards even for an overridden hook."""
        checkpoint()
        if not isinstance(delivery, _SculptDelivery) or len(delivery.vertices) != len(
            step.before
        ):
            raise ValueError("Invalid sculpt delivery count/type")
        if delivery.backtracks is not None and (
            type(delivery.backtracks) is not int or not 0 <= delivery.backtracks <= 24
        ):
            raise ValueError("Invalid sculpt delivery pressure receipt")
        candidate = tuple(_vector(p, "delivered vertex") for p in delivery.vertices)
        eligible = set(step.eligible)
        for i, p in enumerate(candidate):
            if i % 512 == 0:
                checkpoint()
            if i not in eligible and p != step.before[i]:
                raise ValueError(
                    "Sculpt delivery moved a protected/outside-eligible vertex"
                )
            if math.dist(
                p, step.origin[i]
            ) > step.maximum_motion_m + motion_cap_roundoff(step.maximum_motion_m):
                raise ValueError("Sculpt delivery exceeded cumulative motion cap")
        for fi, (a, b, c) in enumerate(step.faces):
            if fi % 512 == 0:
                checkpoint()
            old = _cross(
                _sub(step.before[b], step.before[a]),
                _sub(step.before[c], step.before[a]),
            )
            new = _cross(
                _sub(candidate[b], candidate[a]), _sub(candidate[c], candidate[a])
            )
            if not all(math.isfinite(x) for x in new) or _dot(new, old) <= 1e-8 * _dot(
                old, old
            ):
                raise ValueError("Sculpt delivery cannot preserve local orientation")
        checkpoint()
        return candidate

    def flip_edges(
        self, source, edges, *, plane, protected_edges=(), fixed_faces=(), budget=None
    ):
        """Return EdgeFlipResult for an exact ordered projected-quad rewrite.

        Source is a closed oriented triangle solid in metres/Z-up. MeshPlane
        qualifies affected projected quads, not the entire mesh. Up to10000
        ordered current-edge pairs execute or fail atomically. Protected existing
        source edges and fixed source face slots cannot change. Vertex coordinates,
        IDs and named sets remain exact; face slots receive new geometry and
        composed two-parent operation lineage (at most1Mancestor memberships).
        NumPy static input/output solid checks are required; no normals, files,
        Delaunay search, field transport or surface-preservation guarantee.
        ValueError rejects invalid/unsupported work; MeshTopologyStopped reports
        cumulative count/cancellation/deadline stops without a partial result.
        """
        from waxworks.models.mesh_edge_flip import _python_flip_edges

        return _python_flip_edges(
            source,
            edges,
            plane=plane,
            protected_edges=protected_edges,
            fixed_faces=fixed_faces,
            budget=budget,
        )

    def collapse(
        self,
        source,
        *,
        tolerance_m,
        max_collapses=512,
        edges=None,
        protected_vertices=None,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Condition short edges with bounded endpoint retention and solid checks.

        tolerance_m bounds each original point's distance to its retained original
        endpoint; not a global surface-distance guarantee. max_collapses is0..10000.
        edges=None selects all; a bounded list/tuple of existing source ID pairs
        selects only those edges, empty selects none. Deleted endpoints are not
        retargeted; surviving source edges use current checks after each edit.
        Protected VertexIndices survive at exact coordinates; incident faces can
        change. Full simplicial links, local orientation and complete static solid
        qualification are required. Return SurfaceResult with survivor/deleted/
        ancestry maps, remapped sets and explicit affected capture. Require local
        NumPy (surface extra), with no download. ValueError rejects unsupported or
        unqualified results; MeshTopologyStopped reports cooperative stops. A
        qualified partial count stop is reported separately; no intermediate mesh
        escapes. No shading/attribute transport or Blender Dyntopo parity.
        """
        from waxworks.models.mesh_collapse import collapse_short_edges

        return collapse_short_edges(
            source,
            tolerance_m=tolerance_m,
            max_collapses=max_collapses,
            edges=edges,
            protected_vertices=protected_vertices,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        )

    def refine(
        self,
        source,
        *,
        target_edge_m,
        vertices=None,
        max_passes=8,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Split eligible long shared edges without changing the PL surface.

        vertices=None selects all; explicit VertexIndices selects edges with both
        endpoints eligible. Midpoints inherit eligibility, not named membership.
        Incident unselected faces split conformingly using the same midpoints;
        no additional closure midpoints. Completion covers eligible edges only.
        Original IDs/positions/sets remain; append sorted marked-edge midpoints.
        Child triangles retain source-face owners. Reject invalid/unsupported
        geometry, output limits or unsatisfied depth with ValueError; cooperative
        stops raise MeshTopologyStopped atomically. max_passes is0..8. Output
        triangle count obeys both max_faces/max_triangles. No edge collapse.
        """
        budget, checkpoint = _work(budget)
        _destination(vertex_set_name, membership)
        if not _finite_number(target_edge_m) or target_edge_m <= 0:
            raise ValueError("Invalid target edge length")
        if type(max_passes) is not int or not 0 <= max_passes <= 8:
            raise ValueError("Refinement passes must be0..8")
        s, edges, _ = _capture(source, budget, checkpoint)
        if vertices is not None and type(vertices) is not VertexIndices:
            raise ValueError("Refinement selection requires explicit VertexIndices")
        if vertices is not None and any(i >= len(s.vertices) for i in vertices.indices):
            raise ValueError("Refinement vertex ID out of range")
        eligible = (
            set(range(len(s.vertices))) if vertices is None else set(vertices.indices)
        )
        input_eligible_count = len(eligible)
        points = list(s.vertices)
        faces = list(s.faces)
        initial = _quality(points, faces, checkpoint)
        owners = list(range(len(faces)))
        parents = []
        passes = 0
        for step in range(max_passes + 1):
            checkpoint()
            marked = sorted(
                e
                for e in edges
                if e[0] in eligible
                and e[1] in eligible
                and math.dist(points[e[0]], points[e[1]]) > target_edge_m * (1 + 1e-12)
            )
            if not marked:
                break
            if step == max_passes:
                raise ValueError("Refinement depth cannot satisfy target edge length")
            points, faces, owners, generated = _split_shared_edges(
                points, faces, owners, marked, budget, checkpoint
            )
            parents.extend(generated)
            eligible.update(i for i, _, _ in generated)
            edges = {_edge(f[j], f[(j + 1) % 3]) for f in faces for j in range(3)}
            passes += 1
        sets = _updated_sets(
            s.vertex_sets,
            tuple(range(len(s.vertices), len(points))),
            len(points),
            vertex_set_name,
            membership,
            budget.max_vertex_set_memberships,
            checkpoint,
        )
        from waxworks.models.subdivision_surface import _topology

        _topology(faces, len(points), checkpoint)
        report = dict(
            operation="conforming-midpoint-refinement",
            backend="python-cpu",
            passes=passes,
            before=initial,
            after=_quality(points, faces, checkpoint),
            generated_vertices=len(parents),
            selection="all" if vertices is None else "both-endpoints",
            input_eligible_vertices=input_eligible_count,
            eligible_vertices=len(eligible),
            eligible_overlong_edges_remaining=sum(
                1
                for a, b in edges
                if a in eligible
                and b in eligible
                and math.dist(points[a], points[b]) > target_edge_m * (1 + 1e-12)
            ),
            maximum_eligible_edge_m=max(
                (
                    math.dist(points[a], points[b])
                    for a, b in edges
                    if a in eligible and b in eligible
                ),
                default=0.0,
            ),
            closure_midpoints=0,
            no_collapse=True,
            piecewise_linear_surface_preserved=True,
            normals="not transported",
        )
        return _result(
            points, faces, s, sets, report, owners, parents, budget, checkpoint
        )

    def split_edges(
        self, source, edges, *, vertex_set_name=None, membership="add", budget=None
    ):
        """Split requested undirected closed-triangle edges once, without recursion.

        edges is a bounded builtin list/tuple of distinct builtin integer ID pairs;
        reverse/duplicate requests canonicalize after raw-count validation. Require
        actual input edges. Allocate one shared midpoint per requested edge and
        conform incident faces with no unrequested points. Return SurfaceResult
        with unchanged old positions/IDs/sets, parent edges and source faces.
        New named membership is opt-in. Empty input returns independent identity.
        Invalid/richer input, counts or unsupported geometry raises ValueError;
        cancellation/deadline raises MeshTopologyStopped atomically. No files,
        implicit normals, surface fitting or reference-application dependency.
        """
        budget, checkpoint = _work(budget)
        _destination(vertex_set_name, membership)
        snapshot, existing, _ = _capture(source, budget, checkpoint)
        marked = _requested_edges(
            edges, existing, len(snapshot.vertices), budget, checkpoint
        )
        points, faces, owners, parents = _split_shared_edges(
            snapshot.vertices,
            snapshot.faces,
            list(range(len(snapshot.faces))),
            marked,
            budget,
            checkpoint,
        )
        sets = _updated_sets(
            snapshot.vertex_sets,
            tuple(i for i, _, _ in parents),
            len(points),
            vertex_set_name,
            membership,
            budget.max_vertex_set_memberships,
            checkpoint,
        )
        from waxworks.models.subdivision_surface import _topology

        _topology(faces, len(points), checkpoint)
        report = dict(
            operation="explicit-shared-edge-split",
            backend="python-cpu",
            requested_edges=len(marked),
            generated_vertices=len(parents),
            closure_midpoints=0,
            piecewise_linear_surface_preserved=True,
            before=_quality(snapshot.vertices, snapshot.faces, checkpoint),
            after=_quality(points, faces, checkpoint),
            normals="not transported",
        )
        return _result(
            points, faces, snapshot, sets, report, owners, parents, budget, checkpoint
        )

    def sculpt(
        self, source, stroke, *, vertex_set_name=None, membership="add", budget=None
    ):
        """Apply fixed-support Jacobi brush steps with atomic local-orientation guard.

        Seed-connected edge-path support and optional input normal restriction;
        protected IDs excluded. No automatic symmetry. Line-search each step up
        to24halvings to reject collapse/inversion, with a total displacement cap.
        Global self-intersections are not certified; callers qualify independently.
        Preserve topology/groups and capture participants even at zero strength.
        """
        started = perf_counter()
        budget, checkpoint = _work(budget)
        _destination(vertex_set_name, membership)
        if not isinstance(stroke, SurfaceStroke):
            raise ValueError("Expected typed SurfaceStroke")
        s, _, neighbors = _capture(source, budget, checkpoint)
        points = list(s.vertices)
        count = len(points)
        if stroke.seed_vertex >= count or any(
            i >= count for i in stroke.protected_vertices.indices
        ):
            raise ValueError("Stroke vertex ID out of range")
        initial = _quality(points, s.faces, checkpoint)
        centre = (
            points[stroke.seed_vertex] if stroke.centre_m is None else stroke.centre_m
        )
        distances = {stroke.seed_vertex: 0.0}
        queue = [(0.0, stroke.seed_vertex)]
        while queue and stroke.distance_mode is SurfaceDistance.GEODESIC:
            d, i = heappop(queue)
            if d != distances[i]:
                continue
            if len(distances) % 128 == 0:
                checkpoint()
            for j in sorted(neighbors[i]):
                distance = d + math.dist(points[i], points[j])
                if distance < stroke.radius_m and distance < distances.get(j, math.inf):
                    distances[j] = distance
                    heappush(queue, (distance, j))
        if stroke.distance_mode is SurfaceDistance.EUCLIDEAN:
            distances = {}
            for i, p in enumerate(points):
                if i % 512 == 0:
                    checkpoint()
                distance = math.dist(p, centre)
                if distance < stroke._support_radius():
                    distances[i] = distance
        protected = set(stroke.protected_vertices.indices)
        normals = _geometric_vertex_normals(
            points, s.faces, stroke.normal_estimation, checkpoint
        )
        weights = {}
        for i, d in distances.items():
            if i in protected:
                continue
            angular_weight = 1.0
            if stroke.normal_m is not None:
                length = math.hypot(*normals[i])
                if not length:
                    continue
                dot = _dot(normals[i], stroke.normal_m) / length
                if stroke.normal_weighting is SurfaceNormalWeight.FRONT_FACING:
                    angular_weight = max(dot, 0.0)
                    if not angular_weight:
                        continue
                elif dot < stroke.normal_min_dot:
                    continue
            influence = stroke._influence(points[i], centre, d)
            if isinstance(stroke, ClayStripsStroke) and influence == 0:
                continue
            weights[i] = influence * stroke.strength * angular_weight
        participants = tuple(sorted(weights))
        halvings = []
        solver_history = []
        delivery_reports = []
        if isinstance(stroke, FairingStroke):
            if stroke.normal_weighting is SurfaceNormalWeight.FRONT_FACING:
                raise ValueError(
                    "Fairing requires scalar strength, not angular conductivity"
                )
            weights = {i: stroke.strength for i in weights}
        scheduled = (
            isinstance(stroke, SmoothStroke)
            and stroke.response is SmoothResponse.SCHEDULED_LAPLACIAN
        )
        substeps = [stroke.strength] * stroke.iterations
        if scheduled:
            amount = 4 * stroke.strength**2
            whole = math.floor(amount)
            substeps = [1.0] * whole
            remainder = amount - whole
            if remainder > 0:
                substeps.append(remainder)
            if not substeps:
                substeps = [0.0]
        captured_participants = set() if scheduled else set(participants)
        cap_counts = []
        support_counts = []
        for iteration, substep in enumerate(substeps):
            checkpoint()
            if scheduled:
                weights = {}
                for i, p in enumerate(points):
                    if i % 512 == 0:
                        checkpoint()
                    if i in protected:
                        continue
                    distance = math.dist(p, centre)
                    if distance < stroke.radius_m:
                        t = 1 - distance / stroke.radius_m
                        weights[i] = substep * t * t * (3 - 2 * t)
                participants = tuple(sorted(weights))
                captured_participants.update(participants)
            support_counts.append(len(participants))
            capped = 0
            context = {}
            if (
                isinstance(stroke, SmoothStroke)
                and stroke.stencil is SmoothStencil.MEAN_VALUE
            ):
                context["mean_value_delta"] = _mean_value_displacements(
                    points, s.faces, participants, checkpoint
                )
            if isinstance(stroke, FairingStroke):
                from waxworks.models.mesh_fairing import fairing_displacement

                delta, solver_report = fairing_displacement(
                    points,
                    s.faces,
                    participants,
                    time_step_m2=stroke.time_step_m2,
                    relative_tolerance=stroke.solver_relative_tolerance,
                    max_iterations=stroke.solver_max_iterations,
                    checkpoint=checkpoint,
                    zero_strength=stroke.strength == 0,
                )
                context["fairing_delta"] = delta
                solver_history.append(solver_report)
            uncapped = list(points)
            proposed = list(points)
            for i in participants:
                delta = stroke._delta(i, points, neighbors, centre, context)
                candidate = tuple(
                    points[i][k] + weights[i] * delta[k] for k in range(3)
                )
                uncapped[i] = candidate
                total = _sub(candidate, s.vertices[i])
                length = math.hypot(*total)
                if length > stroke.max_displacement_m:
                    capped += 1
                    candidate = tuple(
                        s.vertices[i][k] + total[k] * stroke.max_displacement_m / length
                        for k in range(3)
                    )
                proposed[i] = candidate
            checkpoint()
            eligible = (
                tuple(sorted(weights))
                if scheduled
                else tuple(sorted(set(distances) - protected))
            )
            step = _SculptStep(
                tuple(s.vertices),
                tuple(points),
                tuple(uncapped),
                tuple(proposed),
                tuple(s.faces),
                participants,
                tuple(i for i in participants if uncapped[i] != points[i]),
                eligible,
                tuple(sorted(protected)),
                type(stroke).__name__,
                stroke._support_radius(),
                stroke.max_displacement_m,
                started + budget.max_seconds,
                iteration,
            )
            checkpoint()
            validation_step = replace(step)
            delivery = self._deliver_sculpt_proposal(step, checkpoint)
            candidate = self._check_sculpt_delivery(
                validation_step, delivery, checkpoint
            )
            if delivery.receipt is not None:
                if not isinstance(delivery.receipt, dict):
                    raise ValueError("Expected structured sculpt delivery receipt")
                receipt = json.loads(json.dumps(delivery.receipt, allow_nan=False))
                receipt.update(
                    substep=iteration,
                    author_cap_vertices=capped,
                    correction_changed_proposal=tuple(proposed) != candidate,
                    requested_nonzero_vertices=len(step.nonzero_requested),
                    correction_eligible_vertices=len(eligible),
                    pressure_backtracks=delivery.backtracks,
                )
                delivery_reports.append(receipt)
            captured_participants.update(
                i for i, (a, b) in enumerate(zip(points, candidate)) if a != b
            )
            points = list(candidate)
            halvings.append(delivery.backtracks)
            cap_counts.append(capped)
        participants = tuple(sorted(captured_participants))
        sets = _updated_sets(
            s.vertex_sets,
            participants,
            count,
            vertex_set_name,
            membership,
            budget.max_vertex_set_memberships,
            checkpoint,
        )
        maximum = max(math.dist(p, q) for p, q in zip(points, s.vertices))
        area_ratios = []
        for fi, (a, b, c) in enumerate(s.faces):
            if fi % 512 == 0:
                checkpoint()
            before_area = math.hypot(
                *_cross(
                    _sub(s.vertices[b], s.vertices[a]),
                    _sub(s.vertices[c], s.vertices[a]),
                )
            )
            after_area = math.hypot(
                *_cross(_sub(points[b], points[a]), _sub(points[c], points[a]))
            )
            area_ratios.append(after_area / before_area)
        report = dict(
            operation=type(stroke).__name__,
            backend="python-cpu",
            participants=len(participants),
            max_displacement_m=maximum,
            line_search_halvings=halvings,
            accepted_step_fractions=[
                None if n is None else 2.0 ** (-n) for n in halvings
            ],
            minimum_area_ratio=min(area_ratios),
            before=initial,
            after=_quality(points, s.faces, checkpoint),
            current_boolean_surface_fidelity=False,
            global_self_intersection_certified=False,
            normals="invalidated; explicitly recompute delivery",
            support=(
                "Dirichlet outside fixed seed-connected patch; scalar strength, constant conductivity"
                if isinstance(stroke, FairingStroke)
                else "input seed-connected edge-path ball; fixed weights"
            ),
            automatic_symmetry=False,
            solver_history=solver_history,
        )
        if stroke.distance_mode is SurfaceDistance.EUCLIDEAN:
            report["support"] = (
                "Ambient Euclidean sphere with frozen radial weights; disconnected surfaces permitted"
            )
            report["centre_m"] = list(centre)
        if scheduled:
            report.update(
                response=stroke.response.value,
                substep_strengths=substeps,
                substep_participants=support_counts,
                displacement_cap_vertices_per_step=cap_counts,
                response_modified_by_safeguards=any(cap_counts) or any(halvings),
                support="All unprotected vertices reconsidered each substep; current-position Euclidean sphere/cubic weights; participant union",
            )
        if (
            isinstance(stroke, SmoothStroke)
            and stroke.stencil is SmoothStencil.MEAN_VALUE
        ):
            report.update(
                stencil=stroke.stencil.value,
                stencil_scope="Native positive mean-value; recorded vendor-response qualification applies only to uniform stencil",
            )
        if isinstance(stroke, ClayStripsStroke):
            report.update(
                support="Explicit lateral brush head and signed normal depth band; fixed input frame",
                brush_head=stroke.brush_head.to_dict(),
                support_bound_m=stroke._support_radius(),
                displacement_cap_vertices_per_step=cap_counts,
                response_modified_by_safeguards=any(cap_counts) or any(halvings),
            )
        if isinstance(stroke, HookStroke):
            report.update(
                requested_translation_m=list(stroke.translation_m),
                magnify=stroke.magnify,
                radial_falloff="sampled-linear"
                if stroke.falloff_samples is not None
                else "native-cubic",
                curve_samples=len(stroke.falloff_samples)
                if stroke.falloff_samples is not None
                else 0,
                displacement_cap_vertices_per_step=cap_counts,
                response_modified_by_safeguards=any(cap_counts) or any(halvings),
            )
        if stroke.normal_weighting is SurfaceNormalWeight.FRONT_FACING:
            report["angular_weighting"] = (
                "max(dot(input area-weighted vertex normal, direction),0)"
                if stroke.normal_estimation is SurfaceVertexNormal.AREA
                else "max(dot(input triangle-corner-angle vertex normal, direction),0)"
            )
        if stroke.normal_estimation is SurfaceVertexNormal.ANGLE:
            report["normal_estimation"] = "triangle-corner-angle"
        if delivery_reports:
            report["delivery_steps"] = delivery_reports
            report["response_modified_by_safeguards"] = (
                any(cap_counts)
                or any(halvings)
                or any(r["correction_changed_proposal"] for r in delivery_reports)
            )
        return _result(
            points,
            s.faces,
            s,
            sets,
            report,
            range(len(s.faces)),
            (),
            budget,
            checkpoint,
        )


def _checked_edge_split(kernel, source, edges, vertex_set_name, membership, budget):
    """Action-level canonical preservation and surface/lineage postconditions."""
    from dataclasses import replace
    from time import perf_counter

    started = perf_counter()
    budget, checkpoint = _work(budget)
    _destination(vertex_set_name, membership)
    snapshot, existing, _ = _capture(source, budget, checkpoint)
    marked = _requested_edges(
        edges, existing, len(snapshot.vertices), budget, checkpoint
    )
    checkpoint()
    remaining = budget.max_seconds - (perf_counter() - started)
    if remaining <= 0:
        checkpoint()
    result = kernel.split_edges(
        source,
        marked,
        vertex_set_name=vertex_set_name,
        membership=membership,
        budget=replace(budget, max_seconds=max(1e-9, remaining)),
    )
    checkpoint()
    if not isinstance(result, SurfaceResult):
        raise ValueError("Edge split kernel returned unsupported result")
    output, _, _ = _capture(result.materialize(), budget, checkpoint)
    count = len(snapshot.vertices)
    expected_parents = tuple((count + i, a, b) for i, (a, b) in enumerate(marked))
    if (
        result.edge_parents != expected_parents
        or len(output.vertices) != count + len(marked)
        or output.vertices[:count] != snapshot.vertices
    ):
        raise ValueError(
            "Edge split kernel violated midpoint lineage or source coordinates"
        )
    for i, a, b in expected_parents:
        expected = tuple(
            snapshot.vertices[a][k]
            + (snapshot.vertices[b][k] - snapshot.vertices[a][k]) / 2
            for k in range(3)
        )
        if output.vertices[i] != expected:
            raise ValueError("Edge split kernel changed requested midpoint")
    expected_sets = _updated_sets(
        snapshot.vertex_sets,
        tuple(i for i, _, _ in expected_parents),
        len(output.vertices),
        vertex_set_name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    if output.vertex_sets != expected_sets:
        raise ValueError("Edge split kernel violated named memberships")
    if len(result.face_sources) != len(output.faces):
        raise ValueError("Edge split kernel omitted face ancestry")
    mid = {(a, b): i for i, a, b in expected_parents}
    totals = [0.0] * len(snapshot.faces)
    children = [0] * len(snapshot.faces)
    expected_counts = []
    normals = []
    allowed = []
    for face in snapshot.faces:
        a, b, c = (snapshot.vertices[i] for i in face)
        normals.append(_cross(_sub(b, a), _sub(c, a)))
        new = [
            mid[_edge(face[j], face[(j + 1) % 3])]
            for j in range(3)
            if _edge(face[j], face[(j + 1) % 3]) in mid
        ]
        expected_counts.append(1 + len(new))
        allowed.append(set(face) | set(new))
    for i, (face, owner) in enumerate(zip(output.faces, result.face_sources)):
        if i % 128 == 0:
            checkpoint()
        if (
            type(owner) is not int
            or not 0 <= owner < len(snapshot.faces)
            or not set(face) <= allowed[owner]
        ):
            raise ValueError("Edge split kernel violated face ownership")
        a, b, c = (output.vertices[j] for j in face)
        cross = _cross(_sub(b, a), _sub(c, a))
        projected = _dot(cross, normals[owner]) / _dot(normals[owner], normals[owner])
        if projected <= 0:
            raise ValueError("Edge split kernel changed source orientation")
        totals[owner] += projected
        children[owner] += 1
    partitions = [{} for _ in snapshot.faces]
    seen = set()
    for face, owner in zip(output.faces, result.face_sources):
        key = tuple(sorted(face))
        if key in seen:
            raise ValueError("Edge split kernel duplicated a child face")
        seen.add(key)
        for a, b in zip(face, face[1:] + face[:1]):
            partitions[owner][a, b] = partitions[owner].get((a, b), 0) + 1
    for owner, face in enumerate(snapshot.faces):
        boundary = set()
        for a, b in zip(face, face[1:] + face[:1]):
            midpoint = mid.get(_edge(a, b))
            boundary.update(
                [(a, b)] if midpoint is None else [(a, midpoint), (midpoint, b)]
            )
        incidence = partitions[owner]
        if any(
            incidence.get(edge) != 1 or incidence.get(edge[::-1], 0) != 0
            for edge in boundary
        ):
            raise ValueError("Edge split kernel changed parent boundary partition")
        if any(
            count != 1 or (edge not in boundary and incidence.get(edge[::-1]) != 1)
            for edge, count in incidence.items()
        ):
            raise ValueError(
                "Edge split kernel has a gap or overlapping child partition"
            )
        checkpoint()
    if children != expected_counts or any(abs(total - 1) > 1e-9 for total in totals):
        raise ValueError("Edge split kernel changed represented surface")
    checkpoint()
    return result
