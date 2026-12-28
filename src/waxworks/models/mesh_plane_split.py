"""Conforming plane insertion on captured closed explicit surfaces; no capping."""

from waxworks.models.mesh_bisect import (
    _closed,
    _context,
    _distance,
    _finish,
    _limits,
    _Plan,
    _project,
)
from waxworks.models.mesh_loop_cut import _edge, _eligible_quad
from waxworks.models.polygon_mesh import _capture_polygon


def _split(source, plane, tolerance, name, membership, budget, quad_mode):
    budget, checkpoint = _context(
        plane, "positive", tolerance, name, membership, budget
    )
    if type(quad_mode) is not str or quad_mode not in ("planar", "piecewise"):
        raise ValueError("quad_mode must be planar or piecewise")
    snapshot = _capture_polygon(source, checkpoint, budget)
    from waxworks.models.polygon_mesh import _reject_ngons
    _reject_ngons(snapshot, "Surface split")
    _closed(snapshot, checkpoint)
    distances, states, points, affected = [], [], [], set()
    for i, point in enumerate(snapshot.vertices):
        if i % 512 == 0:
            checkpoint()
        distance = _distance(point, plane)
        state = 0 if abs(distance) <= tolerance else (1 if distance > 0 else -1)
        projected = _project(point, plane) if state == 0 else point
        distances.append(distance)
        states.append(state)
        points.append(projected)
        if projected != point:
            affected.add(i)

    jobs, keys, participation = [], set(), {}
    for i, face in enumerate(snapshot.faces):
        if i % 512 == 0:
            checkpoint()
        sides = {states[v] for v in face} - {0}
        for vertex in face:
            if states[vertex] == 0:
                participation.setdefault(vertex, set()).update(sides)
        crossed = sides == {-1, 1}
        if crossed and len(face) == 4 and quad_mode == "piecewise":
            diagonal = _edge(face[0], face[2])
            pieces = (face[:3], (face[0], face[2], face[3]))
        else:
            if crossed and len(face) == 4:
                _eligible_quad(face, snapshot.vertices)
            diagonal, pieces = None, (face,)
        for piece in pieces:
            # Internal fan diagonals have face-local identities, never actual
            # edge identities even when their endpoint IDs happen to match.
            edges = []
            for a, b in zip(piece, piece[1:] + piece[:1], strict=True):
                pair = _edge(a, b)
                key = (1, i, *pair) if pair == diagonal else (0, *pair)
                edges.append(key)
                if states[a] * states[b] < 0:
                    keys.add(key)
            jobs.append((piece, edges))
    affected.update(v for v, sides in participation.items() if sides == {-1, 1})
    _limits(len(points) + len(keys), 0, 0, budget)
    split_ids = {key: len(points) + i for i, key in enumerate(sorted(keys))}
    affected.update(split_ids.values())

    faces, triangles = [], 0
    for i, (face, edges) in enumerate(jobs):
        if i % 512 == 0:
            checkpoint()
        crossed = any(states[v] > 0 for v in face) and any(states[v] < 0 for v in face)
        cycles = []
        if not crossed:
            cycles.append(face)
        else:
            for sign in (1, -1):
                cycle = []
                for (a, b), key in zip(
                    zip(face, face[1:] + face[:1], strict=True), edges, strict=True
                ):
                    if sign * states[a] >= 0:
                        cycle.append(a)
                    if states[a] * states[b] < 0:
                        cycle.append(split_ids[key])
                cycles.append(tuple(cycle))
        for cycle in cycles:
            if len(cycle) < 3:
                raise ValueError("Plane split produced a degenerate face")
            additions = (
                [cycle]
                if len(cycle) <= 4
                else [
                    (cycle[0], cycle[j], cycle[j + 1]) for j in range(1, len(cycle) - 1)
                ]
            )
            triangles += sum(len(f) - 2 for f in additions)
            _limits(
                len(points) + len(keys), len(faces) + len(additions), triangles, budget
            )
            faces.extend(additions)

    # Preflight all output metadata before constructing intersection coordinates.
    from waxworks.models.mesh_selection import _updated_sets

    _updated_sets(
        snapshot.vertex_sets,
        tuple(sorted(affected)),
        len(points) + len(keys),
        name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    for i, key in enumerate(sorted(keys)):
        if i % 512 == 0:
            checkpoint()
        a, b = key[-2:]
        da, db = abs(distances[a]), abs(distances[b])
        scale = max(da, db)
        t = (da / scale) / (da / scale + db / scale)
        p = tuple(
            (1 - t) * x + t * y
            for x, y in zip(snapshot.vertices[a], snapshot.vertices[b], strict=True)
        )
        points.append(_project(p, plane))
    plan = _Plan(points, faces, snapshot.vertex_sets, set(split_ids.values()), affected)
    return _finish(snapshot, plan, name, membership, budget, checkpoint, True)
