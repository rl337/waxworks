"""Editable triangle/quad faces, explicitly separate from triangle delivery."""

from __future__ import annotations

from dataclasses import dataclass, field
from threading import Event

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import (
    VertexIndices,
    VertexSet,
    _capture_sets,
    _reflection,
    _resolve,
)
from waxworks.models.mesh_transform import (
    MeshTransform,
    _faces,
    _finite_number,
    _vector,
)


class MeshTopologyStopped(RuntimeError):
    """Cooperative cancellation/deadline stopped a topology edit; no result."""


class LoopCutStopped(MeshTopologyStopped):
    """Loop-cut stop subtype retained for existing callers."""


@dataclass(frozen=True)
class MeshTopologyBudget:
    """Input/output limits and cooperative wall seconds for one CPU topology edit.

    max_seconds is finite in (0,300]. Vertex/face limits default to100000 and
    cannot exceed1M; max_triangles defaults200000 and cannot exceed2M. These
    independently bound both captured input and complete output. Faces have at
    most4corners, bounding incidence storage too. Memberships default/ceiling1M;
    each mesh permits1024sets and128characters per name. cancellation is a caller
    Event. The deadline covers capture, topology checks, construction and output
    validation, but cannot preempt a blocking native call. No GPU is used.
    Invalid budgets raise ValueError. No resources survive the call.
    """

    max_seconds: float = 10.0
    max_vertices: int = 100_000
    max_faces: int = 100_000
    max_triangles: int = 200_000
    max_vertex_set_memberships: int = 1_000_000
    cancellation: Event = field(default_factory=Event, compare=False, repr=False)

    def __post_init__(self):
        if not _finite_number(self.max_seconds) or not 0 < self.max_seconds <= 300:
            raise ValueError("Invalid loop-cut wall budget")
        for name, cap in (
            ("max_vertices", 1_000_000),
            ("max_faces", 1_000_000),
            ("max_triangles", 2_000_000),
            ("max_vertex_set_memberships", 1_000_000),
        ):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= cap:
                raise ValueError(f"Invalid loop-cut {name}")
        if not isinstance(self.cancellation, Event):
            raise ValueError("Expected a cancellation Event")


@dataclass(frozen=True)
class LoopCutBudget(MeshTopologyBudget):
    """Loop-cut budget with the same bounds as MeshTopologyBudget.

    Existing constructor fields/defaults and LoopCutStopped behavior are retained.
    """


@dataclass
class PolygonMesh:
    """Authoritative editable triangle/quad faces in metres, right-handed Z up.

    Args:
        name: Nonempty part name.
        role: Nonempty material role.
        vertices: XYZ position sequence; legacy builders may mutate the list.
        faces: Oriented3/4vertex cycles; no authoritative triangle copy is stored.
        vertex_sets: Optional named memberships, copied/normalized at construction.

    Functional methods capture/validate one source state and return independent
    geometry. Mutation during capture is unsupported; later source changes do not
    affect the captured operation. Direct topology-list mutations bypass correspondence guarantees.
    triangulated() fans each face from its first vertex with diagonal v0-v2 for
    quads. Nonplanar quads have that explicitly chosen piecewise-planar surface;
    loop_cut accepts only simple convex planar traversed quads. No implicit subdivision,
    UVs, skin bindings, implicit attribute interpolation or editor UI is implied.
    Invalid geometry/metadata raises ValueError at evaluation. No files accessed.

    >>> from waxworks.models import Cylinder
    >>> cage = Cylinder().control_mesh(12)
    >>> len(cage.faces), len(cage.triangulated().triangles)
    (36, 48)
    """

    name: str
    role: str
    vertices: list
    faces: list
    vertex_sets: dict = field(default_factory=dict)

    def subdivision_modifier(self, *, levels=2, sharp_edges=(), vertex_set_name=None, membership="add", budget=None):
        """Capture a deferred finite Catmull–Clark surface, preserving this cage.

        Closed manifold triangle/quad faces only; explicit infinite-sharp edge
        pairs, integer0..6levels. Optional name captures generated logical IDs
        with add/remove semantics. Existing IDs/sets survive, positions move at
        evaluation. ValueError rejects unsupported data; MeshTopologyStopped
        reports cancellation/deadline. No files, GPU, limit snap or implicit bake.
        """
        from waxworks.models.subdivision_surface import SubdivisionSurface
        return SubdivisionSurface(self, levels=levels, sharp_edges=sharp_edges,
            vertex_set_name=vertex_set_name, membership=membership, budget=budget)

    def __post_init__(self):
        self.vertex_sets = dict(
            _capture_sets(
                self.vertex_sets,
                len(self.vertices) if self.vertex_sets else 0,
                normalize=True,
            )
        )

    @classmethod
    def from_mesh(cls, mesh: Mesh) -> PolygonMesh:
        """Capture triangle delivery as explicit triangle cycles, preserving sets.

        No quad reconstruction, UV/binding transport or source mutation. Inputs
        are bounded to1Mvertices/2Mtriangles; invalid/richer geometry fails.
        """
        from waxworks.models.mesh_transform import MeshSnapshot

        snapshot = MeshSnapshot._capture(
            mesh, None, vertex_limit=1_000_000, triangle_limit=2_000_000
        )
        result = cls(
            snapshot.name,
            snapshot.role,
            list(snapshot.vertices),
            list(snapshot.triangles),
            dict(snapshot.vertex_sets),
        )
        _capture_polygon(result)
        return result

    def bisected(
        self,
        plane: MeshPlane,
        *,
        keep="positive",
        fill=True,
        cap_mode="convex",
        quad_mode="planar",
        tolerance_m=1e-9,
        vertex_set_name=None,
        membership="add",
        budget: MeshTopologyBudget | None = None,
    ) -> PolygonMesh:
        """Clip faces to one plane half-space, optionally filling one bounded cap.

        keep is positive/negative relative to plane.normal. tolerance_m is finite
        nonnegative metres; retained points within it may snap onto the plane.
        Filled cuts require closed consistent input and one cut boundary.
        cap_mode defaults to convex. Explicit star accepts only boundaries
        strictly visible from the arithmetic boundary-vertex mean: normalized
        radial wedges must have consistent sign, magnitude above1e-12 and one
        revolution (1e-8 rad tolerance). No alternate centre is searched. Modes
        are validated even when fill=False, where they have no capping effect.
        Collinear boundary vertices remain shared. Multiple/hole caps fail.
        quad_mode defaults to planar, rejecting crossed nonplanar quads. Explicit
        piecewise clips crossed quads through their v0-v2 triangle delivery,
        retaining untouched quad cycles. Internal diagonal intersections are
        shared within their source face only; source edges stay shared globally.
        At most two temporary jobs per input face are planned. Request/source/
        plane/mode record the conversion; no face-provenance attribute is added.
        fill=False preserves open cuts. No input shape is smoothed or repaired.
        Capture includes cut-boundary participants, new cap points and snapped
        survivors. Existing sets remap; new points gain no inherited membership.
        No-op misses return fresh geometry; empty output fails. ValueError rejects
        invalid geometry/parameters/budgets; MeshTopologyStopped stops work without
        partial output. No source mutation, attribute interpolation, GPU or files.
        """
        from waxworks.models.mesh_bisect import _bisect

        return _bisect(
            self,
            plane,
            keep,
            fill,
            tolerance_m,
            vertex_set_name,
            membership,
            budget,
            cap_mode,
            quad_mode,
        )

    def symmetry_modifier(
        self,
        plane: MeshPlane | None = None,
        *,
        source_side="positive",
        tolerance_m=1e-9,
        vertex_set_name=None,
        membership="add",
        budget: MeshTopologyBudget | None = None,
    ):
        """Return a MirroredMesh recipe with deferred reflected positions.

        Default plane is evaluated X=0. Closed consistent input is required.
        Clip the requested source side, remove plane-only faces, reflect winding
        and reuse logical seam IDs; no proximity-based global weld. Captured
        retained-half coordinates are stored; mirror XYZ is not allocated until
        explicit materialize()/triangulated(). Named sets retain
        surviving source/seam members, discard target members and never expand
        automatically onto new mirror vertices. Capture includes generated mirror
        and participating seam IDs. Repeating is geometrically idempotent; target
        metadata can change because it is discarded/regenerated. Tolerance/budgets
        and exceptions follow bisected(). Logical output limits apply now, even
        without position expansion. Temporary logical connectivity is validated.
        No CSG, repair, GPU, evaluated cache or source mutation.
        """
        from waxworks.models.mesh_bisect import _symmetrize

        return _symmetrize(
            self,
            MeshPlane() if plane is None else plane,
            source_side,
            tolerance_m,
            vertex_set_name,
            membership,
            budget,
        )

    def transform_modifier(
        self, transform: MeshTransform, *, pivot_m=(0, 0, 0), budget=None
    ):
        """Capture this mesh in an AffineMesh recipe without transforming XYZ.

        Full-mesh transform only, metres/Z-up; logical IDs/sets stay unchanged.
        Chained affine modifiers compose ordered matrices. Use materialize() for
        concrete editable geometry, then selected edits or topology operations.
        MeshTopologyBudget bounds capture/logical output; ValueError rejects
        invalid inputs, MeshTopologyStopped reports cancellation/deadline.
        Existing transformed()/scaled()/rotated()/translated() remain eager.
        """
        from waxworks.models.mesh_modifiers import _affine

        return _affine(self, transform, pivot_m, budget)

    def triangulated(self) -> Mesh:
        """Capture then fan-triangulate to a fresh Mesh, preserving named IDs.

        Bounded to1Mvertices/1Mfaces/2Mtriangles and1Mmemberships. Reject invalid,
        richer or collapsed data with ValueError. No polygon inference or files.
        """
        return _capture_polygon(self)._mesh()

    def loop_cut(
        self,
        seed_edge: tuple[int, int],
        *,
        fraction: float = 0.5,
        vertex_set_name: str | None = None,
        membership: str = "add",
        budget: LoopCutBudget | None = None,
    ) -> PolygonMesh:
        """Insert one ring through a closed planar convex quad strip.

        fraction in(0,1) locates (1-f)*a+f*b on directed seed_edge=(a,b).
        Endpoint correspondence is transported around the entire strip. Old
        vertices/IDs and memberships stay exact; new vertices append in sorted
        undirected-edge order. Optional destination captures only new IDs: add
        unions, remove subtracts, no name adds no membership. Existing sets do
        not automatically acquire interpolated points. Faces keep winding.

        Traversed planarity tolerance is max(1e-12metres, span*1e-9), with span the
        largest component difference from the first corner. Convexity is strict.
        Unsupported boundaries, triangle termination, twisted/nonmanifold strips,
        nonplanar/concave quads, malformed inputs or limits raise ValueError.
        LoopCutStopped reports cooperative timeout/cancellation. No partial output,
        source mutation, smoothing, open-strip support, GPU or files are implied.
        """
        from waxworks.models.mesh_loop_cut import _loop_cut

        return _loop_cut(self, seed_edge, fraction, vertex_set_name, membership, budget)

    def selected_vertices(self, vertices=None) -> VertexIndices:
        """Return fixed immutable IDs resolved on the captured polygon mesh."""
        snapshot = _capture_polygon(self)
        ids = _resolve(vertices, snapshot)
        return VertexIndices(
            tuple(range(len(snapshot.vertices))) if ids is None else ids
        )

    def vertex_set_names(self) -> tuple[str, ...]:
        """Return validated names in sorted order without modifying the source."""
        return tuple(name for name, _ in _capture_polygon(self).vertex_sets)

    def vertex_set(self, name: str) -> VertexIndices:
        """Retrieve fixed IDs; a missing/invalid name raises ValueError."""
        return self.selected_vertices(VertexSet(name))

    def with_vertex_set(
        self, name: str, vertices=None, *, membership="add"
    ) -> PolygonMesh:
        """Return fresh polygons with selected IDs unioned/subtracted into name.

        Named/box/index selectors and add/remove follow Mesh.with_vertex_set.
        Resolve against one captured state; preserve polygon cycles unchanged.
        """
        snapshot = _capture_polygon(self)
        edited = snapshot._mesh().with_vertex_set(name, vertices, membership=membership)
        return snapshot._from_mesh(edited)

    def transformed(
        self,
        transform: MeshTransform,
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ) -> PolygonMesh:
        """Apply Mesh's captured affine/membership contract, retaining polygon faces.

        Metres, fixed X/Y/Z degrees, explicit evaluated-coordinate pivot. Full
        reflection reverses cycles with the first vertex anchored, preserving
        the fan diagonal. Proper-subset reflections fail. No source mutation.
        """
        if not isinstance(transform, MeshTransform):
            raise ValueError("Expected a MeshTransform")
        snapshot = _capture_polygon(self)
        ids = _resolve(vertices, snapshot)
        reflected = _reflection(transform, ids, len(snapshot.vertices))
        edited = snapshot._mesh().transformed(
            transform,
            vertices=vertices,
            pivot_m=pivot_m,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )
        return snapshot._from_mesh(edited, reflected)

    def scaled(
        self,
        scale,
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ) -> PolygonMesh:
        """Return scaled polygons; factors/pivot/membership follow transformed()."""
        return self.transformed(
            MeshTransform(scale=scale),
            vertices=vertices,
            pivot_m=pivot_m,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def rotated(
        self,
        rotation_degrees,
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ) -> PolygonMesh:
        """Return polygons rotated in fixed XYZ degrees; see transformed()."""
        return self.transformed(
            MeshTransform(rotation_degrees=rotation_degrees),
            vertices=vertices,
            pivot_m=pivot_m,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def translated(
        self, offset_m, *, vertices=None, vertex_set_name=None, membership="add"
    ) -> PolygonMesh:
        """Return polygons translated in XYZ metres; see transformed()."""
        return self.transformed(
            MeshTransform(translation_m=offset_m),
            vertices=vertices,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def to_dict(self) -> dict:
        """Return fresh JSON-compatible polygon cycles/positions and named IDs.

        Reconstruct with ``PolygonMesh(**record)``; a subsequent loop cut retains
        editable connectivity. No delivery triangles or external files are stored.
        """
        snapshot = _capture_polygon(self)
        result = dict(
            name=snapshot.name,
            role=snapshot.role,
            vertices=[list(v) for v in snapshot.vertices],
            faces=[list(f) for f in snapshot.faces],
        )
        if snapshot.vertex_sets:
            result["vertex_sets"] = {
                name: list(ids.indices) for name, ids in snapshot.vertex_sets
            }
        return result


@dataclass(frozen=True)
class _PolygonSnapshot:
    name: str
    role: str
    vertices: tuple
    faces: tuple
    vertex_sets: tuple

    def _mesh(self):
        triangles = [t for face in self.faces for t in _triangles(face)]
        return Mesh(
            self.name, self.role, list(self.vertices), triangles, dict(self.vertex_sets)
        )

    def _from_mesh(self, mesh, reflected=False):
        faces = [
            (face[0], *reversed(face[1:])) if reflected else face for face in self.faces
        ]
        return PolygonMesh(
            self.name, self.role, list(mesh.vertices), faces, dict(mesh.vertex_sets)
        )


def _triangles(face):
    return tuple((face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1))


def _capture_polygon(source, checkpoint=None, budget=None):
    budget = (
        LoopCutBudget(
            max_vertices=1_000_000, max_faces=1_000_000, max_triangles=2_000_000
        )
        if budget is None
        else budget
    )
    if type(source) is not PolygonMesh or set(vars(source)) != {
        "name",
        "role",
        "vertices",
        "faces",
        "vertex_sets",
    }:
        raise ValueError(
            "Expected a plain PolygonMesh; richer attributes need explicit transport"
        )
    name, role = source.name, source.role
    if type(name) is not str or not name or type(role) is not str or not role:
        raise ValueError("Named polygon mesh and material role required")
    vertices = []
    faces = []
    triangles = []
    try:
        if (
            len(source.vertices) > budget.max_vertices
            or len(source.faces) > budget.max_faces
        ):
            raise ValueError("Polygon input geometry budget exceeded")
        for i, point in enumerate(source.vertices):
            if checkpoint and i % 512 == 0:
                checkpoint()
            if i >= budget.max_vertices:
                raise ValueError("Polygon vertex capture budget exceeded")
            vertices.append(_vector(point, "polygon vertex"))
        seen = set()
        for i, face in enumerate(source.faces):
            if checkpoint and i % 512 == 0:
                checkpoint()
            if i >= budget.max_faces:
                raise ValueError("Polygon face capture budget exceeded")
            if len(face) not in (3, 4):
                raise ValueError("Only triangle/quad face records are supported")
            face = tuple(face[j] for j in range(len(face)))
            if any(
                type(v) is not int or not 0 <= v < len(vertices) for v in face
            ) or len(set(face)) != len(face):
                raise ValueError("Indexed polygon cycles required")
            key = tuple(sorted(face))
            if key in seen:
                raise ValueError("Duplicate polygon face")
            seen.add(key)
            if len(triangles) + len(face) - 2 > budget.max_triangles:
                raise ValueError("Polygon triangulation budget exceeded")
            faces.append(face)
            triangles.extend(_triangles(face))
    except (TypeError, IndexError, KeyError, OverflowError) as exc:
        raise ValueError("Expected bounded coordinate and polygon face arrays") from exc
    _faces(triangles, vertices, checkpoint)
    sets = _capture_sets(
        source.vertex_sets, len(vertices), budget.max_vertex_set_memberships, checkpoint
    )
    return _PolygonSnapshot(name, role, tuple(vertices), tuple(faces), sets)
