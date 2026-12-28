"""Captured boundary-only polygon tessellation with explicit allocation and lineage."""

import json
from dataclasses import dataclass
from hashlib import sha256

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_transform import MeshSnapshot
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon, _triangles


def _work(budget):
    from waxworks.models.mesh_modifiers import _work as work

    return work(budget)


def _source_record(snapshot):
    return dict(
        name=snapshot.name,
        role=snapshot.role,
        vertices=[list(p) for p in snapshot.vertices],
        faces=[list(f) for f in snapshot.faces],
        vertex_sets={name: list(ids.indices) for name, ids in snapshot.vertex_sets},
    )


@dataclass(frozen=True, init=False)
class TessellationResult:
    """Captured triangle delivery plus one authored polygon ID per triangle.

    Created by BoundaryOnlyTessellation.evaluate. materialize() returns an
    independent plain Mesh; face_sources are immutable source-polygon indices.
    source_sha256 identifies the captured canonical polygon JSON. No generated
    vertices, attribute interpolation, persistent cache, files or GPU work.
    """

    _snapshot: MeshSnapshot
    face_sources: tuple
    source_sha256: str

    def materialize(self):
        """Allocate independent metric triangle geometry with unchanged IDs/sets."""
        return self._snapshot._materialize(self._snapshot.vertices, False)

    def to_dict(self):
        """Return independent geometry, source-face lineage and source identity."""
        return dict(
            schema="waxworks.tessellation-result/1",
            mesh=self.materialize().to_dict(),
            face_sources=list(self.face_sources),
            source_sha256=self.source_sha256,
        )


@dataclass(frozen=True, init=False)
class BoundaryOnlyTessellation:
    """Deferred deterministic v0 fan over captured qualified polygon boundaries.

    Args:
        source: Plain PolygonMesh in metres/Z-up. Triangles/quads preserve legacy
            diagonals;5..256corner faces must be simple strictly convex and planar.
        budget: Optional MeshTopologyBudget for capture and complete output counts.

    Capture independently of later source mutation. Store polygon cycles and
    authored XYZ, not delivered triangles or new positions. evaluate explicitly
    allocates bounded TessellationResult with n-2triangles per face, source-face
    correspondence and unchanged IDs/groups. Invalid input raises ValueError;
    MeshTopologyStopped reports cancellation/deadline with no partial result.
    No files, renderer, cache, GPU or normal/UV/paint interpolation is supplied.

    >>> from waxworks.models import Cylinder
    >>> from waxworks.models.cylinder_caps import PolygonCaps
    >>> recipe = Cylinder(1, 2).control_mesh(32, cap_layout=PolygonCaps()).tessellation_modifier()
    >>> recipe.logical_vertex_count, recipe.logical_triangle_count
    (64, 124)
    >>> len(recipe.evaluate().materialize().vertices)
    64
    """

    _source: object
    _triangles: int

    def __init__(self, source, *, budget=None):
        budget, checkpoint = _work(budget)
        snapshot = _capture_polygon(source, checkpoint, budget)
        object.__setattr__(self, "_source", snapshot)
        object.__setattr__(self, "_triangles", sum(len(f) - 2 for f in snapshot.faces))
        checkpoint()

    @property
    def stored_vertex_count(self):
        """Authored XYZ records retained, excluding temporary validation data."""
        return len(self._source.vertices)

    @property
    def logical_vertex_count(self):
        """Delivery vertex count, without allocating coordinates; no added points."""
        return len(self._source.vertices)

    @property
    def logical_face_count(self):
        """Authored polygon count; delivery has logical_triangle_count faces."""
        return len(self._source.faces)

    @property
    def logical_triangle_count(self):
        """Planned delivery triangles; this query allocates no triangle list."""
        return self._triangles

    def logical_vertex_set_names(self):
        """Return sorted explicit source names, including empty sets."""
        return tuple(name for name, _ in self._source.vertex_sets)

    def logical_vertex_set(self, name):
        """Return immutable authored IDs for name; unknown names raise ValueError."""
        for key, ids in self._source.vertex_sets:
            if key == name:
                return ids
        raise ValueError(f"Unknown vertex set: {name}")

    def to_dict(self):
        """Serialize the captured polygon source and fixed versioned policy."""
        return dict(
            schema="waxworks.boundary-tessellation/1",
            policy="v0-boundary-fan/1",
            source=_source_record(self._source),
        )

    @classmethod
    def from_dict(cls, record, *, budget=None):
        """Validate exact versioned JSON through normal bounded source capture.

        Invalid/unknown records raise ValueError; resource stops propagate.
        No implicit migration, source lookup, files or evaluation is performed.
        """
        if type(record) is not dict or set(record) != {"schema", "policy", "source"}:
            raise ValueError("Expected boundary tessellation recipe")
        if (
            record["schema"] != "waxworks.boundary-tessellation/1"
            or record["policy"] != "v0-boundary-fan/1"
        ):
            raise ValueError("Unsupported tessellation policy/version")
        data = record["source"]
        if type(data) is not dict or set(data) != {
            "name",
            "role",
            "vertices",
            "faces",
            "vertex_sets",
        }:
            raise ValueError("Expected plain polygon source")
        return cls(PolygonMesh(**data), budget=budget)

    def evaluate(self, *, budget=None):
        """Allocate complete triangle delivery and source-face lineage atomically.

        MeshTopologyBudget bounds captured input/output, memberships and time.
        Every triangle uses original IDs; generated membership is impossible.
        Invalid limits raise ValueError; cancellation/deadline MeshTopologyStopped.
        Repeated outputs have independent geometry and identical correspondence.
        """
        budget, checkpoint = _work(budget)
        s = self._source
        if (
            len(s.vertices) > budget.max_vertices
            or len(s.faces) > budget.max_faces
            or self._triangles > budget.max_triangles
            or sum(len(ids.indices) for _, ids in s.vertex_sets)
            > budget.max_vertex_set_memberships
        ):
            raise ValueError("Tessellation output budget exceeded")
        triangles = []
        owners = []
        for i, face in enumerate(s.faces):
            if i % 128 == 0:
                checkpoint()
            delivered = _triangles(face)
            triangles.extend(delivered)
            owners.extend([i] * len(delivered))
        mesh = Mesh(s.name, s.role, list(s.vertices), triangles, dict(s.vertex_sets))
        snapshot = MeshSnapshot._capture(
            mesh,
            checkpoint,
            vertex_limit=budget.max_vertices,
            triangle_limit=budget.max_triangles,
            membership_limit=budget.max_vertex_set_memberships,
        )
        # JSON records retain authored topology; geometry identity is deterministic.
        raw = json.dumps(
            _source_record(s), sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
        result = object.__new__(TessellationResult)
        object.__setattr__(result, "_snapshot", snapshot)
        object.__setattr__(result, "face_sources", tuple(owners))
        object.__setattr__(result, "source_sha256", sha256(raw).hexdigest())
        checkpoint()
        return result

    def triangulated(self, *, budget=None):
        """Explicit fresh triangle Mesh convenience; evaluate retains provenance."""
        return self.evaluate(budget=budget).materialize()
