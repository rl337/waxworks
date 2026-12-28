"""Captured sparse cages and bounded finite Catmull–Clark evaluation, CPU reference."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from time import perf_counter

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_modifiers import _work
from waxworks.models.mesh_selection import VertexIndices, _updated_sets
from waxworks.models.mesh_transform import _finite_number
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon


def _edge(a, b):
    return (a, b) if a < b else (b, a)


def _topology(faces, count, checkpoint):
    edges, incident, neighbors = (
        {},
        [[] for _ in range(count)],
        [set() for _ in range(count)],
    )
    links = [defaultdict(set) for _ in range(count)]
    for fi, face in enumerate(faces):
        if fi % 128 == 0:
            checkpoint()
        for j, a in enumerate(face):
            b, previous = face[(j + 1) % len(face)], face[j - 1]
            entries = edges.setdefault(_edge(a, b), [])
            entries.append((fi, a, b))
            if len(entries) > 2:
                raise ValueError("Nonmanifold subdivision edge")
            incident[a].append(fi)
            neighbors[a].add(b)
            neighbors[b].add(a)
            links[a][previous].add(b)
            links[a][b].add(previous)
    for ei, entries in enumerate(edges.values()):
        if ei % 128 == 0:
            checkpoint()
        if len(entries) != 2 or entries[0][1:] != entries[1][1:][::-1]:
            raise ValueError("Subdivision requires closed consistently oriented cages")
    for i, link in enumerate(links):
        if i % 128 == 0:
            checkpoint()
        if not link or any(len(v) != 2 for v in link.values()):
            raise ValueError("Subdivision requires used vertices with manifold links")
        pending, seen = [next(iter(link))], set()
        while pending:
            vertex = pending.pop()
            if vertex not in seen:
                seen.add(vertex)
                pending.extend(link[vertex] - seen)
        if len(seen) != len(link):
            raise ValueError("Disconnected subdivision vertex link")
    return edges, incident, neighbors


def _creases(values, edges):
    result = set()
    if type(values) not in (list, tuple) or len(values) > len(edges):
        raise ValueError("Expected bounded explicit sharp edge pairs")
    try:
        for value in values:
            if len(value) != 2 or any(type(v) is not int for v in value):
                raise ValueError("Sharp edges require two integer cage indices")
            key = _edge(*value)
            if key not in edges or key in result:
                raise ValueError("Unknown or duplicate sharp edge")
            result.add(key)
    except (TypeError, IndexError) as exc:
        raise ValueError("Expected explicit infinite-sharp edge pairs") from exc
    return tuple(sorted(result))


def _counts(vertices, edges, faces, corners, levels, budget):
    triangles = corners - 2 * faces
    for _ in range(levels):
        vertices, faces, edges = vertices + edges + faces, 2 * edges, 4 * edges
        triangles = 2 * faces
        if (
            vertices > budget.max_vertices
            or faces > budget.max_faces
            or triangles > budget.max_triangles
        ):
            raise ValueError("Subdivision output exceeds topology budget")
    return vertices, faces, triangles


@dataclass(frozen=True, init=False)
class SubdivisionSurface:
    """Immutable finite Catmull–Clark recipe; metres, right-handed Z up.

    Args:
        cage: Plain closed PolygonMesh of triangles/quads, captured independently.
        levels: Integer0..6 uniform refinement steps; default2. No limit snapping.
        sharp_edges: Explicit edge-index pairs with infinite sharpness. Fractional
            sharpness, open boundaries and richer attributes are unsupported.
        vertex_set_name: Optional destination capturing generated evaluated IDs.
        membership: add unions; remove subtracts. Source IDs survive with updated
            positions; new points inherit no sets automatically.
        budget: Optional MeshTopologyBudget for complete capture/planning.

    Direct evaluate() uses the documented CPU reference. Application actions use
    a constructor-injected SubdivisionKernel instead. No hidden cache, files,
    GPU, renderer or source mutation. Intermediate/current and new geometry each
    obey the caller's topology ceilings; both may coexist during refinement.
    ValueError rejects malformed/unsupported input; MeshTopologyStopped reports
    cooperative deadline/cancellation. This defines finite refined cage geometry,
    not direct limit samples or adaptive tessellation.

    >>> from waxworks.models import SubdivisionBox
    >>> surface = SubdivisionBox().subdivision_modifier(levels=2)
    >>> surface.control_vertex_count, surface.logical_vertex_count
    (8, 98)
    >>> len(surface.evaluate().materialize().vertices)
    98
    """

    _source: object
    _sharp: tuple
    _levels: int
    _sets: tuple
    _count: int
    _face_count: int
    _triangles: int

    def __init__(
        self,
        cage,
        *,
        levels=2,
        sharp_edges=(),
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        budget, checkpoint = _work(budget)
        if type(levels) is not int or not 0 <= levels <= 6:
            raise ValueError("Subdivision levels must be an integer0..6")
        source = _capture_polygon(cage, checkpoint, budget)
        from waxworks.models.polygon_mesh import _reject_ngons
        _reject_ngons(source, "Subdivision")
        edges, _, _ = _topology(source.faces, len(source.vertices), checkpoint)
        sharp = _creases(sharp_edges, edges)
        count, faces, triangles = _counts(
            len(source.vertices),
            len(edges),
            len(source.faces),
            sum(map(len, source.faces)),
            levels,
            budget,
        )
        generated = None
        if vertex_set_name is not None:
            if count - len(source.vertices) > budget.max_vertex_set_memberships:
                raise ValueError("Generated subdivision membership budget exceeded")
            generated = tuple(range(len(source.vertices), count))
        sets = _updated_sets(
            source.vertex_sets,
            generated,
            count,
            vertex_set_name,
            membership,
            budget.max_vertex_set_memberships,
            checkpoint,
        )
        for key, value in dict(
            _source=source,
            _sharp=sharp,
            _levels=levels,
            _sets=sets,
            _count=count,
            _face_count=faces,
            _triangles=triangles,
        ).items():
            object.__setattr__(self, key, value)
        checkpoint()

    @property
    def control_vertex_count(self) -> int:
        """Number of retained cage XYZ records, with no refined allocation."""
        return len(self._source.vertices)

    @property
    def stored_vertex_count(self) -> int:
        """Stored control XYZ count, not total memory or evaluated samples."""
        return self.control_vertex_count

    @property
    def logical_vertex_count(self) -> int:
        """Exact canonical vertex count after the requested finite refinement."""
        return self._count

    @property
    def logical_face_count(self) -> int:
        """Exact evaluated polygon count; triangle/quad source at level0."""
        return self._face_count

    @property
    def logical_triangle_count(self) -> int:
        """Exact delivery triangle count, independent of normal vertex splits."""
        return self._triangles

    @property
    def levels(self) -> int:
        """Requested finite refinement steps."""
        return self._levels

    def logical_vertex_set_names(self) -> tuple[str, ...]:
        """Return sorted names in the evaluated logical ID domain, without XYZ."""
        return tuple(name for name, _ in self._sets)

    def logical_vertex_set(self, name: str) -> VertexIndices:
        """Return immutable logical membership; ValueError for an unknown name."""
        try:
            return dict(self._sets)[name]
        except (KeyError, TypeError) as exc:
            raise ValueError("Unknown logical vertex set") from exc

    def control_mesh(self) -> PolygonMesh:
        """Return a fresh editable copy of the captured sparse source cage."""
        s = self._source
        return PolygonMesh(
            s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
        )

    def evaluate(self, *, budget=None) -> SubdivisionEvaluation:
        """Evaluate with the CPU reference; use actions for an injected kernel."""
        return PythonSubdivisionKernel().evaluate(self, budget=budget)

    def materialize(self, *, budget=None) -> PolygonMesh:
        """Explicitly allocate finite canonical PolygonMesh geometry; creases stay in recipe/evaluation."""
        return self.evaluate(budget=budget).materialize()

    def triangulated(self, *, budget=None) -> Mesh:
        """Return fresh render Mesh with crease-normal vertex splits, not canonical IDs."""
        return self.evaluate(budget=budget).triangulated(budget=budget)

    def to_dict(self):
        """Serialize only captured cage, levels, sharp edges and logical groups; no kernel/cache."""
        return dict(
            kind="waxworks.subdivision/1",
            cage=self.control_mesh().to_dict(),
            levels=self._levels,
            sharp_edges=[list(e) for e in self._sharp],
            vertex_sets={n: list(v.indices) for n, v in self._sets},
        )

    @classmethod
    def from_dict(cls, record, *, budget=None):
        """Validate a versioned closed recipe; reject unknown fields or richer metadata."""
        if (
            type(record) is not dict
            or set(record) != {"kind", "cage", "levels", "sharp_edges", "vertex_sets"}
            or record["kind"] != "waxworks.subdivision/1"
        ):
            raise ValueError("Invalid subdivision recipe")
        cage = record["cage"]
        if type(cage) is not dict or set(cage) - {
            "name",
            "role",
            "vertices",
            "faces",
            "vertex_sets",
        }:
            raise ValueError("Unsupported subdivision cage fields")
        budget, checkpoint = _work(budget)
        if not {"name", "role", "vertices", "faces"} <= set(cage):
            raise ValueError("Missing subdivision cage fields")
        result = cls(
            PolygonMesh(**cage),
            levels=record["levels"],
            sharp_edges=record["sharp_edges"],
            budget=budget,
        )
        from waxworks.models.mesh_selection import _capture_sets

        sets = _capture_sets(
            record["vertex_sets"],
            result.logical_vertex_count,
            budget.max_vertex_set_memberships,
            checkpoint,
            normalize=True,
        )
        # Logical groups are explicit codec metadata, independently validated.
        object.__setattr__(result, "_sets", sets)
        checkpoint()
        return result


class SubdivisionKernel(ABC):
    """Injected finite subdivision execution boundary, independent of renderer selection."""

    @abstractmethod
    def evaluate(self, surface: SubdivisionSurface, *, budget=None):
        """Evaluate a captured recipe or raise; return a qualified SubdivisionEvaluation."""
        raise NotImplementedError


def _mean(rows):
    return tuple(sum(p[k] for p in rows) / len(rows) for k in range(3))


def _refine(points, faces, sharp, checkpoint):
    edges, incident, neighbors = _topology(faces, len(points), checkpoint)
    keys = sorted(edges)
    edge_ids = {e: len(points) + i for i, e in enumerate(keys)}
    face_ids = [len(points) + len(keys) + i for i in range(len(faces))]
    fp = []
    for fi, f in enumerate(faces):
        if fi % 128 == 0:
            checkpoint()
        fp.append(_mean([points[i] for i in f]))
    sharp = set(sharp)
    sharp_neighbors = defaultdict(list)
    for a, b in sorted(sharp):
        sharp_neighbors[a].append(b)
        sharp_neighbors[b].append(a)
    new = []
    for i, p in enumerate(points):
        if i % 128 == 0:
            checkpoint()
        ns = sharp_neighbors[i]
        if len(ns) >= 3:
            q = p
        elif len(ns) == 2:
            q = tuple(
                (6 * p[k] + points[ns[0]][k] + points[ns[1]][k]) / 8 for k in range(3)
            )
        else:  # zero sharp edges or a one-edge dart: ordinary smooth vertex mask
            n = len(neighbors[i])
            f = _mean([fp[j] for j in incident[i]])
            e = _mean([_mean((p, points[j])) for j in sorted(neighbors[i])])
            q = tuple((f[k] + 2 * e[k] + (n - 3) * p[k]) / n for k in range(3))
        new.append(q)
    for j, key in enumerate(keys):
        if j % 128 == 0:
            checkpoint()
        a, b = key
        new.append(
            _mean((points[a], points[b]))
            if key in sharp
            else _mean(
                (points[a], points[b], fp[edges[key][0][0]], fp[edges[key][1][0]])
            )
        )
    new.extend(fp)
    refined = []
    for fi, f in enumerate(faces):
        if fi % 128 == 0:
            checkpoint()
        for j, a in enumerate(f):
            refined.append(
                (
                    a,
                    edge_ids[_edge(a, f[(j + 1) % len(f)])],
                    face_ids[fi],
                    edge_ids[_edge(f[j - 1], a)],
                )
            )
    child = []
    for a, b in sorted(sharp):
        mid = edge_ids[(a, b)]
        child.extend((_edge(a, mid), _edge(mid, b)))
    return new, refined, tuple(sorted(child))


class PythonSubdivisionKernel(SubdivisionKernel):
    """Deterministic binary64 CPU Catmull–Clark reference; finite levels only."""

    def evaluate(self, surface, *, budget=None):
        """Evaluate bounded closed cages with smooth/dart/crease/corner masks.

        Input snapshots remain unchanged. Old IDs precede sorted edge points and
        face points on each level; all new faces are quads. No repair, limit snap,
        adaptive allocation, GPU or normal/paint interpolation is hidden here.
        """
        if type(surface) is not SubdivisionSurface:
            raise ValueError("Expected a captured SubdivisionSurface")
        start = perf_counter()
        budget, checkpoint = _work(budget)
        source = _capture_polygon(surface.control_mesh(), checkpoint, budget)
        edges, _, _ = _topology(source.faces, len(source.vertices), checkpoint)
        _counts(
            len(source.vertices),
            len(edges),
            len(source.faces),
            sum(map(len, source.faces)),
            surface.levels,
            budget,
        )
        if (
            sum(len(v.indices) for _, v in surface._sets)
            > budget.max_vertex_set_memberships
        ):
            raise ValueError("Subdivision result membership budget exceeded")
        points, faces, sharp = list(source.vertices), list(source.faces), surface._sharp
        for _ in range(surface.levels):
            checkpoint()
            points, faces, sharp = _refine(points, faces, sharp, checkpoint)
        result = PolygonMesh(
            source.name, source.role, points, faces, dict(surface._sets)
        )
        snapshot = _capture_polygon(result, checkpoint, budget)
        _topology(snapshot.faces, len(snapshot.vertices), checkpoint)
        checkpoint()
        return SubdivisionEvaluation(
            snapshot,
            sharp,
            surface.control_vertex_count,
            surface.levels,
            perf_counter() - start,
        )


@dataclass(frozen=True)
class SubdivisionEvaluation:
    """Immutable canonical finite result with explicit infinite creases and counts.

    materialize returns independent editable geometry. triangulated splits only
    crease-separated normal fans for ordinary render/export consumers. The
    canonical surface remains welded. Normals are area-weighted finite-mesh
    approximations, not analytical limit derivatives. No face-varying paint data.
    """

    _snapshot: object
    sharp_edges: tuple
    control_vertex_count: int
    levels: int
    elapsed_seconds: float

    def materialize(self) -> PolygonMesh:
        """Return a fresh canonical PolygonMesh; crease metadata remains on this result."""
        s = self._snapshot
        return PolygonMesh(
            s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
        )

    def subdivision_modifier(
        self, *, levels=1, vertex_set_name=None, membership="add", budget=None
    ):
        """Continue from evaluated geometry with its creases explicitly preserved.

        Capture a new finite recipe, including existing named memberships and
        every sharp child edge. Plain materialize() is geometry-only; use this
        method to avoid dropping crease semantics. Same levels/budget/name errors
        as SubdivisionSurface. No evaluation/files/GPU occurs until requested.

        >>> from waxworks.models import SubdivisionBox
        >>> first = SubdivisionBox().subdivision_modifier(levels=1).evaluate()
        >>> continued = first.subdivision_modifier(levels=1).evaluate()
        >>> len(continued.sharp_edges), len(continued.materialize().vertices)
        (48, 98)
        """
        return SubdivisionSurface(
            self.materialize(),
            levels=levels,
            sharp_edges=self.sharp_edges,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        )

    def triangulated(self, *, budget=None) -> Mesh:
        """Deliver independent normal-fan vertices and remapped groups under the budget.

        Canonical IDs are not delivery IDs. Coincident positions across sharp
        edges are intentional normal splits, not duplicate canonical geometry.
        """
        budget, checkpoint = _work(budget)
        s = self._snapshot
        _capture_polygon(self.materialize(), checkpoint, budget)
        edges, incident, _ = _topology(s.faces, len(s.vertices), checkpoint)
        sharp = set(self.sharp_edges)
        fans = {}
        for vertex, faces in enumerate(incident):
            if vertex % 128 == 0:
                checkpoint()
            graph = {f: set() for f in faces}
            for fi in faces:
                f = s.faces[fi]
                j = f.index(vertex)
                for neighbor in (f[j - 1], f[(j + 1) % len(f)]):
                    key = _edge(vertex, neighbor)
                    if key not in sharp:
                        for other, _, _ in edges[key]:
                            graph[fi].add(other)
            unseen = set(faces)
            while unseen:
                first = min(unseen)
                pending = [first]
                while pending:
                    fi = pending.pop()
                    if fi in unseen:
                        unseen.remove(fi)
                        fans[vertex, fi] = (vertex, first)
                        pending.extend(graph[fi] & unseen)
        keys = sorted(set(fans.values()))
        if len(keys) > budget.max_vertices:
            raise ValueError("Subdivision normal-split vertex budget exceeded")
        copies = [0] * len(s.vertices)
        for v, _ in keys:
            copies[v] += 1
        memberships = 0
        for _, ids in s.vertex_sets:
            checkpoint()
            for j, v in enumerate(ids.indices):
                if j % 1024 == 0:
                    checkpoint()
                memberships += copies[v]
                if memberships > budget.max_vertex_set_memberships:
                    raise ValueError("Normal-split membership budget exceeded")
        mapping = {key: i for i, key in enumerate(keys)}
        vertices = [s.vertices[v] for v, _ in keys]
        triangles = []
        for fi, f in enumerate(s.faces):
            if fi % 128 == 0:
                checkpoint()
            ids = [mapping[fans[v, fi]] for v in f]
            triangles.extend(
                (ids[0], ids[j], ids[j + 1]) for j in range(1, len(ids) - 1)
            )
        sets = {}
        total = 0
        for name, ids in s.vertex_sets:
            members = set(ids.indices)
            out = []
            for i, (v, _) in enumerate(keys):
                if i % 1024 == 0:
                    checkpoint()
                if v in members:
                    total += 1
                    if total > budget.max_vertex_set_memberships:
                        raise ValueError("Normal-split membership budget exceeded")
                    out.append(i)
            sets[name] = out
        checkpoint()
        return Mesh(s.name, s.role, vertices, triangles, sets)

    def to_dict(self, *, budget=None):
        """Return canonical/crease geometry, explicit delivery and measured CPU evidence."""
        canonical = self.materialize().to_dict()
        delivery = self.triangulated(budget=budget).to_dict()
        return dict(
            kind="waxworks.subdivision-evaluation/1",
            control_vertex_count=self.control_vertex_count,
            canonical=canonical,
            sharp_edges=[list(e) for e in self.sharp_edges],
            delivery=delivery,
            evaluated_vertex_count=len(canonical["vertices"]),
            delivery_vertex_count=len(delivery["vertices"]),
            triangle_count=len(delivery["triangles"]),
            levels=self.levels,
            backend="python-binary64",
            elapsed_seconds=self.elapsed_seconds,
            normal_policy="area-weighted finite mesh; split infinite-crease fans",
            limit_surface_evaluated=False,
            gpu=False,
        )


def _validated_evaluation(source, result, budget, checkpoint):
    """Recapture injected output and validate structure/correspondence, not solve accuracy."""
    if type(result) is not SubdivisionEvaluation or type(result._snapshot) is not type(
        source._source
    ):
        raise ValueError("Expected a captured SubdivisionEvaluation")
    if (
        type(result.levels) is not int
        or result.levels != source.levels
        or type(result.control_vertex_count) is not int
        or result.control_vertex_count != source.control_vertex_count
        or not _finite_number(result.elapsed_seconds)
        or result.elapsed_seconds < 0
    ):
        raise ValueError("Invalid subdivision kernel result metadata")
    s = _capture_polygon(result.materialize(), checkpoint, budget)
    edges, _, _ = _topology(s.faces, len(s.vertices), checkpoint)
    sharp = _creases(result.sharp_edges, edges)
    if (
        len(s.vertices) != source.logical_vertex_count
        or len(s.faces) != source.logical_face_count
        or sum(len(f) - 2 for f in s.faces) != source.logical_triangle_count
        or (source.levels > 0 and any(len(f) != 4 for f in s.faces))
        or s.name != source._source.name
        or s.role != source._source.role
        or s.vertex_sets != source._sets
        or len(sharp) != len(source._sharp) * 2**source.levels
    ):
        raise ValueError(
            "Subdivision kernel output lost topology, creases or named correspondence"
        )
    checkpoint()
    return SubdivisionEvaluation(
        s, sharp, result.control_vertex_count, result.levels, result.elapsed_seconds
    )
