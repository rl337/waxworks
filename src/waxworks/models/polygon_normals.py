"""Deferred polygon-angle normals with explicit flat faces and sharp smooth fans."""

import json
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from hashlib import sha256

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.corner_normal_mesh import CornerNormalMesh
from waxworks.models.mesh_tessellation import _source_record
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon, _triangles


def _work(budget):
    from waxworks.models.mesh_modifiers import _work as work

    budget, _ = work(budget)
    budget = replace(
        budget,
        max_vertices=min(budget.max_vertices, 100_000),
        max_faces=min(budget.max_faces, 200_000),
        max_triangles=min(budget.max_triangles, 200_000),
    )
    return work(budget)


def _hash(record):
    return sha256(
        json.dumps(
            record, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b))


def _unit(v, message):
    length = math.hypot(*v)
    if not length or not math.isfinite(length):
        raise ValueError(message)
    return tuple(x / length for x in v)


def _face_data(face, vertices):
    # Translation and local scaling precede Newell summation, with no metric area cutoff.
    origin = vertices[face[0]]
    local = [_sub(vertices[i], origin) for i in face]
    scale = max(math.hypot(*p) for p in local)
    if not scale or not math.isfinite(scale):
        raise ValueError("Indeterminate polygon extent")
    local = [tuple(x / scale for x in p) for p in local]
    crosses = [_cross(p, local[(j + 1) % len(face)]) for j, p in enumerate(local)]
    total = tuple(math.fsum(n[k] for n in crosses) for k in range(3))
    magnitude = math.fsum(math.hypot(*n) for n in crosses)
    if math.hypot(*total) <= 1e-12 * magnitude:
        raise ValueError("Undefined or cancelling Newell polygon normal")
    normal = _unit(total, "Undefined polygon normal")
    angles = []
    for j, p in enumerate(local):
        a = _unit(_sub(local[(j + 1) % len(face)], p), "Undefined polygon edge")
        b = _unit(_sub(local[j - 1], p), "Undefined polygon edge")
        cross = _cross(a, b)
        # Qualify unsigned [0,pi] corner angles; reflex/ambiguous quads are unsupported.
        if _dot(cross, normal) <= 1e-12:
            raise ValueError("Concave, folded or ambiguous polygon corner")
        angles.append(math.atan2(math.hypot(*cross), _dot(a, b)))
    for j in range(1, len(face) - 1):
        n = _unit(
            _cross(_sub(local[j], local[0]), _sub(local[j + 1], local[0])),
            "Undefined delivery triangle",
        )
        if _dot(n, normal) <= 1e-12:
            raise ValueError("Delivery orientation incompatible with polygon normal")
    return normal, tuple(angles)


def _edges(source, checkpoint):
    edges = {}
    offset = 0
    for fi, face in enumerate(source.faces):
        if fi % 128 == 0:
            checkpoint()
        for j, a in enumerate(face):
            b = face[(j + 1) % len(face)]
            key = (min(a, b), max(a, b))
            row = edges.setdefault(key, [])
            row.append((fi, a, b, offset + j, offset + (j + 1) % len(face)))
            if len(row) > 2:
                raise ValueError("Normal fans reject edges with more than two faces")
        offset += len(face)
    return edges


def _flags(values, count):
    if type(values) is bool:
        return (values,) * count
    if (
        type(values) not in (list, tuple)
        or len(values) != count
        or any(type(v) is not bool for v in values)
    ):
        raise ValueError(
            "smooth_faces requires a bool or one explicit bool per polygon"
        )
    return tuple(values)


def _sharp(values, edges):
    if type(values) not in (list, tuple) or len(values) > len(edges):
        raise ValueError("Expected bounded explicit sharp edge pairs")
    selected = set()
    for pair in values:
        if (
            type(pair) not in (list, tuple)
            or len(pair) != 2
            or any(type(v) is not int for v in pair)
        ):
            raise ValueError("Sharp edges require two integer vertex IDs")
        edge = tuple(sorted(pair))
        if edge not in edges or edge in selected:
            raise ValueError("Unknown or duplicate sharp edge")
        selected.add(edge)
    return tuple(sorted(selected))


def _bounds(s, budget, checkpoint):
    triangles = sum(len(f) - 2 for f in s.faces)
    if (
        len(s.vertices) > budget.max_vertices
        or len(s.faces) > budget.max_faces
        or triangles > budget.max_triangles
    ):
        raise ValueError("Polygon normal geometry budget exceeded")
    incident = [0] * len(s.vertices)
    for fi, f in enumerate(s.faces):
        if fi % 128 == 0:
            checkpoint()
        for t in _triangles(f):
            for i in t:
                incident[i] += 1
    if (
        sum(len(ids.indices) for _, ids in s.vertex_sets)
        > budget.max_vertex_set_memberships
    ):
        raise ValueError("Polygon normal membership budget exceeded")
    expanded = 0
    for _, ids in s.vertex_sets:
        expanded += sum(incident[i] for i in ids.indices)
    if expanded > min(1_000_000, budget.max_vertex_set_memberships):
        raise ValueError("Expanded normal delivery memberships exceed budget")
    return triangles, expanded


@dataclass(frozen=True, init=False)
class PolygonNormals:
    """Captured deferred polygon-angle normal policy, independent of the renderer.

    Args:
        source: Plain PolygonMesh, metres/right-handed Z up. Preserve its cycles,
            coordinates and named sets; store no delivery mesh or corner normals.
        smooth_faces: Bool for every face, or an exact bool sequence in face order.
        sharp_edges: Existing undirected vertex-ID pairs, unique after sorting.
        budget: MeshTopologyBudget for bounded capture. Hard ceilings100k vertices,
            200k triangles/600k delivery corners and1M expanded memberships apply.

    Evaluation uses normalized Newell polygon normals and unsigned corner angles.
    Convex projected nonplanar quads are allowed with their existing v0 diagonal;
    normals describe the polygon, not each delivery triangle. Reflex, folded,
    ambiguous corners, nonmanifold edges and cancelling normals reject. Qualified
    strictly convex planar5..256corner n-gons retain existing input qualification.
    Open boundaries, disconnected vertex fans and winding seams are explicit.
    Face flags/edges belong only to this captured recipe, with no automatic
    transport through later topology edits or coupling to subdivision creases.

    evaluate(kernel=...) requires an explicit PolygonNormalKernel; actions inject
    it. ValueError rejects unsupported input/results, MeshTopologyStopped reports
    cooperative cancellation/deadline atomically. No geometry edits, extra IDs,
    automatic angle-sharpness, limit normals, files, cache or GPU claim. Legacy
    CornerNormalMesh.from_smooth_mesh remains area-weighted and unchanged.

    >>> from waxworks.models.primitives import Box
    >>> from waxworks.mesh import PythonPolygonNormalKernel
    >>> r = Box(size_m=(2, 2, 2)).control_mesh().normal_modifier(smooth_faces=False)
    >>> r.logical_vertex_count, r.logical_face_count, r.logical_triangle_count
    (8, 6, 12)
    >>> result = r.evaluate(kernel=PythonPolygonNormalKernel())
    >>> len(result.materialize().canonical_mesh().vertices)
    8
    """

    _source: object
    _smooth: tuple
    _sharp: tuple

    def __init__(self, source, *, smooth_faces=True, sharp_edges=(), budget=None):
        budget, checkpoint = _work(budget)
        s = _capture_polygon(source, checkpoint, budget)
        _bounds(s, budget, checkpoint)
        smooth = _flags(smooth_faces, len(s.faces))
        edges = _edges(s, checkpoint)
        sharp = _sharp(sharp_edges, edges)
        for fi, f in enumerate(s.faces):
            if fi % 128 == 0:
                checkpoint()
            _face_data(f, s.vertices)
        object.__setattr__(self, "_source", s)
        object.__setattr__(self, "_smooth", smooth)
        object.__setattr__(self, "_sharp", sharp)
        checkpoint()

    @property
    def logical_vertex_count(self):
        """Authored canonical vertex count, with no normal-driven duplication."""
        return len(self._source.vertices)

    @property
    def logical_face_count(self):
        """Authored polygon count, before delivery triangulation."""
        return len(self._source.faces)

    @property
    def logical_triangle_count(self):
        """Planned v0-fan delivery triangle count; allocate no triangle list."""
        return sum(len(f) - 2 for f in self._source.faces)

    @property
    def stored_vertex_count(self):
        """Stored source XYZ records; delivery copies are not retained at capture."""
        return len(self._source.vertices)

    def to_dict(self):
        """Return versioned captured geometry and explicit face/edge policy JSON."""
        return dict(
            schema="waxworks.polygon-normals/1",
            policy="newell-corner-angle-fans/1",
            source=_source_record(self._source),
            smooth_faces=list(self._smooth),
            sharp_edges=[list(e) for e in self._sharp],
        )

    @classmethod
    def from_dict(cls, record, *, budget=None):
        """Validate exact recipe schema/policy; no implicit loading/evaluation.

        Invalid arrays/unknown keys raise ValueError. Resource stops propagate;
        all source data is captured independently under the provided budget.
        """
        if type(record) is not dict or set(record) != {
            "schema",
            "policy",
            "source",
            "smooth_faces",
            "sharp_edges",
        }:
            raise ValueError("Expected captured polygon normal recipe")
        if (
            record["schema"] != "waxworks.polygon-normals/1"
            or record["policy"] != "newell-corner-angle-fans/1"
        ):
            raise ValueError("Unsupported polygon normal schema/policy")
        data = record["source"]
        if type(data) is not dict or set(data) != {
            "name",
            "role",
            "vertices",
            "faces",
            "vertex_sets",
        }:
            raise ValueError("Expected plain polygon source record")
        return cls(
            PolygonMesh(**data),
            smooth_faces=record["smooth_faces"],
            sharp_edges=record["sharp_edges"],
            budget=budget,
        )

    def evaluate(self, *, kernel, budget=None):
        """Evaluate and validate an injected kernel result under one shared deadline.

        Return independent PolygonNormalEvaluation; preserve exact canonical
        geometry/sets and validate unit normals, fan/corner/face lineage. A kernel
        cannot bypass these output guards. No partial output is returned on error.
        """
        if not isinstance(kernel, PolygonNormalKernel):
            raise ValueError("Expected PolygonNormalKernel")
        budget, checkpoint = _work(budget)
        _bounds(self._source, budget, checkpoint)
        result = kernel.evaluate(self, budget=budget, checkpoint=checkpoint)
        try:
            _validate_result(self, result, budget, checkpoint)
        except (TypeError, AttributeError, IndexError, KeyError, OverflowError) as exc:
            raise ValueError("Malformed polygon normal kernel result") from exc
        checkpoint()
        return result


class PolygonNormalKernel(ABC):
    """Constructor-injected bounded polygon-normal computation boundary.

    Implement evaluate with a captured PolygonNormals, count budget and shared
    checkpoint callable. Return PolygonNormalEvaluation. The public recipe/action
    separately validates geometry, normal and lineage preservation. No fallback.
    """

    @abstractmethod
    def evaluate(self, recipe, *, budget, checkpoint):
        """Compute a complete result, calling checkpoint periodically; no mutation."""
        raise NotImplementedError


@dataclass(frozen=True, init=False)
class PolygonNormalEvaluation:
    """Immutable explicit corner shading and authored polygon/fan correspondence.

    Produced by a qualified PolygonNormalKernel; returned after independent
    recipe/action guards. materialize creates a fresh CornerNormalMesh. Geometry
    hash excludes policy; policy hash excludes geometry; source hash binds both.
    face_sources maps triangles, corner_sources maps delivery corners to (face,
    local corner), corner_fans maps them to deterministic vertex-local fan IDs.
    No generated canonical vertices or inherited memberships are introduced.
    """

    _shaded: CornerNormalMesh
    face_sources: tuple
    corner_sources: tuple
    corner_fans: tuple
    face_normals: tuple
    geometry_sha256: str
    policy_sha256: str
    source_sha256: str
    winding_seams: tuple

    def materialize(self):
        """Allocate independent metric canonical Mesh plus explicit corner normals."""
        return CornerNormalMesh(
            self._shaded.canonical_mesh(), self._shaded.corner_normals
        )

    def to_dict(self):
        """Return fresh shaded delivery, lineage, identity and winding seam reports."""
        return dict(
            schema="waxworks.polygon-normal-result/1",
            mesh=self._shaded.to_dict(),
            face_sources=list(self.face_sources),
            corner_sources=[list(c) for c in self.corner_sources],
            corner_fans=list(self.corner_fans),
            face_normals=[list(n) for n in self.face_normals],
            geometry_sha256=self.geometry_sha256,
            policy_sha256=self.policy_sha256,
            source_sha256=self.source_sha256,
            winding_seams=[list(e) for e in self.winding_seams],
        )


def _identities(recipe):
    record = recipe.to_dict()
    geometry = _hash(record.pop("source"))
    return geometry, _hash(record), _hash(recipe.to_dict())


class PythonPolygonNormalKernel(PolygonNormalKernel):
    """Standard-library CPU Newell/corner-angle fan reference implementation.

    Flat faces isolate each authored corner. Smooth corners connect only through
    consistently wound, two-face, unmarked edges joining two smooth polygons.
    Boundaries, flat faces and explicit sharp edges terminate connections. A
    single sharp edge in a cyclic fan can leave another connecting path (dart).
    Winding seams are reported, not repaired. Undefined/cancelling weighted sums
    reject at1e-12relative to accumulated angles. No world-space area cutoff,
    automatic threshold, geometry displacement, files or GPU work.
    """

    def evaluate(self, recipe, *, budget, checkpoint):
        """Compute bounded shading; caller validates counts, geometry and lineage."""
        if type(recipe) is not PolygonNormals:
            raise ValueError("Expected captured PolygonNormals")
        s = recipe._source
        _bounds(s, budget, checkpoint)
        edges = _edges(s, checkpoint)
        face_normals, weights, owners, vertices, offsets = [], [], [], [], []
        for fi, face in enumerate(s.faces):
            if fi % 128 == 0:
                checkpoint()
            offsets.append(len(weights))
            n, angles = _face_data(face, s.vertices)
            face_normals.append(n)
            weights.extend(angles)
            owners.extend([fi] * len(face))
            vertices.extend(face)
        adjacent = [[] for _ in weights]
        seams = []
        sharp = set(recipe._sharp)
        for ei, (edge, row) in enumerate(edges.items()):
            if ei % 128 == 0:
                checkpoint()
            if len(row) != 2:
                continue
            a, b = row
            if a[1:3] != b[2:0:-1]:
                seams.append(edge)
                continue
            if edge in sharp or not (recipe._smooth[a[0]] and recipe._smooth[b[0]]):
                continue
            for i, j in ((a[3], b[4]), (a[4], b[3])):
                adjacent[i].append(j)
                adjacent[j].append(i)
        fan_ids = [-1] * len(weights)
        corner_normals = [None] * len(weights)
        fan = 0
        for start in range(len(weights)):
            if start % 128 == 0:
                checkpoint()
            if fan_ids[start] != -1:
                continue
            pending, component = [start], []
            fan_ids[start] = fan
            while pending:
                i = pending.pop()
                component.append(i)
                if len(component) % 128 == 0:
                    checkpoint()
                for j in adjacent[i]:
                    if fan_ids[j] == -1:
                        fan_ids[j] = fan
                        pending.append(j)
            component.sort()
            if len(component) == 1:
                normal = face_normals[owners[start]]
            else:
                vector = tuple(
                    math.fsum(
                        weights[i] * face_normals[owners[i]][k] for i in component
                    )
                    for k in range(3)
                )
                total = math.fsum(weights[i] for i in component)
                if math.hypot(*vector) <= 1e-12 * total:
                    raise ValueError(
                        f"Undefined cancelling normal at vertex {vertices[start]}, fan {fan}"
                    )
                normal = _unit(vector, "Undefined fan normal")
            for i in component:
                corner_normals[i] = normal
            fan += 1
        triangles, normals, face_sources, corner_sources, corner_fans = (
            [],
            [],
            [],
            [],
            [],
        )
        for fi, face in enumerate(s.faces):
            if fi % 128 == 0:
                checkpoint()
            for j in range(1, len(face) - 1):
                triangles.append((face[0], face[j], face[j + 1]))
                face_sources.append(fi)
                for k in (0, j, j + 1):
                    ci = offsets[fi] + k
                    normals.append(corner_normals[ci])
                    corner_sources.append((fi, k))
                    corner_fans.append(fan_ids[ci])
        shaded = CornerNormalMesh(
            Mesh(s.name, s.role, list(s.vertices), triangles, dict(s.vertex_sets)),
            normals,
        )
        identities = _identities(recipe)
        result = object.__new__(PolygonNormalEvaluation)
        for key, value in dict(
            _shaded=shaded,
            face_sources=tuple(face_sources),
            corner_sources=tuple(corner_sources),
            corner_fans=tuple(corner_fans),
            face_normals=tuple(face_normals),
            geometry_sha256=identities[0],
            policy_sha256=identities[1],
            source_sha256=identities[2],
            winding_seams=tuple(sorted(seams)),
        ).items():
            object.__setattr__(result, key, value)
        checkpoint()
        return result


def _expected_policy(recipe, checkpoint):
    """Validate kernel semantics using union-find over independently built corners."""
    s = recipe._source
    offsets, face_normals, weights, owners = [], [], [], []
    for fi, face in enumerate(s.faces):
        if fi % 128 == 0:
            checkpoint()
        offsets.append(len(weights))
        normal, angles = _face_data(face, s.vertices)
        face_normals.append(normal)
        weights.extend(angles)
        owners.extend([fi] * len(face))
    parent = list(range(len(weights)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    sharp = set(recipe._sharp)
    edges = _edges(s, checkpoint)
    for ei, (edge, entries) in enumerate(edges.items()):
        if ei % 128 == 0:
            checkpoint()
        if len(entries) != 2 or edge in sharp:
            continue
        a, b = entries
        if not (recipe._smooth[a[0]] and recipe._smooth[b[0]]) or a[1:3] != b[2:0:-1]:
            continue
        # Connect matching canonical endpoints, independently of kernel traversal.
        for vertex in edge:
            ia = a[3] if a[1] == vertex else a[4]
            ib = b[3] if b[1] == vertex else b[4]
            ra, rb = root(ia), root(ib)
            parent[max(ra, rb)] = min(ra, rb)
    groups = {}
    for i in range(len(parent)):
        if i % 256 == 0:
            checkpoint()
        groups.setdefault(root(i), []).append(i)
    fans = [-1] * len(parent)
    normals = []
    for fan, component in enumerate(groups.values()):
        if fan % 128 == 0:
            checkpoint()
        for i in component:
            fans[i] = fan
        if len(component) == 1:
            normal = face_normals[owners[component[0]]]
        else:
            total = math.fsum(weights[i] for i in component)
            vector = tuple(
                math.fsum(weights[i] * face_normals[owners[i]][k] for i in component)
                for k in range(3)
            )
            if math.hypot(*vector) <= 1e-12 * total:
                raise ValueError("Undefined cancelling normal in output qualification")
            normal = _unit(vector, "Undefined qualified fan normal")
        normals.append(normal)
    return offsets, face_normals, fans, normals


def _validate_result(recipe, result, budget, checkpoint):
    if (
        type(result) is not PolygonNormalEvaluation
        or type(result._shaded) is not CornerNormalMesh
    ):
        raise ValueError("Kernel must return PolygonNormalEvaluation")
    s = recipe._source
    mesh = result._shaded.canonical_mesh()
    if (
        mesh.name != s.name
        or mesh.role != s.role
        or tuple(mesh.vertices) != s.vertices
        or mesh.vertex_sets != dict(s.vertex_sets)
    ):
        raise ValueError("Normal kernel changed canonical geometry or named sets")
    count, _ = _bounds(s, budget, checkpoint)
    if (
        len(mesh.triangles) != count
        or len(result.face_sources) != count
        or len(result.corner_sources) != count * 3
        or len(result.corner_fans) != count * 3
        or len(result._shaded.corner_normals) != count * 3
        or len(result.face_normals) != len(s.faces)
    ):
        raise ValueError("Normal kernel returned invalid delivery/lineage counts")
    if (
        result.geometry_sha256,
        result.policy_sha256,
        result.source_sha256,
    ) != _identities(recipe):
        raise ValueError("Normal kernel source/policy identity mismatch")
    offsets, expected_faces, expected_fans, expected_normals = _expected_policy(
        recipe, checkpoint
    )
    corners = sum(len(f) for f in s.faces)
    ti = 0
    seen_fans, seen_corners = {}, {}
    for fi, face in enumerate(s.faces):
        if fi % 128 == 0:
            checkpoint()
        fn = result.face_normals[fi]
        if (
            len(fn) != 3
            or not all(math.isfinite(x) for x in fn)
            or abs(math.hypot(*fn) - 1) > 1e-6
        ):
            raise ValueError("Normal kernel returned invalid polygon normals")
        if max(abs(x - y) for x, y in zip(fn, expected_faces[fi])) > 1e-6:
            raise ValueError("Normal kernel polygon normal violates policy")
        for j in range(1, len(face) - 1):
            if (
                tuple(mesh.triangles[ti]) != (face[0], face[j], face[j + 1])
                or type(result.face_sources[ti]) is not int
                or result.face_sources[ti] != fi
            ):
                raise ValueError(
                    "Normal kernel changed delivery topology or face lineage"
                )
            for local, vertex in zip((0, j, j + 1), mesh.triangles[ti]):
                ci = 3 * ti + (0 if local == 0 else 1 if local == j else 2)
                if (
                    type(result.corner_sources[ci]) is not tuple
                    or any(type(v) is not int for v in result.corner_sources[ci])
                    or result.corner_sources[ci] != (fi, local)
                ):
                    raise ValueError("Normal kernel changed source corner lineage")
                fan = result.corner_fans[ci]
                n = result._shaded.corner_normals[ci]
                if (
                    type(fan) is not int
                    or not 0 <= fan < corners
                    or len(n) != 3
                    or not all(math.isfinite(x) for x in n)
                    or abs(math.hypot(*n) - 1) > 1e-6
                ):
                    raise ValueError("Normal kernel returned invalid fan/normal")
                expected_fan = expected_fans[offsets[fi] + local]
                if fan != expected_fan:
                    raise ValueError(
                        "Normal kernel smoothing partition violates face/edge policy"
                    )
                if (
                    max(abs(x - y) for x, y in zip(n, expected_normals[expected_fan]))
                    > 1e-6
                ):
                    raise ValueError(
                        "Normal kernel fan normal violates polygon-angle policy"
                    )
                if fan in seen_fans:
                    v, old = seen_fans[fan]
                    if v != vertex or max(abs(x - y) for x, y in zip(old, n)) > 1e-6:
                        raise ValueError(
                            "Normal kernel fan has inconsistent vertex/normal"
                        )
                seen_fans[fan] = (vertex, n)
                if (fi, local) in seen_corners and seen_corners[fi, local] != fan:
                    raise ValueError(
                        "Normal kernel split one authored corner during tessellation"
                    )
                seen_corners[fi, local] = fan
            ti += 1
    if set(seen_fans) != set(range(len(seen_fans))):
        raise ValueError("Normal kernel fan IDs must be contiguous")
    edges = _edges(s, checkpoint)
    seams = tuple(
        sorted(
            edge
            for edge, row in edges.items()
            if len(row) == 2 and row[0][1:3] != row[1][2:0:-1]
        )
    )
    if result.winding_seams != seams:
        raise ValueError("Normal kernel winding seam report mismatch")
    checkpoint()
