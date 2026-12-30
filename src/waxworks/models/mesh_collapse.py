"""Internal deterministic endpoint collapse with full links and static solid gating."""

import math
from collections import Counter, defaultdict

from waxworks.models.mesh_selection import VertexIndices, _destination, _updated_sets
from waxworks.models.mesh_surface import (
    _capture,
    _cross,
    _dot,
    _quality,
    _requested_edges,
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
    edges,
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
    s, source_edges, _ = _capture(source, budget, checkpoint)
    targets = (
        None
        if edges is None
        else set(
            _requested_edges(edges, source_edges, len(s.vertices), budget, checkpoint)
        )
    )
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
            if (targets is None or (a, b) in targets)
            and math.dist(points[a], points[b]) < tolerance_m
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
        if (targets is None or (a, b) in targets)
        and math.dist(points[a], points[b]) < tolerance_m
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
    if targets is not None:
        collapsed = {tuple(sorted(e)) for e in collapses}
        outcomes = []
        for a, b in sorted(targets):
            if (a, b) in collapsed:
                status = "collapsed"
            elif (
                a not in clusters or b not in clusters or (a, b) not in remaining_edges
            ):
                status = "removed-by-another-target-collapse"
            elif math.dist(points[a], points[b]) >= tolerance_m:
                status = "not-short"
            elif count_stop:
                status = "count-limit"
            elif a in protected and b in protected:
                status = "protected"
            else:
                status = "rejected-by-validity-checks"
            outcomes.append(dict(edge=[a, b], status=status))
        report.update(
            requested_edges=[list(e) for e in sorted(targets)],
            edge_target_outcomes=outcomes,
            collapse_steps=[dict(removed=a, retained=b) for a, b in collapses],
            edge_scope="Fixed source-edge allowlist; no endpoint retargeting",
        )
    return _result(
        new_points, new_faces, s, sets, report, owners, (), budget, checkpoint
    )


def _checked_edge_collapse(
    kernel,
    source,
    *,
    tolerance_m,
    max_collapses,
    edges,
    protected_vertices,
    vertex_set_name,
    membership,
    budget,
):
    """Capture target eligibility and independently verify returned edit lineage."""
    if edges is None:
        # Preserve calls to existing injected implementations for legacy mode.
        return kernel.collapse(
            source,
            tolerance_m=tolerance_m,
            max_collapses=max_collapses,
            protected_vertices=protected_vertices,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        )
    import inspect
    import json
    from dataclasses import replace
    from time import perf_counter

    from waxworks.models.mesh_surface import SurfaceResult

    started = perf_counter()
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
    s, existing, _ = _capture(source, budget, checkpoint)
    targets = tuple(
        _requested_edges(edges, existing, len(s.vertices), budget, checkpoint)
    )
    held = set(protected_vertices.indices)
    if any(i >= len(s.vertices) for i in held):
        raise ValueError("Protected vertex ID out of range")
    captured = PolygonMesh(
        s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
    )
    remaining = budget.max_seconds - (perf_counter() - started)
    checkpoint()
    kwargs = dict(
        tolerance_m=tolerance_m,
        max_collapses=max_collapses,
        edges=targets,
        protected_vertices=protected_vertices,
        vertex_set_name=vertex_set_name,
        membership=membership,
        budget=replace(budget, max_seconds=max(1e-9, remaining)),
    )
    try:
        inspect.signature(kernel.collapse).bind(captured, **kwargs)
    except (ValueError, TypeError) as exc:
        raise ValueError(
            "Injected collapse kernel does not support explicit edges"
        ) from exc
    result = kernel.collapse(captured, **kwargs)
    checkpoint()
    if not isinstance(result, SurfaceResult):
        raise ValueError("Collapse kernel returned unsupported result")
    output, _, _ = _capture(result.materialize(), budget, checkpoint)
    report = json.loads(result._diagnostics_json)
    steps = report.get("collapse_steps")
    if type(steps) is not list or len(steps) > max_collapses:
        raise ValueError("Targeted collapse kernel omitted or exceeded edit sequence")
    live = set(range(len(s.vertices)))
    faces = list(s.faces)
    owners = list(range(len(faces)))
    affected = set()
    roots = list(range(len(s.vertices)))
    for step in steps:
        checkpoint()
        if type(step) is not dict or set(step) != {"removed", "retained"}:
            raise ValueError("Invalid targeted collapse step")
        remove, keep = step["removed"], step["retained"]
        if (
            type(remove) is not int
            or type(keep) is not int
            or remove == keep
            or remove not in live
            or keep not in live
            or tuple(sorted((remove, keep))) not in targets
            or remove in held
        ):
            raise ValueError("Collapse kernel used an unrequested or protected edge")
        if math.dist(s.vertices[remove], s.vertices[keep]) >= tolerance_m:
            raise ValueError("Collapse kernel exceeded requested edge length")
        incident, current_edges = _structure(faces)
        checkpoint()
        pair = tuple(sorted((remove, keep)))
        if pair not in current_edges:
            raise ValueError("Collapse kernel retargeted a missing edge")
        if not _link_compatible(*pair, faces, incident, current_edges[pair]):
            raise ValueError("Collapse kernel violated simplicial link condition")
        next_faces, next_owners = [], []
        changed = set()
        for fi, (f, owner) in enumerate(zip(faces, owners)):
            if fi % 256 == 0:
                checkpoint()
            if remove in f:
                affected.update(f)
                changed.update(f)
                if keep in f:
                    continue
                updated = tuple(keep if i == remove else i for i in f)
                a, b, c = (s.vertices[i] for i in f)
                x, y, z = (s.vertices[i] for i in updated)
                old = _cross(_sub(b, a), _sub(c, a))
                new = _cross(_sub(y, x), _sub(z, x))
                l0, l1 = math.hypot(*old), math.hypot(*new)
                if l1 <= 1e-12 * l0 or _dot(old, new) < 0.5 * l0 * l1:
                    raise ValueError("Collapse kernel violated local area/orientation")
                f = updated
            next_faces.append(f)
            next_owners.append(owner)
        live.remove(remove)
        roots = [keep if i == remove else i for i in roots]
        for i, root in enumerate(roots):
            if i % 512 == 0:
                checkpoint()
            if root == keep and math.dist(
                s.vertices[i], s.vertices[keep]
            ) > tolerance_m * (1 + 1e-12):
                raise ValueError("Collapse kernel exceeded intermediate cluster radius")
        if len({tuple(sorted(f)) for f in next_faces}) != len(next_faces):
            raise ValueError("Collapse kernel produced duplicate faces")
        out_incident, _ = _structure(next_faces)
        checkpoint()
        if not _links_valid((changed | {keep}) - {remove}, next_faces, out_incident):
            raise ValueError("Collapse kernel violated affected vertex links")
        faces, owners = next_faces, next_owners
    checkpoint()
    survivors = sorted(live)
    mapping = {i: j for j, i in enumerate(survivors)}
    expected_faces = tuple(tuple(mapping[i] for i in f) for f in faces)
    checkpoint()
    expected_sets = tuple(
        (name, VertexIndices(tuple(mapping[i] for i in ids.indices if i in live)))
        for name, ids in s.vertex_sets
    )
    checkpoint()
    participants = tuple(sorted(mapping[i] for i in affected if i in live))
    expected_sets = _updated_sets(
        expected_sets,
        participants,
        len(live),
        vertex_set_name,
        membership,
        budget.max_vertex_set_memberships,
        checkpoint,
    )
    if (
        output.vertices != tuple(s.vertices[i] for i in survivors)
        or output.faces != expected_faces
        or output.vertex_sets != expected_sets
        or result.face_sources != tuple(owners)
        or result.edge_parents
    ):
        raise ValueError(
            "Collapse kernel violated targeted geometry, ancestry or memberships"
        )
    if output.name != s.name or output.role != s.role:
        raise ValueError("Collapse kernel changed mesh identity")
    if report.get("requested_edges") != [list(e) for e in targets]:
        raise ValueError("Collapse kernel omitted captured edge eligibility")
    if report.get("old_to_new") != {str(i): j for i, j in mapping.items()}:
        raise ValueError("Collapse kernel violated survivor correspondence")
    deleted = sorted(set(range(len(s.vertices))) - live)
    if (
        report.get("deleted_old_ids") != deleted
        or report.get("collapses") != len(steps)
        or report.get("collapsed_to_old_id") != {str(i): roots[i] for i in deleted}
    ):
        raise ValueError("Collapse kernel violated deletion ancestry")
    if any(
        math.dist(s.vertices[i], s.vertices[roots[i]]) > tolerance_m * (1 + 1e-12)
        for i in deleted
    ):
        raise ValueError("Collapse kernel exceeded original-point tolerance")
    checkpoint()
    return result
