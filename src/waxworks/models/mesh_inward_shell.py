"""Captured direction-driven inward shells over a single open polygon disk."""

import math
from collections import defaultdict
from dataclasses import dataclass

from waxworks.models.mesh_modifiers import _work
from waxworks.models.mesh_selection import _updated_sets
from waxworks.models.mesh_transform import _vector
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon, _reject_ngons


def _disk(source, check):
    edges = defaultdict(list)
    links = [defaultdict(set) for _ in source.vertices]
    for i, f in enumerate(source.faces):
        if i % 128 == 0:
            check()
        for a, b, c in zip(f, f[1:] + f[:1], f[-1:] + f[:-1]):
            edges[tuple(sorted((a, b)))].append((a, b))
            links[a][b].add(c)
            links[a][c].add(b)
    boundary = []
    for i, entries in enumerate(edges.values()):
        if i % 128 == 0:
            check()
        if len(entries) == 1:
            boundary.append(entries[0])
        elif len(entries) != 2 or entries[0] != entries[1][::-1]:
            raise ValueError("Shell requires consistent manifold edge incidence")
    if not boundary:
        raise ValueError("Shell requires one open boundary")
    outgoing = {a: b for a, b in boundary}
    incoming = {b: a for a, b in boundary}
    if (
        len(outgoing) != len(boundary)
        or len(incoming) != len(boundary)
        or set(outgoing) != set(incoming)
    ):
        raise ValueError("Shell requires a simple boundary loop")
    start = min(outgoing)
    current = start
    seen = set()
    while current not in seen:
        check()
        seen.add(current)
        current = outgoing[current]
    if current != start or len(seen) != len(boundary):
        raise ValueError("Multiple shell boundaries unsupported")
    for i, link in enumerate(links):
        if i % 128 == 0:
            check()
        if not link:
            raise ValueError("Shell requires used vertices")
        degrees = [len(v) for v in link.values()]
        ends = sum(d == 1 for d in degrees)
        if any(d not in (1, 2) for d in degrees) or ends != (2 if i in seen else 0):
            raise ValueError("Nonmanifold shell vertex link")
        reached = set()
        pending = [next(iter(link))]
        visits = 0
        while pending:
            visits += 1
            if visits % 128 == 0:
                check()
            k = pending.pop()
            if k not in reached:
                reached.add(k)
                pending.extend(link[k] - reached)
        if len(reached) != len(link):
            raise ValueError("Disconnected shell vertex link")
    if len(source.vertices) - len(edges) + len(source.faces) != 1:
        raise ValueError("Shell requires a connected disk")
    # A disk plus a disjoint closed sphere can share Euler1; check all face edges.
    graph = defaultdict(set)
    for ei, (a, b) in enumerate(edges):
        if ei % 128 == 0:
            check()
        graph[a].add(b)
        graph[b].add(a)
    reached = set()
    pending = [0]
    visits = 0
    while pending:
        visits += 1
        if visits % 128 == 0:
            check()
        i = pending.pop()
        if i not in reached:
            reached.add(i)
            pending.extend(graph[i] - reached)
    if len(reached) != len(source.vertices):
        raise ValueError("Disconnected shell surface")
    return tuple(boundary)


@dataclass(frozen=True, init=False)
class InwardShell:
    """Deferred fixed-outer shell with supplied outward offset directions.

    Args:
        source: Consistently oriented triangle/quad PolygonMesh disk, one simple
            boundary and no unused vertices; metres, right-handed Z up.
        thickness_m: Positive finite displacement length in metres.
        directions: One finite unit outward vector per canonical vertex. Each
            must have positive dot product with every incident delivery facet.
            These are supplied directions, not automatically estimated normals.
        vertex_set_name: Optional capture of appended inner IDs only.
        membership: add unions or remove subtracts the explicit capture.
        budget: MeshTopologyBudget for capture, logical counts and metadata.

    Outer positions/IDs/sets remain exact. Inner IDs are n+i, faces reverse and
    directed boundary edges close with quads. Materialization validates the closed
    solid with the surface extra's static intersection predicate. ValueError
    rejects malformed/unsupported or unqualified geometry; MeshTopologyStopped
    reports cooperative deadline/cancellation. No partial output or source edits.
    No files, renderer, GPU, auto normals, even-thickness correction, arbitrary
    Solidify parity or shortest-distance thickness guarantee. Caller must assess
    collisions with other objects separately. Not serialized as a modifier graph.

    >>> from waxworks.mesh import PolygonMesh, InwardShell
    >>> p = PolygonMesh('panel','test',[(0,0,0),(1,0,0),(0,1,0)],[(0,1,2)])
    >>> shell = InwardShell(p, thickness_m=.1, directions=[(0,0,1)]*3)
    >>> shell.stored_vertex_count, shell.logical_vertex_count
    (3, 6)
    >>> shell.materialize().vertices[3]
    (0.0, 0.0, -0.1)
    """

    _source: object
    _directions: tuple
    _thickness: float
    _boundary: tuple
    _sets: tuple

    def __init__(
        self,
        source,
        *,
        thickness_m,
        directions,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        budget, check = _work(budget)
        s = _capture_polygon(source, check, budget)
        _reject_ngons(s, "Inward shell")
        boundary = _disk(s, check)
        if (
            isinstance(thickness_m, bool)
            or not isinstance(thickness_m, (int, float))
            or not math.isfinite(thickness_m)
            or thickness_m <= 0
        ):
            raise ValueError("Positive finite shell thickness required")
        if type(directions) not in (list, tuple) or len(directions) != len(s.vertices):
            raise ValueError("One unit offset direction per vertex required")
        field = []
        for i, d in enumerate(directions):
            if i % 128 == 0:
                check()
            d = _vector(d, "offset direction")
            length = math.sqrt(sum(x * x for x in d))
            if not math.isfinite(length) or abs(length - 1) > 1e-9:
                raise ValueError("Offset directions must be unit vectors")
            field.append(tuple(x / length for x in d))
        for i, f in enumerate(s.faces):
            if i % 128 == 0:
                check()
            for j in range(1, len(f) - 1):
                a, b, c = (s.vertices[k] for k in (f[0], f[j], f[j + 1]))
                u = [b[k] - a[k] for k in range(3)]
                v = [c[k] - a[k] for k in range(3)]
                normal = (
                    u[1] * v[2] - u[2] * v[1],
                    u[2] * v[0] - u[0] * v[2],
                    u[0] * v[1] - u[1] * v[0],
                )
                length = math.sqrt(sum(x * x for x in normal))
                for k in (f[0], f[j], f[j + 1]):
                    if sum(x * y for x, y in zip(normal, field[k])) <= length * 1e-12:
                        raise ValueError(
                            "Offset direction must face outward from incident facets"
                        )
        n = len(s.vertices)
        faces = 2 * len(s.faces) + len(boundary)
        triangles = 2 * sum(len(f) - 2 for f in s.faces) + 2 * len(boundary)
        if (
            2 * n > budget.max_vertices
            or faces > budget.max_faces
            or triangles > budget.max_triangles
        ):
            raise ValueError("Shell output exceeds topology budget")
        sets = _updated_sets(
            s.vertex_sets,
            tuple(range(n, 2 * n)),
            2 * n,
            vertex_set_name,
            membership,
            budget.max_vertex_set_memberships,
            check,
        )
        object.__setattr__(self, "_source", s)
        object.__setattr__(self, "_directions", tuple(field))
        object.__setattr__(self, "_thickness", float(thickness_m))
        object.__setattr__(self, "_boundary", boundary)
        object.__setattr__(self, "_sets", sets)

    @property
    def stored_vertex_count(self):
        """Number of retained outer XYZ records; inner coordinates are deferred."""
        return len(self._source.vertices)

    @property
    def logical_vertex_count(self):
        """Eventual canonical vertex count, twice the source count."""
        return 2 * self.stored_vertex_count

    @property
    def logical_face_count(self):
        """Eventual polygon count: outer plus inner plus boundary quads."""
        return 2 * len(self._source.faces) + len(self._boundary)

    def materialize(self, *, budget=None):
        """Allocate and statically validate a fresh independent closed PolygonMesh.

        Budget covers generation and solid qualification using the installed
        surface extra. Outer IDs are0..n−1, matching inner IDs n..2n−1. Error/stops
        return no partial result. Static validity is not a continuous certificate.
        """
        budget, check = _work(budget)
        s = self._source
        n = len(s.vertices)
        if (
            self.logical_vertex_count > budget.max_vertices
            or self.logical_face_count > budget.max_faces
            or 2 * sum(len(f) - 2 for f in s.faces) + 2 * len(self._boundary)
            > budget.max_triangles
        ):
            raise ValueError("Shell output exceeds topology budget")
        _updated_sets(
            self._sets,
            None,
            2 * n,
            None,
            "add",
            budget.max_vertex_set_memberships,
            check,
        )
        points = list(s.vertices)
        for i, (p, d) in enumerate(zip(s.vertices, self._directions)):
            if i % 128 == 0:
                check()
            inner = tuple(x - self._thickness * y for x, y in zip(p, d))
            if not all(math.isfinite(x) for x in inner):
                raise ValueError("Nonfinite inner shell coordinates")
            points.append(inner)
        faces = list(s.faces)
        for i, f in enumerate(s.faces):
            if i % 128 == 0:
                check()
            faces.append(tuple(n + k for k in reversed(f)))
        for i, (a, b) in enumerate(self._boundary):
            if i % 128 == 0:
                check()
            faces.append((b, a, n + a, n + b))
        result = PolygonMesh(s.name, s.role, points, faces, dict(self._sets))
        _capture_polygon(result, check, budget)
        from waxworks.models.mesh_union_validation import validate_solid

        validate_solid(result, single_shell=True, checkpoint=check, budget=budget)
        check()
        return result
