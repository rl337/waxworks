"""Independent bounded solid and operation checks for the binary-union worker."""

from collections import defaultdict

import numpy as np

from waxworks.models.mesh_bisect import _closed
from waxworks.models.polygon_mesh import _capture_polygon


def _plane_segment(triangle, distances, tolerance):
    points = [
        p for p, d in zip(triangle, distances, strict=True) if abs(d) <= tolerance
    ]
    for i in range(3):
        j = (i + 1) % 3
        if distances[i] * distances[j] < 0:
            t = distances[i] / (distances[i] - distances[j])
            points.append((1 - t) * triangle[i] + t * triangle[j])
    return np.asarray(points)


def _coplanar_overlap(a, b, shared, normal, tolerance):
    axes = [i for i in range(3) if i != np.argmax(abs(normal))]
    aa = a[:, axes]
    bb = b[:, axes]
    polygon = list(aa)

    def cross(u, v):
        return u[0] * v[1] - u[1] * v[0]

    sign = 1 if cross(bb[1] - bb[0], bb[2] - bb[0]) > 0 else -1
    for i in range(3):
        u, v = bb[i], bb[(i + 1) % 3]
        edge = v - u
        prior = polygon
        polygon = []
        if not prior:
            return False
        for p, q in zip(prior, prior[1:] + prior[:1]):
            dp = sign * cross(edge, p - u)
            dq = sign * cross(edge, q - u)
            if dp >= 0:
                polygon.append(p)
            if (dp > 0 and dq < 0) or (dp < 0 and dq > 0):
                polygon.append(p + (q - p) * dp / (dp - dq))
    if not polygon:
        # Exact clipping can omit zero-area boundary contacts. A separated-axis
        # test still rejects non-topological touching components conservatively.
        if shared:
            return False
        for tri in (aa, bb):
            for i in range(3):
                edge = tri[(i + 1) % 3] - tri[i]
                axis = np.array([-edge[1], edge[0]])
                pa, pb = aa @ axis, bb @ axis
                if min(pa.max(), pb.max()) < max(
                    pa.min(), pb.min()
                ) - tolerance * np.linalg.norm(axis):
                    return False
        return True
    area = abs(sum(cross(p, q) for p, q in zip(polygon, polygon[1:] + polygon[:1]))) / 2
    span = max(np.ptp(aa, axis=0).max(), np.ptp(bb, axis=0).max())
    if area > tolerance * span:
        return True
    if not shared:
        return True
    allowed = np.asarray(shared)[:, axes]
    for p in polygon:
        if len(allowed) == 1:
            if np.linalg.norm(p - allowed[0]) > 4 * tolerance:
                return True
        else:
            edge = allowed[1] - allowed[0]
            length = edge @ edge
            t = np.clip((p - allowed[0]) @ edge / length, 0, 1)
            if np.linalg.norm(p - (allowed[0] + t * edge)) > 4 * tolerance:
                return True
    return False


def embedded_check(vertices, faces, tolerance, *, checkpoint=None, statistics=None):
    """Reject triangle intersections/contacts beyond shared canonical features."""
    tri = vertices[faces]
    low, high = tri.min(axis=1), tri.max(axis=1)
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    candidates = 0
    for i in range(len(tri)):
        if checkpoint and i % 32 == 0:
            checkpoint()
        matches = (
            np.flatnonzero(
                np.all(low[i] <= high[i + 1 :] + tolerance, axis=1)
                & np.all(low[i + 1 :] <= high[i] + tolerance, axis=1)
            )
            + i
            + 1
        )
        for j in matches:
            candidates += 1
            if checkpoint and candidates % 128 == 0:
                checkpoint()
            shared_ids = set(faces[i]) & set(faces[j])
            shared = [vertices[k] for k in shared_ids]
            a, b = tri[i], tri[j]
            na, nb = normals[i], normals[j]
            da = (a - b[0]) @ nb
            db = (b - a[0]) @ na
            if (
                da.min() > tolerance
                or da.max() < -tolerance
                or db.min() > tolerance
                or db.max() < -tolerance
            ):
                continue
            if max(abs(da).max(), abs(db).max()) <= tolerance:
                if _coplanar_overlap(a, b, shared, na, tolerance):
                    if _exact_shared_feature_separation(
                        vertices,
                        faces[i],
                        faces[j],
                        checkpoint=checkpoint,
                        statistics=statistics,
                    ) or (
                        not shared
                        and _exact_clearance_separation(
                            a,
                            b,
                            tolerance,
                            checkpoint=checkpoint,
                            statistics=statistics,
                        )
                    ):
                        continue
                    raise ValueError(
                        f"Coplanar overlap or ambiguous contact at triangles {i},{j}"
                    )
            else:
                if len(shared_ids) >= 2:
                    continue
                sa = _plane_segment(a, da, tolerance)
                sb = _plane_segment(b, db, tolerance)
                if not len(sa) or not len(sb):
                    continue
                direction = np.cross(na, nb)
                length = np.linalg.norm(direction)
                if length < 1e-12:
                    continue
                direction /= length
                ia, ib = sa @ direction, sb @ direction
                lo = max(ia.min(), ib.min())
                hi = min(ia.max(), ib.max())
                if hi < lo - tolerance:
                    continue
                if (
                    not shared
                    or hi - lo > 4 * tolerance
                    or abs((shared[0] @ direction) - (lo + hi) / 2) > 4 * tolerance
                ):
                    if _exact_shared_feature_separation(
                        vertices,
                        faces[i],
                        faces[j],
                        checkpoint=checkpoint,
                        statistics=statistics,
                    ) or (
                        not shared
                        and _exact_clearance_separation(
                            a,
                            b,
                            tolerance,
                            checkpoint=checkpoint,
                            statistics=statistics,
                        )
                    ):
                        continue
                    raise ValueError(
                        f"Intersection or ambiguous contact at triangles {i},{j}"
                    )
    return candidates


def winding(vertices, faces, points):
    tri = vertices[faces]
    answer = []
    for p in points:
        a, b, c = (tri[:, i] - p for i in range(3))
        la = np.linalg.norm(a, axis=1)
        lb = np.linalg.norm(b, axis=1)
        lc = np.linalg.norm(c, axis=1)
        num = np.einsum("ij,ij->i", a, np.cross(b, c))
        den = (
            la * lb * lc
            + np.einsum("ij,ij->i", a, b) * lc
            + np.einsum("ij,ij->i", b, c) * la
            + np.einsum("ij,ij->i", c, a) * lb
        )
        answer.append(float(abs(np.arctan2(num, den).sum() / (2 * np.pi))))
    return np.asarray(answer)


def validate_solid(
    mesh, *, single_shell=False, checkpoint=None, budget=None, predicate_statistics=None
):
    check = (lambda: None) if checkpoint is None else checkpoint
    check()
    s = _capture_polygon(mesh, check, budget)
    _closed(s, check)
    v = np.asarray(s.vertices, dtype=float)
    faces = np.asarray(s._mesh().triangles, dtype=int)
    if len(set(map(tuple, v))) != len(v):
        raise ValueError("Coincident canonical vertices/contact unsupported")
    adjacency = defaultdict(set)
    for fi, f in enumerate(faces):
        if fi % 128 == 0:
            check()
        for a, b in zip(f, np.roll(f, -1)):
            adjacency[int(a)].add(int(b))
            adjacency[int(b)].add(int(a))
    unseen = set(range(len(v)))
    shells = []
    tri = v[faces]
    double_area = np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
    )
    tolerance = 0.0
    scales = []
    while unseen:
        check()
        start = next(iter(unseen))
        pending = [start]
        component = set()
        while pending:
            i = pending.pop()
            if i in unseen:
                unseen.remove(i)
                component.add(i)
                pending.extend(adjacency[i])
        mask = np.asarray([int(f[0]) in component for f in faces])
        t = tri[mask]
        scale = float(np.ptp(v[list(component)], axis=0).max())
        scales.append(scale)
        origin = v[start]
        r = t - origin
        volume = float(
            np.einsum("ij,ij->i", r[:, 0], np.cross(r[:, 1], r[:, 2])).sum() / 6
        )
        if scale <= 0 or volume <= scale**3 * 1e-14:
            raise ValueError("Cavity, inward or degenerate shell unsupported")
        if double_area[mask].min() <= scale**2 * 1e-14:
            raise ValueError("Triangle area quality threshold exceeded")
        edge_max = np.maximum.reduce(
            [np.linalg.norm(t[:, i] - t[:, (i + 1) % 3], axis=1) for i in range(3)]
        )
        if np.min(double_area[mask] / edge_max**2) <= 1e-12:
            raise ValueError("Triangle aspect quality threshold exceeded")
        tolerance = max(tolerance, scale * 1e-10)
        edges = {
            tuple(sorted((int(a), int(b))))
            for f in faces[mask]
            for a, b in zip(f, np.roll(f, -1))
        }
        shells.append(
            dict(
                vertices=len(component),
                triangles=int(mask.sum()),
                euler=len(component) - len(edges) + int(mask.sum()),
                signed_volume_m3=volume,
                scale_m=scale,
            )
        )
    if single_shell and (len(shells) != 1 or shells[0]["euler"] != 2):
        raise ValueError("Initial union operands require one genus-zero outward shell")
    candidates = embedded_check(
        v, faces, tolerance, checkpoint=check, statistics=predicate_statistics
    )
    # Separate positive shells must also not be nested/overlapping volumes.
    if len(shells) > 1:
        # Every face's inward/outward boundary is independently checked below;
        # nested shell ambiguity is conservatively rejected by component probes.
        labels = {}
        idx = 0
        for start in range(len(v)):
            if start in labels:
                continue
            pending = [start]
            while pending:
                i = pending.pop()
                if i not in labels:
                    labels[i] = idx
                    pending.extend(adjacency[i])
            idx += 1
        for label in range(idx):
            probe = v[next(i for i, k in labels.items() if k == label)]
            other = faces[np.asarray([labels[int(f[0])] != label for f in faces])]
            if winding(v, other, [probe])[0] > 0.5:
                raise ValueError("Nested solid shells unsupported")
    return (
        dict(
            shells=shells,
            net_volume_m3=sum(s["signed_volume_m3"] for s in shells),
            min_double_area_m2=float(double_area.min()),
            intersection_candidate_pairs=candidates,
            embedded_intersections=0,
            numerical_contact_tolerance_m=tolerance,
            quality="per-shell doublearea>scale²1e-14, doublearea/maxedge²>1e-12",
        ),
        v,
        faces,
    )


def barycentric(points, triangle, tolerance):
    triangle = np.asarray(triangle, dtype=float)
    a, b, c = triangle
    u = b - a
    v = c - a
    normal = np.cross(u, v)
    area = np.linalg.norm(normal)
    if area == 0:
        raise ValueError("Collapsed source triangle")
    normal /= area
    if abs((points - a) @ normal).max() > tolerance:
        raise ValueError("Unqualified source-face plane correspondence")
    aa = u @ u
    bb = u @ v
    cc = v @ v
    den = aa * cc - bb * bb
    if not np.isfinite(den) or den <= 0:
        raise ValueError("Ambiguous source triangle numerical conditioning")
    p = points - a
    d = p @ u
    e = p @ v
    s = (cc * d - bb * e) / den
    t = (aa * e - bb * d) / den
    weights = np.column_stack((1 - s - t, s, t))
    if not np.isfinite(weights).all():
        raise ValueError("Nonfinite source correspondence")
    if weights.min() < -1e-7 or weights.max() > 1 + 1e-7:
        raise ValueError("Output spans unsupported source-face/normal partition")
    return weights


def boundary_coverage(sources, vertices, faces, normals, owners, face_ids):
    """Sample visible source boundaries; completely cover disjoint source areas."""
    tri = vertices[faces]
    normal_data = np.asarray(normals).reshape(-1, 3, 3)
    source_groups = defaultdict(list)
    for i, (owner, fid) in enumerate(zip(owners, face_ids, strict=True)):
        source_groups[int(owner), int(fid)].append(i)
    a, b = sources[0][0], sources[1][0]
    disjoint = bool(
        np.any(a.max(axis=0) < b.min(axis=0)) or np.any(b.max(axis=0) < a.min(axis=0))
    )
    low, high = tri.min(axis=1), tri.max(axis=1)
    samples = 0
    maximum_error = 0.0
    for operand, (sv, st, sn) in enumerate(sources):
        source_tri = sv[st]
        cross = np.cross(
            source_tri[:, 1] - source_tri[:, 0], source_tri[:, 2] - source_tri[:, 0]
        )
        double_area = np.linalg.norm(cross, axis=1)
        unit = cross / double_area[:, None]
        scale = float(np.ptp(sv, axis=0).max())
        tolerance = scale * 1e-10
        if disjoint:
            for fid in range(len(st)):
                children = tri[source_groups[operand, fid]]
                actual = (
                    0.0
                    if len(children) == 0
                    else np.linalg.norm(
                        np.cross(
                            children[:, 1] - children[:, 0],
                            children[:, 2] - children[:, 0],
                        ),
                        axis=1,
                    ).sum()
                )
                if abs(actual - double_area[fid]) > double_area[fid] * 1e-8:
                    raise ValueError(
                        "Disjoint union omitted or changed a complete source region"
                    )
        other_v, other_t, _ = sources[1 - operand]
        longest = np.maximum.reduce(
            [
                np.linalg.norm(source_tri[:, i] - source_tri[:, (i + 1) % 3], axis=1)
                for i in range(3)
            ]
        )
        offset = np.minimum(scale * 1e-6, 0.005 * double_area / longest)
        for weights in (
            (1 / 3, 1 / 3, 1 / 3),
            (0.5, 0.25, 0.25),
            (0.25, 0.5, 0.25),
            (0.25, 0.25, 0.5),
        ):
            points = np.asarray(weights) @ source_tri
            outside = winding(other_v, other_t, points + unit * offset[:, None]) < 0.5
            for fid in np.flatnonzero(outside):
                p = points[fid]
                expected = np.asarray(weights) @ sn[fid]
                expected /= np.linalg.norm(expected)
                candidates = list(source_groups[operand, int(fid)])
                # A partly coincident source face may have some children while
                # another operand owns the remaining part. Qualify both regions.
                fallback = np.flatnonzero(
                    np.all(low <= p + tolerance, axis=1)
                    & np.all(high >= p - tolerance, axis=1)
                )
                candidates.extend(i for i in fallback if i not in candidates)
                found = False
                for i in candidates:
                    out_normal = np.cross(tri[i, 1] - tri[i, 0], tri[i, 2] - tri[i, 0])
                    if out_normal @ unit[fid] <= 0:
                        continue
                    try:
                        w = barycentric(p[None, :], tri[i], tolerance)[0]
                    except ValueError:
                        continue
                    actual = w @ normal_data[i]
                    actual /= np.linalg.norm(actual)
                    error = float(np.arccos(np.clip(actual @ expected, -1, 1)))
                    if error > 0.01:
                        continue
                    maximum_error = max(maximum_error, error)
                    found = True
                    break
                if not found:
                    raise ValueError(
                        "Missing visible source boundary or conflicting coincident shading"
                    )
                samples += 1
    return dict(
        visible_source_samples=samples,
        source_sample_rule="Centre and three quarter-weight points per source triangle",
        disjoint_complete_per_source_triangle_area_check=disjoint,
        maximum_source_coverage_normal_error_rad=maximum_error,
        coverage="Deterministic samples; complete area coverage for disjoint bounds only",
    )


def _exact_clearance_separation(a, b, tolerance, *, checkpoint=None, statistics=None):
    """Certify a strict metric gap for an otherwise ambiguous triangle rejection.

    Exact rational arithmetic on stored binary floats bounds the physical gap
    along at most17 axes. A certificate is sufficient, not a complete distance
    algorithm. Inconclusive, degenerate and nonfinite inputs decline. This
    internal fallback does not change the caller's tolerance or topology policy.
    The caller's cumulative checkpoint covers capture and every tested axis.
    """
    import math
    from fractions import Fraction

    def check():
        if checkpoint:
            checkpoint()

    def count(key):
        if statistics is not None:
            key = "clearance-" + key
            statistics[key] = statistics.get(key, 0) + 1

    check()
    count("attempts")
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Expected finite nonnegative clearance tolerance")
    if any(not math.isfinite(float(x)) for t in (a, b) for p in t for x in p):
        count("nonfinite")
        return False
    a, b = [[tuple(Fraction(float(x)) for x in p) for p in t] for t in (a, b)]

    def sub(x, y):
        return tuple(i - j for i, j in zip(x, y))

    def cross(x, y):
        return (
            x[1] * y[2] - x[2] * y[1],
            x[2] * y[0] - x[0] * y[2],
            x[0] * y[1] - x[1] * y[0],
        )

    def dot(x, y):
        return sum(i * j for i, j in zip(x, y))

    ea = [sub(a[(i + 1) % 3], a[i]) for i in range(3)]
    eb = [sub(b[(i + 1) % 3], b[i]) for i in range(3)]
    na, nb = cross(ea[0], ea[1]), cross(eb[0], eb[1])
    if not any(na) or not any(nb):
        count("degenerate")
        return False
    axes = (
        [na, nb]
        + [cross(x, y) for x in ea for y in eb]
        + [cross(e, na) for e in ea]
        + [cross(e, nb) for e in eb]
    )
    tol = Fraction(float(tolerance))
    for axis in axes:
        check()
        norm_squared = dot(axis, axis)
        if not norm_squared:
            continue
        av, bv = [dot(p, axis) for p in a], [dot(p, axis) for p in b]
        gap = max(min(av) - max(bv), min(bv) - max(av))
        if gap > 0 and gap * gap > tol * tol * norm_squared:
            count("proved")
            return True
    count("declined")
    return False


def _exact_shared_feature_separation(
    vertices, first, second, *, checkpoint=None, statistics=None
):
    """Refine a fuzzy rejection only with an exact shared-feature separation proof.

    Original finite binary coordinates become exact rationals before arithmetic.
    No unshared near contacts or interior overlaps pass. Inconclusive face-plane
    tests may use exact zero-gap support confinement to the canonical feature.
    This proves only represented open-interior separation, not clearance or
    perturbation stability. Work is bounded to two triangles and checkpoints.
    """
    import math
    from fractions import Fraction

    def count(key):
        if statistics is not None:
            statistics[key] = statistics.get(key, 0) + 1

    count("attempts")
    shared = set(first) & set(second)
    if len(shared) not in (1, 2):
        count("no-single-shared-feature")
        return False
    if checkpoint:
        checkpoint()
    points = {}
    for i in set(first) | set(second):
        row = tuple(float(x) for x in vertices[i])
        if not all(math.isfinite(x) for x in row):
            count("nonfinite")
            return False
        points[i] = tuple(Fraction.from_float(x) for x in row)
    planes = []
    for face in (first, second):
        a, b, c = (points[i] for i in face)
        u = tuple(b[k] - a[k] for k in range(3))
        v = tuple(c[k] - a[k] for k in range(3))
        normal = (
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        )
        if not any(normal):
            count("degenerate-plane")
            return False
        planes.append((a, normal))
    for face, (origin, normal) in zip((second, first), planes):
        if checkpoint:
            checkpoint()
        signs = []
        for i in face:
            if i in shared:
                continue
            determinant = sum((points[i][k] - origin[k]) * normal[k] for k in range(3))
            signs.append((determinant > 0) - (determinant < 0))
        if signs and all(sign == signs[0] and sign != 0 for sign in signs):
            count("proved-open-interior-separation")
            return True
        count("zero-sign" if 0 in signs else "mixed-sign")

    # Opposite intersection rays can meet only at the shared feature even when
    # both face planes cut the other triangle. A supporting plane with one
    # support face contained in the shared feature certifies that case exactly.
    def cross(x, y):
        return (
            x[1] * y[2] - x[2] * y[1],
            x[2] * y[0] - x[0] * y[2],
            x[0] * y[1] - x[1] * y[0],
        )

    edge_vectors = [
        [
            tuple(points[face[(j + 1) % 3]][k] - points[face[j]][k] for k in range(3))
            for j in range(3)
        ]
        for face in (first, second)
    ]
    ea, eb = edge_vectors
    na, nb = planes[0][1], planes[1][1]
    axes = (
        [cross(x, y) for x in ea for y in eb]
        + [cross(e, na) for e in ea]
        + [cross(e, nb) for e in eb]
    )
    for axis in axes:
        if checkpoint:
            checkpoint()
        if not any(axis):
            continue
        projection = {i: sum(x * y for x, y in zip(p, axis)) for i, p in points.items()}
        for left, right in ((first, second), (second, first)):
            maximum = max(projection[i] for i in left)
            minimum = min(projection[i] for i in right)
            if maximum != minimum:
                continue
            left_support = {i for i in left if projection[i] == maximum}
            right_support = {i for i in right if projection[i] == minimum}
            if left_support <= shared or right_support <= shared:
                count("proved-open-interior-separation")
                count("proved-shared-support-separation")
                return True
    count("proof-declined")
    return False
