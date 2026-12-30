"""Editable polygon faces, explicitly separate from triangle delivery."""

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
    """Authoritative editable polygon faces in metres, right-handed Z up.

    Args:
        name: Nonempty part name.
        role: Nonempty material role.
        vertices: XYZ position sequence; legacy builders may mutate the list.
        faces: Oriented3/4cycles or strictly convex planar5..256corner n-gons.
            No authoritative triangle copy is stored.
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

    def edit(self):
        """Capture an immutable selection-based functional edit context.

        Return MeshEdit with all vertices selected. select()/transforms/set storage
        return fresh contexts; materialize() returns independent PolygonMesh data.
        Existing eager operations remain unchanged. No global selection, deferred
        execution graph, implicit topology remapping or backend discovery.
        """
        from waxworks.models.mesh_edit_context import MeshEdit

        return MeshEdit(self)

    def inward_shell_modifier(self, *, thickness_m, directions, vertex_set_name=None, membership="add", budget=None):
        """Capture a fixed-outer inward shell of one oriented triangle/quad disk.

        Positive thickness_m is metres; directions supplies one finite unit
        outward offset direction per vertex. Return immutable InwardShell with
        logical counts; no inner coordinates allocated until materialize().
        Outer IDs/sets remain; appended inner IDs capture only when named.
        MeshTopologyBudget bounds capture/output; invalid fields/topology raise
        ValueError, cancellation/deadline MeshTopologyStopped. Materialization
        additionally rejects unqualified closed solids using the surface extra.
        No auto normals, even-thickness correction, files, GPU or other-object
        collision check. See InwardShell for the narrow supported contract.
        """
        from waxworks.models.mesh_inward_shell import InwardShell
        return InwardShell(self, thickness_m=thickness_m, directions=directions,
            vertex_set_name=vertex_set_name, membership=membership, budget=budget)

    def normal_modifier(self, *, smooth_faces=True, sharp_edges=(), budget=None):
        """Capture polygon-angle shading without allocating delivery normals.

        Bool or explicit per-face smooth flags; existing unique sharp edge pairs.
        Return PolygonNormals with unchanged authored IDs/sets. Evaluate explicitly
        through AssetActions.evaluate_normals or an explicit PolygonNormalKernel.
        No geometry edits, automatic subdivision-crease coupling, face-state
        transport through later edits, files or default-normal migration.
        """
        from waxworks.models.polygon_normals import PolygonNormals

        return PolygonNormals(self, smooth_faces=smooth_faces, sharp_edges=sharp_edges, budget=budget)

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

    def flipped_edges(self, edges, *, kernel, plane, protected_edges=(), fixed_faces=(), budget=None):
        """Return a captured ordered edge-flip result through an explicit kernel.

        Closed triangle solid in metres/Z-up. MeshPlane qualifies affected convex
        projected quads; edges are current vertex-ID pairs in execution order.
        Vertex coordinates/IDs/sets stay exact; face geometry and normals change.
        Protected existing edges and fixed face slots reject touching steps.
        Return EdgeFlipResult with composed operation ancestors, not material
        face correspondence. ValueError or MeshTopologyStopped fails atomically;
        budget covers capture, kernel and caller replay. No service construction,
        automatic search, shading transport, files or unchanged-surface claim.
        """
        from waxworks.models.mesh_edge_flip import _checked_flip_edges
        return _checked_flip_edges(kernel, self, edges, plane=plane,
                                  protected_edges=protected_edges, fixed_faces=fixed_faces, budget=budget)

    def collapsed_edges(self, *, kernel, tolerance_m, max_collapses=512, edges=None, protected_vertices=None, vertex_set_name=None, membership="add", budget=None):
        """Return endpoint-cleanup SurfaceResult through an explicit SurfaceKernel.

        Metres/Z-up, closed triangle input; named survivors remap, deleted members
        disappear and ancestry remains separate. Kernel requires complete static
        solid qualification and bounds count/time/point displacement. No implicit
        execution service, shading transport or source mutation.
        edges=None retains global eligibility; a bounded list/tuple of existing
        source vertex pairs targets only those edges, empty targets none. Pairs
        normalize; deleted endpoints are never retargeted. Invalid requests or
        unsupported/substituting kernels raise ValueError. Cooperative count/time
        bounds and membership semantics are unchanged; results record target outcomes.

        >>> from waxworks.mesh import PolygonMesh, PythonSurfaceKernel
        >>> collapse_source = PolygonMesh('tetra', 'primitive',
        ...     [(0,0,0),(1,0,0),(0,1,0),(0,0,1)],
        ...     [(0,2,1),(0,1,3),(0,3,2),(1,2,3)])
        >>> collapse_result = collapse_source.collapsed_edges(kernel=PythonSurfaceKernel(),
        ...     tolerance_m=.1, edges=[])
        >>> collapse_result.to_dict()['diagnostics']['requested_edges']
        []
        >>> collapse_result.materialize().to_dict() == collapse_source.to_dict()
        True
        """
        from waxworks.models.mesh_collapse import _checked_edge_collapse
        return _checked_edge_collapse(kernel, self, tolerance_m=tolerance_m,
            max_collapses=max_collapses, edges=edges, protected_vertices=protected_vertices,
            vertex_set_name=vertex_set_name, membership=membership, budget=budget)

    def refined_edges(self, *, kernel, target_edge_m, max_passes=8, vertex_set_name=None, membership="add", budget=None):
        """Return bounded triangle SurfaceResult using an explicitly supplied kernel.

        Source remains unchanged; target is positive metres,0..8passes. Preserve
        original IDs/sets; generated midpoint capture is optional. SurfaceKernel
        owns execution, resource errors and cooperative stops. No implicit kernel
        construction, polygon triangulation, collapse or shading transport.
        """
        return kernel.refine(self,target_edge_m=target_edge_m,max_passes=max_passes,
            vertex_set_name=vertex_set_name,membership=membership,budget=budget)

    def sculpted(self, stroke, *, kernel, vertex_set_name=None, membership="add", budget=None):
        """Return bounded native stroke SurfaceResult through an explicit kernel.

        Plain closed triangle surface and SurfaceStroke, metres/Z-up. Preserve
        topology and source; optionally capture participants. SurfaceKernel
        supplies support/orientation/budget semantics. No implicit shading or
        symmetry; callers explicitly recompute normals after displacement.
        """
        return kernel.sculpt(self,stroke,vertex_set_name=vertex_set_name,
            membership=membership,budget=budget)

    def tessellation_modifier(self, *, budget=None):
        """Capture BoundaryOnlyTessellation without allocating delivery geometry.

        Retain authored IDs/sets and polygon snapshot. Deterministic v0 fans;
        n-gons must be strictly convex and planar. MeshTopologyBudget bounds
        capture and logical output; ValueError rejects unsupported input and
        MeshTopologyStopped reports cancellation/deadline. No files or cache.
        """
        from waxworks.models.mesh_tessellation import BoundaryOnlyTessellation

        return BoundaryOnlyTessellation(self, budget=budget)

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

    def split_by_plane(
        self, plane: MeshPlane, *, quad_mode="planar", tolerance_m=1e-9,
        vertex_set_name=None, membership="add", budget=None,
    ) -> PolygonMesh:
        """Insert shared plane intersections, retaining both sides without a cap.

        Closed manifold triangle/quad surface in metres/Z-up. Old IDs and named
        memberships remain; points within tolerance_m snap to the plane. New
        intersections append by source-edge identity without inherited sets.
        Optional destination captures new, snapped and existing transverse plane
        vertices (incident to both sides); a tangent/missed plane captures none
        unless snapping moves a vertex. Coplanar faces occur once. add/remove
        membership follows with_vertex_set. Source and result are independent.

        Crossed quads require planar convex faces by default; explicit piecewise
        splits their existing v0-v2 delivery triangles, preserving local diagonal
        identity. Untouched faces remain. MeshTopologyBudget bounds capture,
        output and cooperative time. Invalid/unsupported geometry or limits raise
        ValueError; MeshTopologyStopped reports cancellation/deadline. No CSG,
        topology reduction, quad inference, files, GPU or subdivision is implied.
        """
        from waxworks.models.mesh_plane_split import _split

        return _split(self, plane, tolerance_m, vertex_set_name, membership, budget, quad_mode)

    def selected_vertices(self, vertices=None) -> VertexIndices:
        """Return fixed immutable IDs resolved on the captured polygon mesh."""
        snapshot = _capture_polygon(self)
        ids = _resolve(vertices, snapshot)
        return VertexIndices(
            tuple(range(len(snapshot.vertices))) if ids is None else ids
        )

    def union_modifier(self, other, *, left_label="left", right_label="right",
                       left_corner_normals=None, right_corner_normals=None,
                       collision_policy="error", vertex_set_name=None):
        """Capture a deferred binary MeshUnion; no Boolean or implicit allocation.

        Sources are explicit metric PolygonMeshes. Optional corner normals follow
        triangulated face/corner order; absent means flat shading. Equal set names
        reject by default; namespace explicitly renames only collisions. A supplied
        capture name later unions generated output IDs without inheritance. Explicit
        evaluation needs an injected/local kernel; see MeshUnion/UnionOperand for
        protection, supported solids, budgets and failure semantics. No source edit.
        """
        from waxworks.models.mesh_union import MeshUnion, UnionOperand

        return MeshUnion(UnionOperand(left_label,self,corner_normals=left_corner_normals),
            UnionOperand(right_label,other,corner_normals=right_corner_normals),
            collision_policy=collision_policy,vertex_set_name=vertex_set_name)

    def displaced(self, displacements_m, *, vertices=None, vertex_set_name=None,
                  membership="add", budget=None) -> PolygonMesh:
        """Return polygons moved by one finite XYZ metre vector per source ID.

        Capture source, selector and indexed vectors; None selects all vertices.
        Require zero vectors outside the selection. Preserve unselected points,
        face cycles, indices and old sets. Optional destination captures the whole
        selection, including zero-motion participants, with add/remove semantics.
        Output containers are independent. MeshTopologyBudget bounds capture,
        geometry, metadata and cooperative time. Invalid/nonfinite inputs, limits,
        overflow or collapsed delivery triangles raise ValueError;
        MeshTopologyStopped reports cancellation/deadline. Winding is unchanged;
        folds, inversions or self-intersections are not automatically detected or
        repaired. No files, rig binding, field evaluation, GPU or CSG is implied.
        """
        from waxworks.models.mesh_displacement import _displace

        return _displace(self, displacements_m, vertices, vertex_set_name, membership, budget)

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
        result = PolygonMesh(
            self.name, self.role, list(mesh.vertices), faces, dict(mesh.vertex_sets)
        )
        _capture_polygon(result)
        return result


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
            if not 3 <= len(face) <= 256:
                raise ValueError("Polygon faces require3..256corners")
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
            if len(face) > 4:
                _qualify_ngon(face, vertices, checkpoint)
            faces.append(face)
            triangles.extend(_triangles(face))
    except (TypeError, IndexError, KeyError, OverflowError) as exc:
        raise ValueError("Expected bounded coordinate and polygon face arrays") from exc
    _faces(triangles, vertices, checkpoint)
    sets = _capture_sets(
        source.vertex_sets, len(vertices), budget.max_vertex_set_memberships, checkpoint
    )
    return _PolygonSnapshot(name, role, tuple(vertices), tuple(faces), sets)


def _reject_ngons(snapshot, operation):
    if any(len(face) > 4 for face in snapshot.faces):
        raise ValueError(f"{operation} supports triangle/quad faces only; n-gons require explicit tessellation")


def _qualify_ngon(face, vertices, checkpoint=None):
    """Strict half-plane certificate in a translated/scaled local plane frame."""
    import math

    origin = vertices[face[0]]
    points = [tuple(vertices[i][k]-origin[k] for k in range(3)) for i in face]
    scale = max(math.hypot(*p) for p in points)
    if not scale or not math.isfinite(scale):
        raise ValueError("Degenerate n-gon extent")
    guard = 128*math.ulp(max(abs(x) for i in face for x in vertices[i]))/scale
    if guard > 1e-6:
        raise ValueError("Insufficient precision for n-gon qualification")
    points = [tuple(x/scale for x in p) for p in points]

    def cross(a, b):
        return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

    candidates = [cross(points[i], points[i+1]) for i in range(1,len(points)-1)]
    normal = max(candidates,key=lambda p: math.hypot(*p))
    length = math.hypot(*normal)
    if length <= max(1e-12, guard):
        raise ValueError("Degenerate n-gon plane")
    normal = tuple(x/length for x in normal)
    if any(abs(sum(a*b for a,b in zip(p,normal))) > max(1e-10,guard) for p in points):
        raise ValueError("N-gon must be planar")
    for i,a in enumerate(points):
        if checkpoint:
            checkpoint()
        b=points[(i+1)%len(points)]
        edge=tuple(b[k]-a[k] for k in range(3))
        for j,p in enumerate(points):
            if j in (i,(i+1)%len(points)):
                continue
            v=tuple(p[k]-a[k] for k in range(3))
            side=sum(x*y for x,y in zip(cross(edge,v),normal))
            if side <= max(1e-12,guard):
                raise ValueError("N-gon must be simple and strictly convex")
