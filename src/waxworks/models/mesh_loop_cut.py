"""Closed planar quad-strip insertion; explicit edge correspondence, CPU only."""

import math
from time import perf_counter

from waxworks.models.mesh_selection import _destination, _updated_sets
from waxworks.models.mesh_transform import _finite_number
from waxworks.models.polygon_mesh import (
    LoopCutBudget,
    LoopCutStopped,
    PolygonMesh,
    _capture_polygon,
)


def _edge(a, b):
    return (a, b) if a < b else (b, a)


def _incidence(snapshot, checkpoint):
    edges = {}
    corners = 0
    for i, face in enumerate(snapshot.faces):
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            if corners % 512 == 0:
                checkpoint()
            corners += 1
            entries = edges.setdefault(_edge(a, b), [])
            entries.append((i, a, b))
            if len(entries) > 2:
                raise ValueError("Nonmanifold polygon edge")
            if len(entries) == 2 and entries[0][1:] != (b, a):
                raise ValueError("Inconsistently wound polygon edge")
    return edges


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _eligible_quad(face, vertices):
    if len(face) != 4:
        raise ValueError(
            "Loop cut requires a closed quad strip; triangle termination unsupported"
        )
    points = [vertices[i] for i in face]
    raw = [tuple(p[k] - points[0][k] for k in range(3)) for p in points]
    span = max(abs(v) for p in raw for v in p)
    if not math.isfinite(span) or span == 0:
        raise ValueError("Collapsed or overflowing quad")
    points = [tuple(v / span for v in p) for p in raw]
    normal = _cross(points[1], points[2])
    length = math.hypot(*normal)
    if length == 0 or not math.isfinite(length):
        raise ValueError("Collapsed quad")
    normal = tuple(v / length for v in normal)
    distance = abs(sum(a * b for a, b in zip(points[3], normal, strict=True)))
    if distance > max(1e-9, 1e-12 / span):
        raise ValueError("Loop cut requires planar traversed quads")
    for i in range(4):
        a, b, c = points[i], points[(i + 1) % 4], points[(i + 2) % 4]
        u = tuple(b[k] - a[k] for k in range(3))
        v = tuple(c[k] - b[k] for k in range(3))
        turn = sum(x * y for x, y in zip(_cross(u, v), normal, strict=True))
        if turn <= 0:
            raise ValueError("Loop cut requires simple strictly convex quads")


def _strip(snapshot, seed, edges, checkpoint):
    incident = edges.get(_edge(*seed))
    if incident is None:
        raise ValueError("Seed is not a polygon edge")
    if len(incident) != 2:
        raise ValueError("Open/boundary loop-cut strips are unsupported")
    current = min(i for i, _, _ in incident)
    entered = seed
    visited = {}
    split_edges = {}
    while True:
        checkpoint()
        if current in visited:
            raise ValueError("Repeated face in loop-cut strip")
        face = snapshot.faces[current]
        _eligible_quad(face, snapshot.vertices)
        a, b = entered
        ia, ib = face.index(a), face.index(b)
        if (ia - ib) % 4 not in (1, 3):
            raise ValueError("Invalid quad endpoint correspondence")
        other_a = face[(ia + 1) % 4] if face[(ia - 1) % 4] == b else face[(ia - 1) % 4]
        other_b = face[(ib + 1) % 4] if face[(ib - 1) % 4] == a else face[(ib - 1) % 4]
        exited = (other_a, other_b)
        key = _edge(*entered)
        if key in split_edges:
            raise ValueError("Premature repeated loop edge")
        split_edges[key] = entered
        visited[current] = (entered, exited)
        if _edge(*exited) == _edge(*seed):
            if exited != seed:
                raise ValueError("Twisted loop-cut endpoint closure")
            break
        next_incident = edges.get(_edge(*exited), ())
        if len(next_incident) != 2:
            raise ValueError("Open/boundary loop-cut strips are unsupported")
        neighbors = [i for i, _, _ in next_incident if i != current]
        if len(neighbors) != 1:
            raise ValueError("Ambiguous loop-cut strip")
        current = neighbors[0]
        entered = exited
    # No split edge may border an uncut face: this prevents closure T-junctions.
    for key in split_edges:
        checkpoint()
        if len(edges[key]) != 2 or any(i not in visited for i, _, _ in edges[key]):
            raise ValueError("Nonconforming loop-cut strip")
    return visited, split_edges


def _split_face(face, entered, exited, new_ids):
    a, b = entered
    d, c = exited
    # Orient the local cycle to match the original authoritative polygon winding.
    ia = face.index(a)
    forward = face[(ia + 1) % 4] == b
    m, n = new_ids[_edge(a, b)], new_ids[_edge(d, c)]
    children = [(a, m, n, d), (m, b, c, n)]
    if not forward:
        children = [(f[0], *reversed(f[1:])) for f in children]
    return children


def _loop_cut(source, seed_edge, fraction, name, membership, budget):
    budget = LoopCutBudget() if budget is None else budget
    if not isinstance(budget, LoopCutBudget):
        raise ValueError("Expected LoopCutBudget")
    deadline = perf_counter() + budget.max_seconds

    def checkpoint():
        if budget.cancellation.is_set() or perf_counter() > deadline:
            raise LoopCutStopped("Loop cut stopped")

    checkpoint()
    _destination(name, membership)
    if type(seed_edge) not in (tuple, list) or len(seed_edge) != 2:
        raise ValueError("Seed edge needs two vertex IDs")
    seed = tuple(seed_edge)
    if any(type(i) is not int or i < 0 for i in seed) or seed[0] == seed[1]:
        raise ValueError("Seed edge needs distinct nonnegative integer IDs")
    if not _finite_number(fraction) or not 0 < fraction < 1:
        raise ValueError("Loop fraction must be finite and strictly between 0 and 1")
    snapshot = _capture_polygon(source, checkpoint, budget)
    from waxworks.models.polygon_mesh import _reject_ngons
    _reject_ngons(snapshot, "Loop cut")
    if max(seed) >= len(snapshot.vertices):
        raise ValueError("Seed edge index out of range")
    edges = _incidence(snapshot, checkpoint)
    visited, splits = _strip(snapshot, seed, edges, checkpoint)
    nv = len(snapshot.vertices) + len(splits)
    nf = len(snapshot.faces) + len(visited)
    nt = sum(len(f) - 2 for f in snapshot.faces) + 2 * len(visited)
    if nv > budget.max_vertices or nf > budget.max_faces or nt > budget.max_triangles:
        raise ValueError("Loop-cut output geometry budget exceeded")
    ids = tuple(range(len(snapshot.vertices), nv))
    sets = _updated_sets(
        snapshot.vertex_sets,
        ids,
        nv,
        name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    checkpoint()
    points = list(snapshot.vertices)
    new_ids = {}
    for i, key in enumerate(sorted(splits)):
        if i % 512 == 0:
            checkpoint()
        a, b = (snapshot.vertices[j] for j in splits[key])
        point = tuple(
            (1 - fraction) * x + fraction * y for x, y in zip(a, b, strict=True)
        )
        if not all(math.isfinite(v) for v in point):
            raise ValueError("Loop point overflow")
        new_ids[key] = len(points)
        points.append(point)
    faces = []
    for i, face in enumerate(snapshot.faces):
        if i % 512 == 0:
            checkpoint()
        if i in visited:
            entered, exited = visited[i]
            faces.extend(_split_face(face, entered, exited, new_ids))
        else:
            faces.append(face)
    result = PolygonMesh(snapshot.name, snapshot.role, points, faces, dict(sets))
    _capture_polygon(result, checkpoint, budget)
    checkpoint()
    return result
