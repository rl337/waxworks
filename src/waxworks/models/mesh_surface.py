"""Bounded closed-triangle refinement and explicit surface-aware native strokes."""

import json
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from heapq import heappop, heappush

from waxworks.mesh_preview.container_mesh import Mesh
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
            multiplies radial strength by max(dot,0), using input area-weighted
            normalized vertex normals and normal_m; normal_min_dot must be0.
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

    def to_dict(self):
        """Serialize supported native stroke parameters, without geometry/evaluation."""
        result = {k: v for k, v in vars(self).items()}
        result["protected_vertices"] = list(self.protected_vertices.indices)
        if "plane" in result:
            result["plane"] = self.plane.to_dict()
        if isinstance(self, SmoothStroke) and self.response is SmoothResponse.JACOBI:
            result.pop("response")
        # Preserve legacy recipe identities when the additive controls are unused.
        if self.distance_mode is SurfaceDistance.GEODESIC:
            result.pop("distance_mode")
        if self.normal_weighting is SurfaceNormalWeight.HARD:
            result.pop("normal_weighting")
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
        )
        cls = next((c for c in types if c.__name__ == record["type"]), None)
        if cls is None or type(record["parameters"]) is not dict:
            raise ValueError("Unsupported native stroke")
        args = dict(record["parameters"])
        if "response" in args:
            args["response"] = SmoothResponse(args["response"])
        if "distance_mode" in args:
            args["distance_mode"] = SurfaceDistance(args["distance_mode"])
        if "normal_weighting" in args:
            args["normal_weighting"] = SurfaceNormalWeight(args["normal_weighting"])
        args["protected_vertices"] = VertexIndices(args.get("protected_vertices", ()))
        if "plane" in args:
            args["plane"] = MeshPlane(**args["plane"])
        try:
            return cls(**args)
        except TypeError as exc:
            raise ValueError("Invalid stroke parameters") from exc


@dataclass(frozen=True, kw_only=True)
class SmoothStroke(SurfaceStroke):
    """Uniform-neighbor Jacobi smoothing, fixed input support and protected IDs.

    Each iteration moves toward the arithmetic mean of edge neighbors, weighted
    by strength/falloff. This generally shrinks volume and is tessellation
    dependent; diagnostics measure actual volume and displacement changes.

    response defaults to SmoothResponse.JACOBI. SCHEDULED_LAPLACIAN follows
    the equation on SmoothResponse, requires iterations=1, Euclidean distance
    and no normal filtering. Its support/weights update each substep and capture
    is their union. The original-dab total motion cap and guards still apply;
    a modified result is not an unguarded measured-response match.
    """

    response: SmoothResponse = SmoothResponse.JACOBI

    def __post_init__(self):
        super().__post_init__()
        if type(self.response) is not SmoothResponse:
            raise ValueError("Expected typed SmoothResponse")
        if self.response is SmoothResponse.SCHEDULED_LAPLACIAN and (
            self.iterations != 1
            or self.distance_mode is not SurfaceDistance.EUCLIDEAN
            or self.normal_m is not None
        ):
            raise ValueError(
                "Scheduled Smooth requires one spatial dab without normal filtering"
            )

    def _delta(self, index, points, neighbors, centre, context):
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
    """

    plane: MeshPlane

    def __post_init__(self):
        super().__post_init__()
        if type(self.plane) is not MeshPlane:
            raise ValueError("Expected scrape MeshPlane")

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

    @abstractmethod
    def collapse(
        self,
        source,
        *,
        tolerance_m,
        max_collapses=512,
        protected_vertices=None,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Return globally qualified endpoint cleanup with explicit survivor maps."""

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


class PythonSurfaceKernel(SurfaceKernel):
    """Local CPU reference; collapse/fairing require optional NumPy, no files/GPU/cache."""

    def collapse(
        self,
        source,
        *,
        tolerance_m,
        max_collapses=512,
        protected_vertices=None,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Condition short edges with bounded endpoint retention and solid checks.

        tolerance_m bounds each original point's distance to its retained original
        endpoint; not a global surface-distance guarantee. max_collapses is0..10000.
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
                if distance < stroke.radius_m:
                    distances[i] = distance
        protected = set(stroke.protected_vertices.indices)
        normals = [[0.0, 0.0, 0.0] for _ in points]
        for a, b, c in s.faces:
            n = _cross(_sub(points[b], points[a]), _sub(points[c], points[a]))
            for i in (a, b, c):
                for k in range(3):
                    normals[i][k] += n[k]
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
            weights[i] = stroke._radial_weight(d) * stroke.strength * angular_weight
        participants = tuple(sorted(weights))
        halvings = []
        solver_history = []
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
            proposed = list(points)
            for i in participants:
                delta = stroke._delta(i, points, neighbors, centre, context)
                candidate = tuple(
                    points[i][k] + weights[i] * delta[k] for k in range(3)
                )
                total = _sub(candidate, s.vertices[i])
                length = math.hypot(*total)
                if length > stroke.max_displacement_m:
                    capped += 1
                    candidate = tuple(
                        s.vertices[i][k] + total[k] * stroke.max_displacement_m / length
                        for k in range(3)
                    )
                proposed[i] = candidate
            baseline = [
                _cross(_sub(points[b], points[a]), _sub(points[c], points[a]))
                for a, b, c in s.faces
            ]
            accepted = False
            for backtrack in range(25):
                checkpoint()
                scale = 2.0 ** (-backtrack)
                candidate = [
                    tuple(p[k] + scale * (q[k] - p[k]) for k in range(3))
                    for p, q in zip(points, proposed)
                ]
                accepted = True
                for fi, (a, b, c) in enumerate(s.faces):
                    if fi % 512 == 0:
                        checkpoint()
                    n = _cross(
                        _sub(candidate[b], candidate[a]),
                        _sub(candidate[c], candidate[a]),
                    )
                    if not all(math.isfinite(x) for x in n) or _dot(
                        n, baseline[fi]
                    ) <= 1e-8 * _dot(baseline[fi], baseline[fi]):
                        accepted = False
                        break
                if accepted:
                    break
            if not accepted:
                raise ValueError("Stroke cannot preserve local orientation")
            points = candidate
            halvings.append(backtrack)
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
            accepted_step_fractions=[2.0 ** (-n) for n in halvings],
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
