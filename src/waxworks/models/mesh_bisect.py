"""Bounded explicit-face clipping, convex caps and source-half reflection."""

import itertools
import math
from dataclasses import dataclass
from time import perf_counter

from waxworks.models.mesh_loop_cut import _cross, _edge, _eligible_quad, _incidence
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import _canonical, _destination, _updated_sets
from waxworks.models.mesh_transform import _finite_number
from waxworks.models.polygon_mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    _capture_polygon,
)


@dataclass
class _Plan:
    points: list
    faces: list
    sets: tuple
    seam: set
    affected: set


def _context(plane, side, tolerance, name, membership, budget):
    budget = MeshTopologyBudget() if budget is None else budget
    if not isinstance(budget, MeshTopologyBudget):
        raise ValueError("Expected MeshTopologyBudget")
    deadline = perf_counter() + budget.max_seconds

    def checkpoint():
        if budget.cancellation.is_set() or perf_counter() > deadline:
            raise MeshTopologyStopped("Mesh topology edit stopped")

    checkpoint()
    if type(plane) is not MeshPlane:
        raise ValueError("Expected MeshPlane")
    if type(side) is not str or side not in ("positive", "negative"):
        raise ValueError("Side must be positive or negative")
    if not _finite_number(tolerance) or tolerance < 0:
        raise ValueError("Plane tolerance must be finite nonnegative metres")
    _destination(name, membership)
    return budget, checkpoint


def _distance(point, plane):
    value = sum(plane.normal[i] * (point[i] - plane.point_m[i]) for i in range(3))
    if not math.isfinite(value):
        raise ValueError("Plane distance overflow")
    return value


def _project(point, plane):
    distance = _distance(point, plane)
    result = tuple(point[i] - distance * plane.normal[i] for i in range(3))
    if not all(math.isfinite(v) for v in result):
        raise ValueError("Plane projection overflow")
    # One correction reduces residual; arbitrary oblique planes retain FP error.
    residual = _distance(result, plane)
    result = tuple(result[i] - residual * plane.normal[i] for i in range(3))
    if not all(math.isfinite(v) for v in result):
        raise ValueError("Plane projection overflow")
    return result


def _closed(snapshot, checkpoint):
    edges = _incidence(snapshot, checkpoint)
    if any(len(entries) != 2 for entries in edges.values()):
        raise ValueError("Closed consistently wound manifold input/result required")
    links = {}
    for count, ((a, b), entries) in enumerate(edges.items()):
        if count % 512 == 0:
            checkpoint()
        left, right = entries[0][0], entries[1][0]
        for vertex in (a, b):
            graph = links.setdefault(vertex, {})
            graph.setdefault(left, []).append(right)
            graph.setdefault(right, []).append(left)
    if len(links) != len(snapshot.vertices):
        raise ValueError("Closed surface cannot contain isolated vertices")
    for count, graph in enumerate(links.values()):
        if count % 512 == 0:
            checkpoint()
        if any(len(neighbors) != 2 for neighbors in graph.values()):
            raise ValueError("Nonmanifold vertex link")
        pending = [next(iter(graph))]
        seen = set()
        while pending:
            if len(seen) % 512 == 0:
                checkpoint()
            face = pending.pop()
            if face not in seen:
                seen.add(face)
                pending.extend(n for n in graph[face] if n not in seen)
        if len(seen) != len(graph):
            raise ValueError("Disconnected nonmanifold vertex link")
    return edges


def _limits(points, faces, triangles, budget):
    if (
        points > budget.max_vertices
        or faces > budget.max_faces
        or triangles > budget.max_triangles
    ):
        raise ValueError("Plane edit output geometry budget exceeded")


def _clip(
    snapshot,
    plane,
    side,
    tolerance,
    budget,
    checkpoint,
    remove_plane_faces=False,
    quad_mode="planar",
):
    sign = 1 if side == "positive" else -1
    distances = []
    states = []
    oldmap = {}
    points = []
    seam = set()
    snapped = set()
    for i, point in enumerate(snapshot.vertices):
        if i % 512 == 0:
            checkpoint()
        d = _distance(point, plane)
        state = 0 if abs(d) <= tolerance else (1 if sign * d > 0 else -1)
        distances.append(d)
        states.append(state)
        if state >= 0:
            oldmap[i] = len(points)
            projected = _project(point, plane) if state == 0 else point
            if state == 0:
                seam.add(len(points))
                if projected != point:
                    snapped.add(len(points))
            points.append(projected)
    # A local delivery diagonal is not an actual source edge. Its key includes
    # the source face, preventing accidental welding to unrelated edge IDs.
    jobs = []
    diagonals = {}
    for i, face in enumerate(snapshot.faces):
        if i % 512 == 0:
            checkpoint()
        crossed = any(states[v] > 0 for v in face) and any(states[v] < 0 for v in face)
        if crossed and len(face) == 4 and quad_mode == "piecewise":
            diagonals[i] = _edge(face[0], face[2])
            jobs.extend(((face[:3], i), ((face[0], face[2], face[3]), i)))
        else:
            if crossed and len(face) == 4:
                _eligible_quad(face, snapshot.vertices)
            jobs.append((face, None))

    def edge_key(a, b, tag):
        pair = _edge(a, b)
        return (
            (1, tag, *pair)
            if tag is not None and pair == diagonals[tag]
            else (0, *pair)
        )

    splits = set()
    for i, (face, tag) in enumerate(jobs):
        if i % 512 == 0:
            checkpoint()
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            if states[a] * states[b] < 0:
                splits.add(edge_key(a, b, tag))
                _limits(len(points) + len(splits), 0, 0, budget)
    splitmap = {}
    for i, key in enumerate(sorted(splits)):
        if i % 512 == 0:
            checkpoint()
        a, b = key[-2:]
        da, db = abs(distances[a]), abs(distances[b])
        factor = max(da, db)
        t = (da / factor) / (da / factor + db / factor)
        point = tuple(
            (1 - t) * x + t * y
            for x, y in zip(snapshot.vertices[a], snapshot.vertices[b], strict=True)
        )
        splitmap[key] = len(points)
        seam.add(len(points))
        points.append(_project(point, plane))
    faces = []
    triangles = 0
    for i, (face, tag) in enumerate(jobs):
        if i % 512 == 0:
            checkpoint()
        cycle = []
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            if states[a] >= 0:
                cycle.append(oldmap[a])
            if states[a] * states[b] < 0:
                cycle.append(splitmap[edge_key(a, b, tag)])
        cycle = tuple(v for j, v in enumerate(cycle) if j == 0 or v != cycle[j - 1])
        if len(cycle) > 1 and cycle[0] == cycle[-1]:
            cycle = cycle[:-1]
        if len(cycle) < 3 or (remove_plane_faces and all(v in seam for v in cycle)):
            continue
        additions = (
            [cycle]
            if len(cycle) <= 4
            else [(cycle[0], cycle[j], cycle[j + 1]) for j in range(1, len(cycle) - 1)]
        )
        _limits(
            len(points),
            len(faces) + len(additions),
            triangles + sum(len(f) - 2 for f in additions),
            budget,
        )
        faces.extend(additions)
        triangles += sum(len(f) - 2 for f in additions)
    if not faces:
        raise ValueError("Plane edit leaves no valid faces")
    sets = tuple(
        (name, _canonical(tuple(oldmap[v] for v in ids.indices if v in oldmap)))
        for name, ids in snapshot.vertex_sets
    )
    plan = _Plan(points, faces, sets, seam, set(splitmap.values()) | snapped)
    if remove_plane_faces:
        # Plane-only cap interior vertices disappear with their faces. They are
        # deleted members, not free seam vertices for an implicit global weld.
        used = {v for f in faces for v in f}
        keep = [i for i in range(len(points)) if i not in seam or i in used]
        remap = {old: new for new, old in enumerate(keep)}
        plan = _Plan(
            [points[v] for v in keep],
            [tuple(remap[v] for v in f) for f in faces],
            tuple(
                (name, _canonical(tuple(remap[v] for v in ids.indices if v in remap)))
                for name, ids in sets
            ),
            {remap[v] for v in seam if v in remap},
            {remap[v] for v in plan.affected if v in remap},
        )
    return plan


def _boundary(plan, checkpoint):
    class Surface:
        faces = plan.faces

    edges = _incidence(Surface, checkpoint)
    return [
        (entries[0][1], entries[0][2])
        for entries in edges.values()
        if len(entries) == 1 and all(v in plan.seam for v in entries[0][1:])
    ]


def _unique_seam(points, ids, plane, tolerance, checkpoint):
    if not ids:
        return
    scale = max(abs(v) for i in ids for v in points[i])
    epsilon = max(tolerance, 32 * math.ulp(scale))
    grid = {}
    for count, i in enumerate(sorted(ids)):
        if count % 256 == 0:
            checkpoint()
        point = points[i]
        cell = tuple(math.floor(point[k] / epsilon) for k in range(3))
        for delta in itertools.product((-1, 0, 1), repeat=3):
            for j in grid.get(tuple(cell[k] + delta[k] for k in range(3)), ()):
                if math.dist(point, points[j]) <= epsilon:
                    raise ValueError(
                        "Distinct seam vertices are ambiguous below the numerical/tolerance guard"
                    )
        grid.setdefault(cell, []).append(i)


def _star_cap(projected, checkpoint):
    """Certify a strict one-turn radial fan about the selected local origin."""
    directions = []
    for i, point in enumerate(projected):
        if i % 256 == 0:
            checkpoint()
        length = math.hypot(*point)
        if length == 0 or not math.isfinite(length):
            raise ValueError("Star cap centre/radius is degenerate or nonfinite")
        directions.append(tuple(v / length for v in point))
    angles = []
    orientation = None
    for i, a in enumerate(directions):
        if i % 256 == 0:
            checkpoint()
        b = directions[(i + 1) % len(directions)]
        cross = a[0] * b[1] - a[1] * b[0]
        if abs(cross) <= 1e-12:
            raise ValueError("Star cap has a zero or ambiguous radial wedge")
        if orientation is None:
            orientation = 1 if cross > 0 else -1
        if cross * orientation <= 0:
            raise ValueError("Star cap boundary is not strictly visible from its mean")
        angles.append(math.atan2(cross, a[0] * b[0] + a[1] * b[1]))
    if not math.isclose(abs(math.fsum(angles)), math.tau, rel_tol=0, abs_tol=1e-8):
        raise ValueError("Star cap radial order must make exactly one revolution")


def _cap_loop(boundary, points, plane, tolerance, checkpoint, cap_mode="convex"):
    next_vertex = {}
    incoming = {}
    for a, b in boundary:
        checkpoint()
        if a in next_vertex or b in incoming:
            raise ValueError("Ambiguous cap boundary")
        next_vertex[a] = b
        incoming[b] = a
    if set(next_vertex) != set(incoming):
        raise ValueError("Open cap boundary")
    start = min(next_vertex)
    loop = []
    seen = set()
    current = start
    while current not in seen:
        checkpoint()
        seen.add(current)
        loop.append(current)
        current = next_vertex[current]
    if current != start or len(loop) != len(boundary):
        raise ValueError(
            "Only one connected convex cap is supported; multiple/hole caps reject"
        )
    if len(loop) < 3:
        raise ValueError("Degenerate cap boundary")
    _unique_seam(points, set(loop), plane, tolerance, checkpoint)
    origin = points[loop[0]]
    centre = tuple(
        origin[k] + sum((points[i][k] - origin[k]) / len(loop) for i in loop)
        for k in range(3)
    )
    centre = _project(centre, plane)
    # Projection and a signed full-turn test distinguish convex forward runs
    # from backtracking or star/self-touching boundaries, retaining collinear IDs.
    axis = min(range(3), key=lambda k: abs(plane.normal[k]))
    basis = [0.0, 0.0, 0.0]
    basis[axis] = 1.0
    u = _cross(plane.normal, basis)
    length = math.hypot(*u)
    u = tuple(v / length for v in u)
    v = _cross(plane.normal, u)
    projected = [
        tuple(
            sum((points[i][k] - centre[k]) * direction[k] for k in range(3))
            for direction in (u, v)
        )
        for i in loop
    ]
    if cap_mode == "star":
        _star_cap(projected, checkpoint)
        return loop, centre
    directions = []
    for i, p in enumerate(projected):
        if i % 256 == 0:
            checkpoint()
        q = projected[(i + 1) % len(projected)]
        edge = (q[0] - p[0], q[1] - p[1])
        length = math.hypot(*edge)
        if length == 0 or not math.isfinite(length):
            raise ValueError("Zero-length cap boundary edge")
        directions.append((edge[0] / length, edge[1] / length))
    angles = []
    for i, a in enumerate(directions):
        if i % 256 == 0:
            checkpoint()
        b = directions[(i + 1) % len(directions)]
        cross = a[0] * b[1] - a[1] * b[0]
        dot = a[0] * b[0] + a[1] * b[1]
        if abs(cross) <= 1e-12:
            if dot <= 0:
                raise ValueError("Backtracking cap boundary")
            angles.append(0.0)
        else:
            angles.append(math.atan2(cross, dot))
    total = sum(angles)
    if not math.isclose(abs(total), math.tau, rel_tol=0, abs_tol=1e-8) or any(
        a * total < -1e-12 for a in angles
    ):
        raise ValueError("Only a simple convex cap is supported")
    return loop, centre


def _finish(snapshot, plan, name, membership, budget, checkpoint, closed):
    sets = _updated_sets(
        plan.sets,
        tuple(sorted(plan.affected)),
        len(plan.points),
        name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    result = PolygonMesh(
        snapshot.name, snapshot.role, plan.points, plan.faces, dict(sets)
    )
    checked = _capture_polygon(result, checkpoint, budget)
    if closed:
        _closed(checked, checkpoint)
    else:
        _incidence(checked, checkpoint)
    checkpoint()
    return result


def _bisect(
    source, plane, side, fill, tolerance, name, membership, budget, cap_mode, quad_mode
):
    budget, checkpoint = _context(plane, side, tolerance, name, membership, budget)
    if type(fill) is not bool:
        raise ValueError("fill must be boolean")
    if type(cap_mode) is not str or cap_mode not in ("convex", "star"):
        raise ValueError("cap_mode must be convex or star")
    if type(quad_mode) is not str or quad_mode not in ("planar", "piecewise"):
        raise ValueError("quad_mode must be planar or piecewise")
    snapshot = _capture_polygon(source, checkpoint, budget)
    from waxworks.models.polygon_mesh import _reject_ngons
    _reject_ngons(snapshot, "Bisect/symmetry")
    original_edges = (
        _closed(snapshot, checkpoint) if fill else _incidence(snapshot, checkpoint)
    )
    plan = _clip(
        snapshot, plane, side, tolerance, budget, checkpoint, quad_mode=quad_mode
    )
    if fill and len(plan.seam) == len(plan.points):
        raise ValueError("Filled cut leaves no off-plane surface")
    boundary = _boundary(plan, checkpoint)
    if not fill:
        # A pre-existing open plane edge is not a newly created cut boundary.
        retained = [
            i
            for i, p in enumerate(snapshot.vertices)
            if (1 if side == "positive" else -1) * _distance(p, plane) >= -tolerance
        ]
        remap = {old: new for new, old in enumerate(retained)}
        old_boundaries = {
            _edge(remap[a], remap[b])
            for (a, b), entries in original_edges.items()
            if len(entries) == 1 and a in remap and b in remap
        }
        boundary = [edge for edge in boundary if _edge(*edge) not in old_boundaries]
    plan.affected.update(i for edge in boundary for i in edge)
    if fill and boundary:
        loop, centre = _cap_loop(
            boundary, plan.points, plane, tolerance, checkpoint, cap_mode
        )
        _limits(
            len(plan.points) + 1,
            len(plan.faces) + len(loop),
            sum(len(f) - 2 for f in plan.faces) + len(loop),
            budget,
        )
        centre_id = len(plan.points)
        # Preflight the new centre's membership before generating its geometry.
        _updated_sets(
            plan.sets,
            tuple(sorted(plan.affected | {centre_id})),
            centre_id + 1,
            name,
            membership,
            budget.max_vertex_set_memberships,
            checkpoint,
        )
        plan.points.append(centre)
        plan.affected.add(centre_id)
        plan.faces.extend((centre_id, b, a) for a, b in boundary)
    return _finish(snapshot, plan, name, membership, budget, checkpoint, fill)


def _symmetrize(source, plane, side, tolerance, name, membership, budget):
    budget, checkpoint = _context(plane, side, tolerance, name, membership, budget)
    snapshot = _capture_polygon(source, checkpoint, budget)
    from waxworks.models.polygon_mesh import _reject_ngons
    _reject_ngons(snapshot, "Bisect/symmetry")
    _closed(snapshot, checkpoint)
    plan = _clip(
        snapshot, plane, side, tolerance, budget, checkpoint, remove_plane_faces=True
    )
    _unique_seam(plan.points, plan.seam, plane, tolerance, checkpoint)
    offplane = [i for i in range(len(plan.points)) if i not in plan.seam]
    if not offplane:
        raise ValueError("Symmetry requires off-plane source geometry")
    triangles = sum(len(f) - 2 for f in plan.faces)
    _limits(
        len(plan.points) + len(offplane), len(plan.faces) * 2, triangles * 2, budget
    )
    affected = (
        plan.affected
        | plan.seam
        | set(range(len(plan.points), len(plan.points) + len(offplane)))
    )
    sets = _updated_sets(
        plan.sets,
        tuple(sorted(affected)),
        len(plan.points) + len(offplane),
        name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    from waxworks.models.mesh_modifiers import _mirror_value

    half = _capture_polygon(
        PolygonMesh(
            snapshot.name, snapshot.role, plan.points, plan.faces, dict(plan.sets)
        ),
        checkpoint,
        budget,
    )
    canonical = (
        plane
        if side == "positive"
        else MeshPlane(plane.point_m, tuple(-v for v in plane.normal))
    )
    return _mirror_value(half, canonical, sets, budget, checkpoint, seam=plan.seam)
