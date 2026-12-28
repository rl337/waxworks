"""Explicit sampled sculpt dabs over the injected native surface kernel."""

import json
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from time import perf_counter

from waxworks.models.mesh_modifiers import _work
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import VertexIndices, _destination
from waxworks.models.mesh_surface import (
    CreaseStroke,
    ScrapeStroke,
    SmoothResponse,
    SmoothStroke,
    SurfaceDistance,
    SurfaceNormalWeight,
    _cross,
    _sub,
)
from waxworks.models.mesh_transform import _finite_number, _vector
from waxworks.models.polygon_mesh import (
    MeshTopologyStopped,
    PolygonMesh,
    _capture_polygon,
    _PolygonSnapshot,
)


@dataclass(frozen=True)
class BrushDab:
    """One explicit spatial sample; no cursor interpolation or surface projection.

    centre_m is evaluated XYZ metres, radius_m a positive sphere radius, strength
    in[0,1]. normal_m is an optional nonzero orientation, normalized at capture;
    local Scrape requires it to identify the facing surface. Invalid data raises
    ValueError. This value stores no mesh, UI state or execution services.
    """

    centre_m: tuple
    radius_m: float
    strength: float = 0.5
    normal_m: tuple | None = None

    def __post_init__(self):
        object.__setattr__(self, "centre_m", _vector(self.centre_m, "centre_m"))
        if not _finite_number(self.radius_m) or self.radius_m <= 0:
            raise ValueError("Dab radius must be positive finite metres")
        if not _finite_number(self.strength) or not 0 <= self.strength <= 1:
            raise ValueError("Dab strength must be in[0,1]")
        if self.normal_m is not None:
            n = _vector(self.normal_m, "normal_m")
            length = math.hypot(*n)
            if not length:
                raise ValueError("Dab orientation must be nonzero")
            object.__setattr__(self, "normal_m", tuple(x / length for x in n))


def _seed(mesh, dab, checkpoint):
    best = None
    for i, p in enumerate(mesh.vertices):
        if i % 512 == 0:
            checkpoint()
        d = math.dist(p, dab.centre_m)
        if d < dab.radius_m and (best is None or (d, i) < best):
            best = (d, i)
    if best is None:
        raise ValueError("Dab footprint contains no vertices")
    return best[1]


@dataclass(frozen=True, kw_only=True)
class SculptBrush(ABC):
    """Immutable native brush settings shared by explicitly sampled dabs.

    iterations is1..64 guarded steps per dab, with support frozen within that
    dab for the default responses; scheduled Smooth updates spatial weights per
    substep. max_displacement_m caps total motion per vertex per dab, not the path.
    front_faces_only enables continuous max(dot,0) weighting of input area-weighted
    vertex normals. Otherwise support has radial weighting only. Euclidean spheres
    can reach nearby disconnected surfaces; protect unwanted IDs explicitly.
    These are native operations, not Blender boundary/strength/parity claims.
    """

    iterations: int = 1
    max_displacement_m: float = 0.1
    front_faces_only: bool = False

    def __post_init__(self):
        if type(self.iterations) is not int or not 1 <= self.iterations <= 64:
            raise ValueError("Brush iterations must be1..64")
        if not _finite_number(self.max_displacement_m) or self.max_displacement_m <= 0:
            raise ValueError("Brush motion cap must be positive finite metres")
        if type(self.front_faces_only) is not bool:
            raise ValueError("Expected front_faces_only bool")

    def _parameters(self, mesh, dab, protected, checkpoint, normal):
        if self.front_faces_only and normal is None:
            raise ValueError("Front-facing brush needs a dab orientation")
        return dict(
            seed_vertex=_seed(mesh, dab, checkpoint),
            centre_m=dab.centre_m,
            radius_m=dab.radius_m,
            strength=dab.strength,
            iterations=self.iterations,
            max_displacement_m=self.max_displacement_m,
            protected_vertices=protected,
            distance_mode=SurfaceDistance.EUCLIDEAN,
            normal_m=normal if self.front_faces_only else None,
            normal_weighting=SurfaceNormalWeight.FRONT_FACING
            if self.front_faces_only
            else SurfaceNormalWeight.HARD,
        )

    @abstractmethod
    def _stroke(self, mesh, dab, protected, checkpoint):
        """Build a typed native stroke and geometric sampling receipt."""


@dataclass(frozen=True, kw_only=True)
class SmoothBrush(SculptBrush):
    """Native edge-neighbour averaging with per-dab spatial falloff.

    Uses SmoothStroke's Jacobi semantics and orientation guard. It may shrink
    volume and depends on tessellation; it is not measured Blender Sculpt Smooth
    boundary handling or strength scheduling. Recompute support on the next dab.
    An explicit SmoothResponse.SCHEDULED_LAPLACIAN instead uses the documented
    squared-strength substep schedule and current-position weights. It requires
    iterations=1 and front_faces_only=False; unsupported combinations reject.
    Qualified warmed-reference fixtures do not establish general brush parity.
    """

    response: SmoothResponse = SmoothResponse.JACOBI

    def __post_init__(self):
        super().__post_init__()
        if type(self.response) is not SmoothResponse:
            raise ValueError("Expected typed SmoothResponse")
        if self.response is SmoothResponse.SCHEDULED_LAPLACIAN and (
            self.iterations != 1 or self.front_faces_only
        ):
            raise ValueError(
                "Scheduled Smooth requires one spatial dab without normal filtering"
            )

    def _stroke(self, mesh, dab, protected, checkpoint):
        return SmoothStroke(
            **self._parameters(mesh, dab, protected, checkpoint, dab.normal_m),
            response=self.response,
        ), {}


@dataclass(frozen=True, kw_only=True)
class ScrapeBrush(SculptBrush):
    """Scrape toward an area-derived local plane, recomputed before each dab.

    Sample input triangles whose centroids lie strictly inside the spatial radius
    and whose geometric normals face dab.normal_m. Weight centroids and unit
    normals by positive projected area toward that supplied orientation, before
    per-vertex influence weighting. Protected
    geometry still contributes to the plane. Reject empty/cancelling samples;
    never fall back to an axis. Push only the positive side toward the plane.
    plane_offset_m is a signed offset along its normal, in metres, default0.
    This centroid-sampled estimator is explicit and triangulation-dependent;
    partial triangle clipping and Blender plane-estimator parity are unqualified.
    """

    plane_offset_m: float = 0.0

    def __post_init__(self):
        super().__post_init__()
        if not _finite_number(self.plane_offset_m):
            raise ValueError("Plane offset must be finite metres")

    def _stroke(self, mesh, dab, protected, checkpoint):
        if dab.normal_m is None:
            raise ValueError("Local Scrape needs an oriented dab")
        normal = [0.0, 0.0, 0.0]
        centre = [0.0, 0.0, 0.0]
        area = 0.0
        samples = 0
        for i, face in enumerate(mesh.faces):
            if i % 512 == 0:
                checkpoint()
            if len(face) != 3:
                raise ValueError("Brushes require closed explicit triangles")
            a, b, c = [mesh.vertices[j] for j in face]
            n = _cross(_sub(b, a), _sub(c, a))
            length = math.hypot(*n)
            mid = tuple((a[k] + b[k] + c[k]) / 3 for k in range(3))
            facing = (
                sum(n[k] * dab.normal_m[k] for k in range(3)) / length if length else 0
            )
            if math.dist(mid, dab.centre_m) >= dab.radius_m or facing <= 0:
                continue
            area += length * facing
            samples += 1
            for k in range(3):
                normal[k] += facing * n[k]
                centre[k] += length * facing * mid[k]
        length = math.hypot(*normal)
        if not area or length <= 1e-12 * area:
            raise ValueError("Local Scrape plane is empty or cancelling")
        n = tuple(v / length for v in normal)
        point = tuple(centre[k] / area + self.plane_offset_m * n[k] for k in range(3))
        plane = MeshPlane(point, n)
        stroke = ScrapeStroke(
            plane=plane, **self._parameters(mesh, dab, protected, checkpoint, n)
        )
        return stroke, dict(
            sampled_plane=plane.to_dict(),
            sampled_triangles=samples,
            sampled_projected_area_m2=area / 2,
        )


@dataclass(frozen=True, kw_only=True)
class CreaseBrush(SculptBrush):
    """Sampled native planar pinch/inset using an explicit oriented dab.

    The plane passes through dab.centre_m with its normalized outward normal.
    inset_m is nonnegative metres per dab; pinch is a fraction in[0,1]. Existing
    CreaseStroke divides both across iterations, with fixed input support and
    radial weights per dab. Recompute on each next dab, preserving protection,
    per-dab total motion caps and guards. The centre is supplied, not projected
    onto a surface automatically. Zero pinch makes a normal-inset valley only.
    This is not Blender Crease strength/pressure or feature-construction parity.
    """

    inset_m: float = 0.01
    pinch: float = 0.1

    def __post_init__(self):
        super().__post_init__()
        if not _finite_number(self.inset_m) or self.inset_m < 0:
            raise ValueError("Crease inset must be nonnegative finite metres")
        if not _finite_number(self.pinch) or not 0 <= self.pinch <= 1:
            raise ValueError("Crease pinch must be in[0,1]")

    def _stroke(self, mesh, dab, protected, checkpoint):
        if dab.normal_m is None:
            raise ValueError("Crease requires an oriented dab")
        plane = MeshPlane(dab.centre_m, dab.normal_m)
        return CreaseStroke(
            plane=plane,
            inset_m=self.inset_m,
            pinch=self.pinch,
            **self._parameters(mesh, dab, protected, checkpoint, dab.normal_m),
        ), {"crease_plane": plane.to_dict()}


class BrushStrokeFailed(ValueError):
    """A failed dab accepted no path result; dab_index identifies its zero-based index."""

    def __init__(self, dab_index, reason):
        self.dab_index = dab_index
        super().__init__(f"Brush dab{dab_index} failed: {reason}")


@dataclass(frozen=True)
class BrushStrokePath:
    """Ordered native brush samples with fixed topology and atomic evaluation.

    brush is SmoothBrush, ScrapeBrush or CreaseBrush; dabs is a nonempty tuple/list of at most
    256 BrushDab values, captured as an immutable tuple. No spacing interpolation,
    pressure inference or sampling-density invariance. The application action
    supplies its injected SurfaceKernel. Every dab uses the current mesh, then
    freezes its plane/support for that dab, except scheduled Smooth recalculates
    spatial weights at each substep. One cumulative MeshTopologyBudget
    covers capture, all dabs and final result capture; cancellation propagates as
    MeshTopologyStopped. BrushStrokeFailed reports other per-dab errors without
    returning an accepted partial mesh. Input coordinates/topology/sets stay intact.
    No files, normals export, remeshing, GPU, hidden UI state or global validation.
    """

    brush: SculptBrush
    dabs: tuple

    def __post_init__(self):
        if not isinstance(self.brush, SculptBrush):
            raise ValueError("Expected typed SculptBrush")
        if (
            type(self.dabs) not in (tuple, list)
            or not 1 <= len(self.dabs) <= 256
            or any(type(d) is not BrushDab for d in self.dabs)
        ):
            raise ValueError("Expected1..256 BrushDab values")
        object.__setattr__(self, "dabs", tuple(self.dabs))

    def to_dict(self):
        """Return a plain replay recipe, with metres and explicit typed brush tag."""
        parameters = dict(vars(self.brush))
        if (
            isinstance(self.brush, SmoothBrush)
            and self.brush.response is SmoothResponse.JACOBI
        ):
            parameters.pop("response")
        return dict(
            schema="waxworks.brush-path/1",
            brush=dict(type=type(self.brush).__name__, parameters=parameters),
            dabs=[dict(vars(d)) for d in self.dabs],
        )

    @classmethod
    def from_dict(cls, record):
        """Decode the versioned Smooth/Scrape/Crease recipe; malformed data raises ValueError."""
        if (
            type(record) is not dict
            or set(record) != {"schema", "brush", "dabs"}
            or record["schema"] != "waxworks.brush-path/1"
        ):
            raise ValueError("Expected brush-path/1 recipe")
        try:
            b = record["brush"]
            types = {
                "SmoothBrush": SmoothBrush,
                "ScrapeBrush": ScrapeBrush,
                "CreaseBrush": CreaseBrush,
            }
            if (
                set(b) != {"type", "parameters"}
                or type(record["dabs"]) is not list
                or not 1 <= len(record["dabs"]) <= 256
            ):
                raise ValueError("Invalid brush fields")
            parameters = dict(b["parameters"])
            if "response" in parameters:
                parameters["response"] = SmoothResponse(parameters["response"])
            return cls(
                types[b["type"]](**parameters),
                [BrushDab(**d) for d in record["dabs"]],
            )
        except (KeyError, TypeError) as error:
            raise ValueError("Invalid brush path") from error

    def evaluate(
        self,
        source,
        kernel,
        *,
        protected_vertices=None,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Execute using an explicit SurfaceKernel; return BrushStrokeResult atomically.

        source is a plain closed triangle PolygonMesh. protected_vertices is
        VertexIndices, default empty. Optional capture unions/removes participants
        per dab using existing membership rules. Existing other sets/IDs persist.
        Limits/errors/cancellation use the path contract above; no partial result.
        """
        started = perf_counter()
        budget, checkpoint = _work(budget)
        deadline = started + budget.max_seconds
        _destination(vertex_set_name, membership)
        protected = (
            VertexIndices(()) if protected_vertices is None else protected_vertices
        )
        if type(protected) is not VertexIndices:
            raise ValueError("Expected protected VertexIndices")
        snapshot = _capture_polygon(source, checkpoint, budget)
        if any(i >= len(snapshot.vertices) for i in protected.indices):
            raise ValueError("Protected brush ID out of range")
        current = PolygonMesh(
            snapshot.name,
            snapshot.role,
            list(snapshot.vertices),
            list(snapshot.faces),
            dict(snapshot.vertex_sets),
        )
        receipts = []
        for index, dab in enumerate(self.dabs):
            checkpoint()
            try:
                stroke, sampled = self.brush._stroke(
                    current, dab, protected, checkpoint
                )
                remaining = deadline - perf_counter()
                if remaining <= 0:
                    raise MeshTopologyStopped("Brush path stopped")
                result = kernel.sculpt(
                    current,
                    stroke,
                    vertex_set_name=vertex_set_name,
                    membership=membership,
                    budget=replace(budget, max_seconds=remaining),
                )
                current = result.materialize()
                diagnostics = json.loads(result._diagnostics_json)
                receipts.append(
                    dict(
                        index=index,
                        dab=dict(vars(dab)),
                        stroke_type=type(stroke).__name__,
                        **sampled,
                        diagnostics=diagnostics,
                    )
                )
                checkpoint()
            except ValueError as error:
                raise BrushStrokeFailed(index, str(error)) from error
        final = _capture_polygon(current, checkpoint, budget)
        checkpoint()
        result = object.__new__(BrushStrokeResult)
        object.__setattr__(result, "_snapshot", final)
        object.__setattr__(
            result, "_receipts_json", json.dumps(receipts, allow_nan=False)
        )
        return result


@dataclass(frozen=True, init=False)
class BrushStrokeResult:
    """Immutable final snapshot and bounded per-dab receipts, without intermediate meshes.

    Produced by BrushStrokePath.evaluate or AssetActions.sculpt_stroke. materialize
    and to_dict allocate independent containers; editing them cannot affect this
    result. No stored UI/history session, file side effects or accepted partials.
    """

    _snapshot: _PolygonSnapshot = field(repr=False)
    _receipts_json: str = field(repr=False)

    def materialize(self):
        """Allocate a fresh final PolygonMesh, preserving exact IDs/named sets."""
        s = self._snapshot
        return PolygonMesh(
            s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
        )

    def to_dict(self):
        """Return final mesh plus independent JSON-compatible per-dab diagnostics."""
        return dict(
            schema="waxworks.brush-result/1",
            mesh=self.materialize().to_dict(),
            dabs=json.loads(self._receipts_json),
        )
