"""Bounded explicit projected edge flips with honest multi-parent face lineage."""

import hashlib
import inspect
import json
import math
from dataclasses import dataclass, replace
from fractions import Fraction
from time import perf_counter

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_surface import _capture, _requested_edges, _work
from waxworks.models.mesh_transform import MeshSnapshot
from waxworks.models.polygon_mesh import PolygonMesh

_MAX_ANCESTOR_MEMBERSHIPS = 1_000_000


@dataclass(frozen=True, init=False)
class EdgeFlipResult:
    """Captured rewritten triangles and composed source-face ancestor sets.

    Metres/Z-up; canonical vertex coordinates/IDs/sets remain exact. Face slots
    remain indexed but their geometric surfaces change. face_ancestors contains
    operation ancestors, not material interpolation weights or a normal mapping.
    Created by a qualified kernel; no files, normals, caches or GPU allocations.
    """

    _snapshot: MeshSnapshot
    face_ancestors: tuple
    source_sha256: str
    _diagnostics_json: str

    def materialize(self):
        """Return fresh PolygonMesh triangles with exact source vertices and sets."""
        return PolygonMesh.from_mesh(
            self._snapshot._materialize(self._snapshot.vertices, False)
        )

    def to_dict(self):
        """Return independent geometry, operation lineage, source hash and diagnostics."""
        return dict(
            schema="waxworks.edge-flip-result/1",
            mesh=self.materialize().to_dict(),
            face_ancestors=[list(q) for q in self.face_ancestors],
            source_sha256=self.source_sha256,
            diagnostics=json.loads(self._diagnostics_json),
        )


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _project(snapshot, plane, checkpoint):
    n = plane.normal
    axis = min(range(3), key=lambda k: abs(n[k]))
    u = tuple((1.0 if k == axis else 0.0) - n[axis] * n[k] for k in range(3))
    length = math.hypot(*u)
    u = tuple(x / length for x in u)
    v = (
        n[1] * u[2] - n[2] * u[1],
        n[2] * u[0] - n[0] * u[2],
        n[0] * u[1] - n[1] * u[0],
    )
    uv = []
    for i, p in enumerate(snapshot.vertices):
        if i % 512 == 0:
            checkpoint()
        q = tuple(p[k] - plane.point_m[k] for k in range(3))
        point = (sum(q[k] * u[k] for k in range(3)), sum(q[k] * v[k] for k in range(3)))
        if not all(math.isfinite(x) for x in point):
            raise ValueError("Edge flip projection overflow")
        uv.append(tuple(Fraction(x) for x in point))
    return uv


def _capture_requests(
    snapshot, existing, edges, plane, protected_edges, fixed_faces, budget, checkpoint
):
    if type(plane) is not MeshPlane:
        raise ValueError("Expected MeshPlane for projected flips")
    if type(edges) not in (list, tuple) or len(edges) > min(
        10000, 3 * budget.max_triangles
    ):
        raise ValueError("Ordered edge-flip request budget/type invalid")
    steps = []
    for i, e in enumerate(edges):
        if i % 256 == 0:
            checkpoint()
        if (
            type(e) not in (list, tuple)
            or len(e) != 2
            or any(type(x) is not int or not 0 <= x < len(snapshot.vertices) for x in e)
            or e[0] == e[1]
        ):
            raise ValueError("Expected distinct builtin vertex ID pairs")
        steps.append(tuple(sorted(e)))
    protected = tuple(
        _requested_edges(
            protected_edges, existing, len(snapshot.vertices), budget, checkpoint
        )
    )
    if type(fixed_faces) not in (list, tuple) or len(fixed_faces) > budget.max_faces:
        raise ValueError("Fixed face request budget/type invalid")
    if any(type(i) is not int or not 0 <= i < len(snapshot.faces) for i in fixed_faces):
        raise ValueError("Invalid fixed face slot")
    return tuple(steps), protected, tuple(sorted(set(fixed_faces)))


def _execute(snapshot, requests, plane, protected, fixed, checkpoint):
    uv = _project(snapshot, plane, checkpoint)
    faces = list(snapshot.faces)
    ancestors = [{i} for i in range(len(faces))]
    total = len(faces)
    if total > _MAX_ANCESTOR_MEMBERSHIPS:
        raise ValueError("Initial face-ancestry budget exceeded")
    history_total = 0
    owners = {}
    history = []
    fixed = set(fixed)
    protected = set(protected)

    def attach(i, f):
        for j in range(3):
            owners.setdefault(tuple(sorted((f[j], f[(j + 1) % 3]))), set()).add(i)

    def detach(i, f):
        for j in range(3):
            e = tuple(sorted((f[j], f[(j + 1) % 3])))
            owners[e].remove(i)
            if not owners[e]:
                del owners[e]

    for i, f in enumerate(faces):
        if i % 512 == 0:
            checkpoint()
        attach(i, f)
    for edge in requests:
        checkpoint()
        slots = sorted(owners.get(edge, ()))
        if len(slots) != 2:
            raise ValueError("Requested current edge has no two-face neighborhood")
        if edge in protected or fixed.intersection(slots):
            raise ValueError("Requested flip touches protected edge or fixed face")
        i, j = slots
        u, v = edge
        c = next(k for k in faces[i] if k not in edge)
        d = next(k for k in faces[j] if k not in edge)
        diagonal = tuple(sorted((c, d)))
        if len({u, v, c, d}) != 4 or diagonal in owners:
            raise ValueError("Replacement diagonal already exists or quad is invalid")
        oi = _orient(*(uv[k] for k in faces[i]))
        oj = _orient(*(uv[k] for k in faces[j]))
        sign = 1 if oi > 0 else -1
        if (
            oi * oj <= 0
            or _orient(uv[u], uv[v], uv[c]) * _orient(uv[u], uv[v], uv[d]) >= 0
            or _orient(uv[c], uv[d], uv[u]) * _orient(uv[c], uv[d], uv[v]) >= 0
        ):
            raise ValueError(
                "Flip requires strictly convex consistently projected quad"
            )
        new = [(c, d, u), (d, c, v)]
        new = [
            f if _orient(*(uv[k] for k in f)) * sign > 0 else tuple(reversed(f))
            for f in new
        ]
        old = [faces[i], faces[j]]
        parents = ancestors[i] | ancestors[j]
        total += 2 * len(parents) - len(ancestors[i]) - len(ancestors[j])
        history_total += len(parents)
        if total + history_total > _MAX_ANCESTOR_MEMBERSHIPS:
            raise ValueError("Composed face-ancestry budget exceeded")
        detach(i, faces[i])
        detach(j, faces[j])
        faces[i], faces[j] = new
        attach(i, faces[i])
        attach(j, faces[j])
        ancestors[i] = set(parents)
        ancestors[j] = set(parents)
        history.append(
            dict(
                edge=list(edge),
                replacement=list(diagonal),
                slots=slots,
                before=[list(f) for f in old],
                after=[list(f) for f in new],
                source_parent_faces=sorted(parents),
            )
        )
    checkpoint()
    return tuple(faces), tuple(tuple(sorted(a)) for a in ancestors), history


def _source_hash(snapshot):
    record = dict(
        name=snapshot.name,
        role=snapshot.role,
        vertices=[list(p) for p in snapshot.vertices],
        faces=[list(f) for f in snapshot.faces],
        vertex_sets={k: list(v.indices) for k, v in snapshot.vertex_sets},
    )
    return hashlib.sha256(
        json.dumps(
            record, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def _python_flip_edges(
    source, edges, *, plane, protected_edges=(), fixed_faces=(), budget=None
):
    """Internal CPU executor; qualified closed input/output and atomic sequence."""
    from waxworks.models.mesh_union_validation import validate_solid

    budget, checkpoint = _work(budget)
    s, existing, _ = _capture(source, budget, checkpoint)
    requests, protected, fixed = _capture_requests(
        s, existing, edges, plane, protected_edges, fixed_faces, budget, checkpoint
    )
    source_stats = {}
    output_stats = {}
    initial = PolygonMesh(
        s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
    )
    before, _, _ = validate_solid(
        initial, checkpoint=checkpoint, budget=budget, predicate_statistics=source_stats
    )
    faces, ancestry, history = _execute(
        s, requests, plane, protected, fixed, checkpoint
    )
    mesh = PolygonMesh(
        s.name, s.role, list(s.vertices), list(faces), dict(s.vertex_sets)
    )
    after, _, _ = validate_solid(
        mesh, checkpoint=checkpoint, budget=budget, predicate_statistics=output_stats
    )
    snapshot = MeshSnapshot._capture(
        Mesh(mesh.name, mesh.role, mesh.vertices, mesh.faces, dict(mesh.vertex_sets)),
        checkpoint,
        vertex_limit=budget.max_vertices,
        triangle_limit=budget.max_triangles,
        membership_limit=budget.max_vertex_set_memberships,
    )
    r = object.__new__(EdgeFlipResult)
    object.__setattr__(r, "_snapshot", snapshot)
    object.__setattr__(r, "face_ancestors", ancestry)
    object.__setattr__(r, "source_sha256", _source_hash(s))
    object.__setattr__(
        r,
        "_diagnostics_json",
        json.dumps(
            dict(
                operation="ordered-projected-edge-flips",
                backend="python-cpu",
                requested_edges=[list(e) for e in requests],
                steps=history,
                plane=plane.to_dict(),
                protected_edges=[list(e) for e in protected],
                fixed_faces=list(fixed),
                source_solid=before,
                output_solid=after,
                source_predicate_statistics=source_stats,
                output_predicate_statistics=output_stats,
                ancestor_memberships=sum(map(len, ancestry)),
                history_ancestor_memberships=sum(
                    len(s["source_parent_faces"]) for s in history
                ),
                normals="Invalidated; recompute for rewritten face cycles",
                surface_preserved=False,
            ),
            allow_nan=False,
        ),
    )
    checkpoint()
    return r


def _checked_flip_edges(
    kernel, source, edges, *, plane, protected_edges=(), fixed_faces=(), budget=None
):
    """Capture/replay the exact requested operation; kernel owns global checks."""
    start = perf_counter()
    budget, checkpoint = _work(budget)
    s, existing, _ = _capture(source, budget, checkpoint)
    requests, protected, fixed = _capture_requests(
        s, existing, edges, plane, protected_edges, fixed_faces, budget, checkpoint
    )
    captured = PolygonMesh(
        s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
    )
    kwargs = dict(
        plane=plane,
        protected_edges=protected,
        fixed_faces=fixed,
        budget=replace(
            budget, max_seconds=max(1e-9, budget.max_seconds - (perf_counter() - start))
        ),
    )
    checkpoint()
    try:
        inspect.signature(kernel.flip_edges).bind(captured, requests, **kwargs)
    except (AttributeError, TypeError, ValueError) as ex:
        raise ValueError("Injected kernel does not support explicit edge flips") from ex
    result = kernel.flip_edges(captured, requests, **kwargs)
    checkpoint()
    if type(result) is not EdgeFlipResult:
        raise ValueError("Unsupported edge-flip result")
    output, _, _ = _capture(result.materialize(), budget, checkpoint)
    faces, ancestry, history = _execute(
        s, requests, plane, protected, fixed, checkpoint
    )
    d = json.loads(result._diagnostics_json)
    if (
        output.vertices != s.vertices
        or output.vertex_sets != s.vertex_sets
        or output.name != s.name
        or output.role != s.role
        or output.faces != faces
        or result.face_ancestors != ancestry
        or d.get("steps") != history
        or d.get("requested_edges") != [list(e) for e in requests]
        or result.source_sha256 != _source_hash(s)
    ):
        raise ValueError(
            "Injected edge flip violated requested geometry, lineage or named sets"
        )
    checkpoint()
    return result
