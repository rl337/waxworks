"""Immutable mirror/affine recipes with explicit logical and allocated geometry."""

from __future__ import annotations

import math
from dataclasses import dataclass

from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import VertexIndices, _capture_sets, _name
from waxworks.models.mesh_transform import MeshTransform, _vector
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon


def _work(budget):
    from waxworks.models.mesh_bisect import _context

    return _context(MeshPlane(), "positive", 0, None, "add", budget)


class _ModifierValue:
    @property
    def logical_vertex_count(self) -> int:
        """Number of vertices a materialized result will contain, not an allocation."""
        return self._count

    @property
    def logical_face_count(self) -> int:
        """Number of evaluated polygon cycles, without storing their expansion."""
        return self._face_count

    @property
    def logical_triangle_count(self) -> int:
        """Number of delivery triangles under the polygon fan rule."""
        return self._triangle_count

    @property
    def stored_vertex_count(self) -> int:
        """Retained XYZ coordinate records counted once, excluding metadata/temporaries.

        This is not a byte-size estimate. Logical correspondences, polygon cycles,
        named sets, matrices and temporary validation records also consume memory.
        """
        source = self._half if type(self) is MirroredMesh else self._source
        return (
            len(source.vertices)
            if hasattr(source, "vertices")
            else source.stored_vertex_count
        )

    def logical_vertex_set_names(self) -> tuple[str, ...]:
        """Return sorted explicit set names in this recipe's logical index domain."""
        return tuple(name for name, _ in self._sets)

    def logical_vertex_set(self, name: str):
        """Return immutable logical IDs; unknown/invalid names raise ValueError.

        IDs refer to the eventual materialized vertex ordering. This query does
        not allocate or evaluate reflected/transformed XYZ coordinates.
        """
        _name(name)
        for key, ids in self._sets:
            if key == name:
                return ids
        raise ValueError(f"Unknown vertex set: {name}")

    def transform_modifier(
        self, transform: MeshTransform, *, pivot_m=(0, 0, 0), budget=None
    ) -> AffineMesh:
        """Append a full-mesh affine modifier; positions remain deferred.

        Metres/Z-up, pivot in evaluated coordinates; operation order is retained.
        Adjacent affine matrices compose, never moving across reflection. Logical
        IDs/sets remain unchanged. Selected edits/capture names are not accepted;
        materialize explicitly for those. Invalid parameters/limits raise
        ValueError; MeshTopologyStopped reports cooperative cancellation/deadline.
        """
        return _affine(self, transform, pivot_m, budget)

    def materialize(self, *, budget=None) -> PolygonMesh:
        """Allocate and validate fresh editable XYZ/cycles with logical IDs intact.

        The caller's MeshTopologyBudget is checked against the complete output
        before expansion, and covers generation/validation. Actual nonfinite or
        collapsed transformed geometry raises ValueError here. Cancellation or
        deadline raises MeshTopologyStopped; no partial mesh or evaluated cache is
        published. Repeated calls own independent mutable containers. CPU only.
        """
        budget, checkpoint = _work(budget)
        return self._materialize(budget, checkpoint)

    def _materialize(self, budget, checkpoint):
        _check_counts(self, budget)
        points = list(self._points(checkpoint))
        faces = []
        for i, face in enumerate(self._faces()):
            if i % 512 == 0:
                checkpoint()
            faces.append(face)
        result = PolygonMesh(self._name, self._role, points, faces, dict(self._sets))
        _capture_polygon(result, checkpoint, budget)
        checkpoint()
        return result

    def triangulated(self, *, budget=None):
        """Explicit delivery boundary: allocate a fresh concrete triangle Mesh.

        Uses materialize's limits/errors and deterministic v0 fan diagonals.
        No implicit persistent cache, renderer, export, device or files.
        """
        from waxworks.mesh_preview.container_mesh import Mesh

        budget, checkpoint = _work(budget)
        result = self._materialize(budget, checkpoint)
        triangles = []
        for i, face in enumerate(result.faces):
            if i % 512 == 0:
                checkpoint()
            triangles.extend(
                (face[0], face[j], face[j + 1]) for j in range(1, len(face) - 1)
            )
        checkpoint()
        return Mesh(
            result.name, result.role, result.vertices, triangles, result.vertex_sets
        )


@dataclass(frozen=True, init=False)
class MirroredMesh(_ModifierValue):
    """Captured source half plus deferred reflection, not a mutable PolygonMesh.

    Construct with PolygonMesh.symmetry_modifier(), not this class directly.
    Source half positions are retained; mirror XYZ positions are not allocated
    until materialize()/triangulated(). No ambiguous vertices/faces properties or
    eager editing methods are exposed. Logical IDs are retained-half order then
    reflected non-seam vertices in retained order; seam IDs are reused once.
    Topology is validated using temporary logical incidence/link structures.
    New mirror IDs inherit no named sets. Source mutations cannot affect this
    immutable value. This is reflection, not subdivision or smoothing.

    >>> from waxworks.models import Cylinder
    >>> virtual = Cylinder().control_mesh(12).symmetry_modifier()
    >>> virtual.logical_vertex_count > virtual.stored_vertex_count
    True
    >>> len(virtual.materialize().vertices) == virtual.logical_vertex_count
    True
    """

    _half: object
    _plane: MeshPlane
    _seam: frozenset
    _mirror_ids: tuple
    _offplane: tuple
    _sets: tuple
    _count: int
    _face_count: int
    _triangle_count: int
    _name: str
    _role: str

    def __init__(self):
        raise TypeError(
            "Use PolygonMesh.symmetry_modifier() or MirroredMesh.from_dict()"
        )

    def _faces(self):
        yield from self._half.faces
        for face in self._half.faces:
            yield tuple(self._mirror_ids[v] for v in (face[0], *reversed(face[1:])))

    def _points(self, checkpoint):
        from waxworks.models.mesh_bisect import _distance

        guard = 64 * math.ulp(max(abs(x) for p in self._half.vertices for x in p))
        for i, point in enumerate(self._half.vertices):
            if i % 512 == 0:
                checkpoint()
            yield point
        for i, v in enumerate(self._offplane):
            if i % 512 == 0:
                checkpoint()
            point = self._half.vertices[v]
            d = _distance(point, self._plane)
            reflected = tuple(
                point[k] - 2 * d * self._plane.normal[k] for k in range(3)
            )
            reflected = _vector(reflected, "reflected vertex")
            if _distance(reflected, self._plane) > guard:
                raise ValueError("Reflected vertex lies on the wrong numerical side")
            yield reflected

    def to_dict(self) -> dict:
        """Return a versioned JSON recipe, without allocating reflected positions.

        The retained half and logical named sets are serialized, not a disguised
        PolygonMesh. No cached counts/validation flags are trusted on loading.
        """
        return dict(
            kind="waxworks.mirror/1",
            half=_snapshot_dict(self._half),
            plane=self._plane.to_dict(),
            seam=sorted(self._seam),
            vertex_sets={n: list(s.indices) for n, s in self._sets},
        )

    @classmethod
    def from_dict(cls, record: dict, *, budget=None) -> MirroredMesh:
        """Validate/capture a mirror recipe, recomputing seam/logical topology.

        Exact versioned fields are required. Coordinates must lie on the positive
        side of the recorded plane (orientation is canonicalized at creation).
        JSON parsing is the caller's responsibility; bounds/cancellation cover
        geometry/metadata validation. ValueError rejects invalid recipes.
        """
        budget, checkpoint = _work(budget)
        return cls._load(record, budget, checkpoint)

    @classmethod
    def _load(cls, record, budget, checkpoint):
        if (
            type(record) is not dict
            or set(record) != {"kind", "half", "plane", "seam", "vertex_sets"}
            or record["kind"] != "waxworks.mirror/1"
        ):
            raise ValueError("Expected waxworks.mirror/1 recipe")
        plane = MeshPlane(**record["plane"])
        if type(record["vertex_sets"]) is not dict:
            raise ValueError("Expected logical vertex-set mapping")
        half = _capture_polygon(
            _load_polygons(record["half"], budget, checkpoint), checkpoint, budget
        )
        raw_seam = record["seam"]
        if type(raw_seam) not in (list, tuple) or len(raw_seam) > len(half.vertices):
            raise ValueError("Invalid bounded seam IDs")
        seam = VertexIndices(raw_seam).indices
        return _mirror_value(
            half,
            plane,
            record["vertex_sets"],
            budget,
            checkpoint,
            normalize=True,
            seam=seam,
        )


@dataclass(frozen=True, init=False)
class AffineMesh(_ModifierValue):
    """Full-mesh affine recipe retaining captured coordinates and logical IDs.

    Create through PolygonMesh.transform_modifier() or another modifier's method.
    Up to64 adjacent TRS/pivot steps compose one finite affine matrix without
    evaluating coordinates. After a mirror, transformation remains outside that
    mirror's original frame; nonuniform scale does not redefine its plane.
    Reflection parity controls winding at materialization. Overflow/collapse of
    actual coordinates is checked there, not promised absent at construction.
    Validation qualifies the resulting surface, not full matrix rank/conditioning;
    underflow of an unused axis on a planar source need not collapse its faces.
    No vertices property, implicit editing/materialization or mutable cache.
    """

    _source: object
    _steps: tuple
    _matrix: tuple
    _reverse: bool
    _sets: tuple
    _count: int
    _face_count: int
    _triangle_count: int
    _name: str
    _role: str

    def __init__(self):
        raise TypeError("Use transform_modifier() or AffineMesh.from_dict()")

    def _faces(self):
        faces = (
            self._source._faces()
            if isinstance(self._source, _ModifierValue)
            else self._source.faces
        )
        for face in faces:
            yield (face[0], *reversed(face[1:])) if self._reverse else face

    def _points(self, checkpoint):
        points = (
            self._source._points(checkpoint)
            if isinstance(self._source, _ModifierValue)
            else iter(self._source.vertices)
        )
        for i, point in enumerate(points):
            if i % 512 == 0:
                checkpoint()
            yield _vector(
                tuple(
                    sum(row[k] * point[k] for k in range(3)) + row[3]
                    for row in self._matrix
                ),
                "transformed vertex",
            )

    def to_dict(self) -> dict:
        """Return a versioned recipe with ordered TRS/pivot steps, no evaluated XYZ."""
        source = (
            self._source.to_dict()
            if isinstance(self._source, _ModifierValue)
            else dict(kind="waxworks.polygons/1", mesh=_snapshot_dict(self._source))
        )
        return dict(
            kind="waxworks.affine/1",
            source=source,
            steps=[
                dict(
                    transform=dict(
                        translation_m=list(t.translation_m),
                        rotation_degrees=list(t.rotation_degrees),
                        scale=list(t.scale),
                    ),
                    pivot_m=list(p),
                )
                for t, p in self._steps
            ],
        )

    @classmethod
    def from_dict(cls, record: dict, *, budget=None) -> AffineMesh:
        """Load bounded ordered steps, recomputing matrix and reflection parity.

        Source is one captured polygon, mirror or quad-sphere recipe, never a recursively
        nested arbitrary graph. Counts/coordinates are validated; JSON parsing is
        outside the budget. ValueError rejects unknown fields/versions/steps.
        """
        budget, checkpoint = _work(budget)
        return cls._load(record, budget, checkpoint)

    @classmethod
    def _load(cls, record, budget, checkpoint):
        if (
            type(record) is not dict
            or set(record) != {"kind", "source", "steps"}
            or record["kind"] != "waxworks.affine/1"
        ):
            raise ValueError("Expected waxworks.affine/1 recipe")
        steps = record["steps"]
        if type(steps) not in (list, tuple) or not 1 <= len(steps) <= 64:
            raise ValueError("Expected1..64 affine steps")
        source = record["source"]
        if type(source) is not dict:
            raise ValueError("Expected a source recipe")
        if source.get("kind") == "waxworks.mirror/1":
            source = MirroredMesh._load(source, budget, checkpoint)
        elif source.get("kind") in ("waxworks.quad-sphere/1", "waxworks.quad-sphere/2"):
            from waxworks.models.quad_sphere import QuadSphereMesh

            source = QuadSphereMesh._load(source, budget, checkpoint)
        elif (
            set(source) == {"kind", "mesh"} and source["kind"] == "waxworks.polygons/1"
        ):
            source = _load_polygons(source["mesh"], budget, checkpoint)
        else:
            raise ValueError("Unsupported affine source recipe")
        for step in steps:
            checkpoint()
            if type(step) is not dict or set(step) != {"transform", "pivot_m"}:
                raise ValueError("Unknown affine step fields")
            source = _affine(
                source,
                MeshTransform(**step["transform"]),
                step["pivot_m"],
                budget,
                checkpoint=checkpoint,
            )
        checkpoint()
        return source


def _snapshot_dict(snapshot):
    return dict(
        name=snapshot.name,
        role=snapshot.role,
        vertices=[list(p) for p in snapshot.vertices],
        faces=[list(f) for f in snapshot.faces],
        vertex_sets={n: list(s.indices) for n, s in snapshot.vertex_sets},
    )


def _load_polygons(record, budget, checkpoint):
    if type(record) is not dict or set(record) - {
        "name",
        "role",
        "vertices",
        "faces",
        "vertex_sets",
    }:
        raise ValueError("Expected polygon data")
    vertices = record["vertices"]
    if type(vertices) not in (list, tuple) or len(vertices) > budget.max_vertices:
        raise ValueError("Polygon input vertex budget exceeded")
    sets = _capture_sets(
        record.get("vertex_sets", {}),
        len(vertices),
        budget.max_vertex_set_memberships,
        checkpoint,
        normalize=True,
    )
    return PolygonMesh(**(record | {"vertex_sets": dict(sets)}))


def _value(cls, **fields):
    value = object.__new__(cls)
    for key, field in fields.items():
        object.__setattr__(value, key, field)
    return value


def _check_counts(value, budget):
    from waxworks.models.mesh_bisect import _limits

    _limits(value._count, value._face_count, value._triangle_count, budget)
    if (
        sum(len(ids.indices) for _, ids in value._sets)
        > budget.max_vertex_set_memberships
    ):
        raise ValueError("Modifier named-set membership budget exceeded")


def _mirror_value(half, plane, sets, budget, checkpoint, *, normalize=False, seam):
    from waxworks.models.polygon_mesh import _reject_ngons

    _reject_ngons(half, "Symmetry")
    from waxworks.models.mesh_bisect import _closed, _distance, _unique_seam

    # The canonical plane points toward the retained half. Exact seam membership
    # follows the already projected coordinates, allowing only rounding residual.
    scale = max(abs(x) for p in half.vertices for x in p)
    tolerance = 64 * math.ulp(scale)
    if type(seam) not in (list, tuple, set, frozenset) or len(seam) > len(
        half.vertices
    ):
        raise ValueError("Invalid mirror seam IDs")
    if any(type(i) is not int or not 0 <= i < len(half.vertices) for i in seam):
        raise ValueError("Invalid mirror seam IDs")
    seam = set(seam)
    for i, p in enumerate(half.vertices):
        if i % 512 == 0:
            checkpoint()
        distance = _distance(p, plane)
        if (i in seam and abs(distance) > tolerance) or (
            i not in seam and distance <= 0
        ):
            raise ValueError("Mirror half lies on the discarded side")
    if any(all(v in seam for v in f) for f in half.faces):
        raise ValueError("Mirror half contains plane-only faces")
    _unique_seam(half.vertices, seam, plane, tolerance, checkpoint)
    offplane = tuple(i for i in range(len(half.vertices)) if i not in seam)
    if not offplane:
        raise ValueError("Symmetry requires off-plane geometry")
    count = len(half.vertices) + len(offplane)
    from waxworks.models.mesh_bisect import _limits

    face_count, triangle_count = (
        len(half.faces) * 2,
        sum(len(f) - 2 for f in half.faces) * 2,
    )
    _limits(count, face_count, triangle_count, budget)
    mirror_ids = list(range(len(half.vertices)))
    for n, i in enumerate(offplane):
        mirror_ids[i] = len(half.vertices) + n
    sets = _capture_sets(
        sets if type(sets) is dict else dict(sets),
        count,
        budget.max_vertex_set_memberships,
        checkpoint,
        normalize=normalize,
    )
    value = _value(
        MirroredMesh,
        _half=half,
        _plane=plane,
        _seam=frozenset(seam),
        _offplane=offplane,
        _mirror_ids=tuple(mirror_ids),
        _sets=sets,
        _count=count,
        _face_count=face_count,
        _triangle_count=triangle_count,
        _name=half.name,
        _role=half.role,
    )

    # Only temporary logical connectivity expands here, never mirror XYZ arrays.
    logical_faces = []
    for i, face in enumerate(value._faces()):
        if i % 512 == 0:
            checkpoint()
        logical_faces.append(face)

    class LogicalSurface:
        vertices = range(count)
        faces = logical_faces

    _closed(LogicalSurface, checkpoint)
    checkpoint()
    return value


def _affine(source, transform, pivot, budget, *, checkpoint=None):
    if checkpoint is None:
        budget, checkpoint = _work(budget)
    checkpoint()
    if type(transform) is not MeshTransform:
        raise ValueError("Expected MeshTransform")
    pivot = _vector(pivot, "pivot_m")
    matrix = transform._matrix(pivot)
    reverse = sum(s < 0 for s in transform.scale) % 2 == 1
    if type(source) is AffineMesh:
        if len(source._steps) >= 64:
            raise ValueError("At most64 adjacent affine modifier steps")
        prior = source._matrix
        matrix = tuple(
            tuple(
                sum(row[k] * prior[k][j] for k in range(3)) + (row[3] if j == 3 else 0)
                for j in range(4)
            )
            for row in matrix
        )
        steps = source._steps + ((transform, pivot),)
        reverse ^= source._reverse
        sets, count, nf, nt, name, role = (
            source._sets,
            source._count,
            source._face_count,
            source._triangle_count,
            source._name,
            source._role,
        )
        source = source._source
    elif type(source) in _procedural_types():
        steps = ((transform, pivot),)
        sets, count, nf, nt, name, role = (
            source._sets,
            source._count,
            source._face_count,
            source._triangle_count,
            source._name,
            source._role,
        )
    elif type(source) is PolygonMesh:
        source = _capture_polygon(source, checkpoint, budget)
        steps = ((transform, pivot),)
        sets, count, nf, nt, name, role = (
            source.vertex_sets,
            len(source.vertices),
            len(source.faces),
            sum(len(f) - 2 for f in source.faces),
            source.name,
            source.role,
        )
    else:
        raise ValueError("Expected PolygonMesh or immutable mesh modifier")
    if not all(math.isfinite(x) for row in matrix for x in row):
        raise ValueError("Composed modifier matrix overflow")
    value = _value(
        AffineMesh,
        _source=source,
        _steps=steps,
        _matrix=matrix,
        _reverse=reverse,
        _sets=sets,
        _count=count,
        _face_count=nf,
        _triangle_count=nt,
        _name=name,
        _role=role,
    )
    _check_counts(value, budget)
    checkpoint()
    return value


def _procedural_types():
    from waxworks.models.quad_sphere import QuadSphereMesh

    return MirroredMesh, QuadSphereMesh
