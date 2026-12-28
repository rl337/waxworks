"""Internal deterministic endpoint collapse with full links and static solid gating."""

import math
from collections import Counter, defaultdict

from waxworks.models.mesh_selection import VertexIndices, _destination, _updated_sets
from waxworks.models.mesh_surface import (
    _capture,
    _cross,
    _dot,
    _quality,
    _result,
    _sub,
    _work,
)
from waxworks.models.mesh_transform import _finite_number
from waxworks.models.polygon_mesh import PolygonMesh


def _structure(faces):
    incident = defaultdict(list)
    edges = defaultdict(list)
    for fi, f in enumerate(faces):
        for j, a in enumerate(f):
            incident[a].append(fi)
            b = f[(j + 1) % 3]
            edges[min(a, b), max(a, b)].append(fi)
    return incident, edges


def _link(vertex, faces, incident):
    link = {()}
    for fi in incident[vertex]:
        pair = tuple(sorted(i for i in faces[fi] if i != vertex))
        link.add(pair)
        link.update((i,) for i in pair)
    return link


def _link_compatible(a, b, faces, incident, entries):
    opposite = {next(i for i in faces[fi] if i not in (a, b)) for fi in entries}
    return (
        len(entries) == 2
        and len(opposite) == 2
        and (_link(a, faces, incident) & _link(b, faces, incident))
        == ({()} | {(i,) for i in opposite})
    )


def _links_valid(vertices, faces, incident):
    for vertex in vertices:
        if vertex not in incident:
            return False
        link = defaultdict(set)
        for fi in incident[vertex]:
            a, b = [i for i in faces[fi] if i != vertex]
            link[a].add(b)
            link[b].add(a)
        if not link or any(len(row) != 2 for row in link.values()):
            return False
        pending = [next(iter(link))]
        seen = set()
        while pending:
            i = pending.pop()
            if i not in seen:
                seen.add(i)
                pending.extend(link[i] - seen)
        if len(seen) != len(link):
            return False
    return True


def collapse_short_edges(
    source,
    *,
    tolerance_m,
    max_collapses,
    protected_vertices,
    vertex_set_name,
    membership,
    budget,
):
    budget, checkpoint = _work(budget)
    _destination(vertex_set_name, membership)
    if not _finite_number(tolerance_m) or tolerance_m <= 0:
        raise ValueError("Collapse tolerance must be positive finite metres")
    if type(max_collapses) is not int or not 0 <= max_collapses <= 10000:
        raise ValueError("Collapse count must be0..10000")
    protected_vertices = (
        VertexIndices(()) if protected_vertices is None else protected_vertices
    )
    if type(protected_vertices) is not VertexIndices:
        raise ValueError("Expected protected VertexIndices")
    s, _, _ = _capture(source, budget, checkpoint)
    protected = set(protected_vertices.indices)
    if any(i >= len(s.vertices) for i in protected):
        raise ValueError("Protected vertex ID out of range")
    try:
        from waxworks.models.mesh_union_validation import validate_solid
    except ImportError as exc:
        raise ValueError(
            "Endpoint collapse qualification requires the local surface extra (NumPy)"
        ) from exc
    initial_mesh = PolygonMesh(
        s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
    )
    source_predicates = {}
    source_solid, _, _ = validate_solid(
        initial_mesh,
        checkpoint=checkpoint,
        budget=budget,
        predicate_statistics=source_predicates,
    )
    points = s.vertices
    faces = list(s.faces)
    owners = list(range(len(faces)))
    clusters = {i: {i} for i in range(len(points))}
    root = list(range(len(points)))
    affected = set()
    collapses = []
    reasons = Counter()
    last_reasons = {}
    count_stop = False
    before = _quality(points, faces, checkpoint)
    for step in range(max_collapses + 1):
        checkpoint()
        incident, edges = _structure(faces)
        short = sorted(
            (math.dist(points[a], points[b]), a, b)
            for a, b in edges
            if math.dist(points[a], points[b]) < tolerance_m
        )
        if not short:
            break
        if step == max_collapses:
            count_stop = True
            break
        accepted = False
        last_reasons = {}
        for _, a, b in short:
            checkpoint()

            def reject(reason):
                reasons[reason] += 1
                last_reasons[a, b] = reason

            if a in protected and b in protected:
                reject("both-endpoints-protected")
                continue
            keep, remove = (b, a) if b in protected else (a, b)
            if not _link_compatible(a, b, faces, incident, edges[a, b]):
                reject("simplicial-link")
                continue
            merged = clusters[keep] | clusters[remove]
            if any(
                math.dist(points[i], points[keep]) > tolerance_m * (1 + 1e-12)
                for i in merged
            ):
                reject("original-cluster-radius")
                continue
            output = []
            mapped = []
            changed = set()
            valid = True
            for fi, f in enumerate(faces):
                if fi % 256 == 0:
                    checkpoint()
                if remove not in f:
                    output.append(f)
                    mapped.append(owners[fi])
                    continue
                changed.update(f)
                if keep in f:
                    continue
                nf = tuple(keep if i == remove else i for i in f)
                old = _cross(
                    _sub(points[f[1]], points[f[0]]), _sub(points[f[2]], points[f[0]])
                )
                new = _cross(
                    _sub(points[nf[1]], points[nf[0]]),
                    _sub(points[nf[2]], points[nf[0]]),
                )
                l0, l1 = math.hypot(*old), math.hypot(*new)
                if l1 <= 1e-12 * l0 or _dot(old, new) < 0.5 * l0 * l1:
                    valid = False
                    break
                output.append(nf)
                mapped.append(owners[fi])
            if not valid:
                reject("local-area-or-orientation")
                continue
            if len({tuple(sorted(f)) for f in output}) != len(output):
                reject("duplicate-face")
                continue
            out_incident, _ = _structure(output)
            if not _links_valid((changed | {keep}) - {remove}, output, out_incident):
                reject("affected-vertex-link")
                continue
            faces, owners = output, mapped
            affected.update(changed)
            affected.add(keep)
            for i in clusters[remove]:
                root[i] = keep
            clusters[keep] = merged
            del clusters[remove]
            collapses.append((remove, keep))
            accepted = True
            break
        if not accepted:
            break
    survivors = sorted(clusters)
    old_to_new = {old: new for new, old in enumerate(survivors)}
    deleted = sorted(set(range(len(points))) - set(survivors))
    new_points = [points[i] for i in survivors]
    new_faces = [tuple(old_to_new[i] for i in f) for f in faces]
    sets = tuple(
        (
            name,
            VertexIndices(
                tuple(sorted(old_to_new[i] for i in ids.indices if i in old_to_new))
            ),
        )
        for name, ids in s.vertex_sets
    )
    participants = tuple(sorted(old_to_new[i] for i in affected if i in old_to_new))
    sets = _updated_sets(
        sets,
        participants,
        len(new_points),
        vertex_set_name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    candidate = PolygonMesh(s.name, s.role, new_points, new_faces, dict(sets))
    from waxworks.models.subdivision_surface import _topology

    _topology(new_faces, len(new_points), checkpoint)
    output_predicates = {}
    solid, _, _ = validate_solid(
        candidate,
        checkpoint=checkpoint,
        budget=budget,
        predicate_statistics=output_predicates,
    )
    for i in protected:
        if i not in old_to_new or new_points[old_to_new[i]] != points[i]:
            raise ValueError("Protected endpoint changed")

    # Resolve ancestry transitively; memberships intentionally do not use it.
    def ancestor(i):
        while root[i] != i:
            i = root[i]
        return i

    displacement = max(
        math.dist(points[i], points[ancestor(i)]) for i in range(len(points))
    )
    if displacement > tolerance_m * (1 + 1e-12):
        raise ValueError("Original-point tolerance exceeded")
    _, remaining_edges = _structure(faces)
    remaining = [
        dict(
            edge=[a, b],
            length_m=math.dist(points[a], points[b]),
            reason="count-limit"
            if count_stop
            else last_reasons.get((a, b), "ineligible"),
        )
        for a, b in sorted(remaining_edges)
        if math.dist(points[a], points[b]) < tolerance_m
    ]
    report = dict(
        operation="endpoint-short-edge-collapse",
        backend="python-cpu",
        before=before,
        after=_quality(new_points, new_faces, checkpoint),
        termination="qualified-partial-count-limit"
        if count_stop
        else "completed-local-eligibility",
        collapses=len(collapses),
        old_to_new={str(i): j for i, j in old_to_new.items()},
        deleted_old_ids=deleted,
        collapsed_to_old_id={str(i): ancestor(i) for i in deleted},
        max_original_point_displacement_m=displacement,
        remaining_short_edges=remaining,
        ineligible_attempts=dict(reasons),
        source_solid=source_solid,
        source_predicate_statistics=source_predicates,
        output_predicate_statistics=output_predicates,
        output_solid=solid,
        protected_old_ids=sorted(protected),
        membership="survivors only; deleted membership drops; ancestry is separate",
        normals="invalidated; explicitly recompute delivery",
        surface_distance_guarantee=False,
    )
    return _result(
        new_points, new_faces, s, sets, report, owners, (), budget, checkpoint
    )
