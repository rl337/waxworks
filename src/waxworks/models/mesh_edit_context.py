"""Functional selection-based authoring over the existing polygon operations."""

from dataclasses import dataclass, field, replace
from time import perf_counter

from waxworks.models.mesh_selection import VertexIndices, _resolve
from waxworks.models.polygon_mesh import (
    LoopCutBudget,
    LoopCutStopped,
    PolygonMesh,
    _capture_polygon,
    _PolygonSnapshot,
)


@dataclass(frozen=True, init=False)
class MeshEdit:
    """Captured polygon geometry and active IDs for eager functional editing.

    Args:
        source: Plain PolygonMesh in metres, right-handed Z up. Capture copies
            coordinates, topology and named sets; initial selection is all IDs.

    Each method returns a new immutable context; earlier branches stay usable.
    Geometry work delegates to established functional polygon operations. This is
    eager editing, not a deferred graph, persistent log or global UI selection.
    Edits use explicit source coordinates; a supplied control cage is edited in
    cage coordinates, without implicit conversion to its subdivision surface.
    materialize() explicitly allocates fresh PolygonMesh containers. Named sets
    resolve on select(), and subsequent storage never silently changes active IDs.
    Capture/operations retain existing count limits (at most1Mvertices/1Mfaces/
    2Mdelivery triangles and1Mnested memberships), validation and ValueError
    semantics. No files, Config discovery, shaders, skin attributes, GPU or
    automatic topology remapping. Concurrent source mutation during capture is
    unsupported; later mutation cannot affect this context.

    >>> from waxworks.mesh import PolygonMesh, VertexIndices
    >>> panel = PolygonMesh('panel', 'clay',
    ...     [(0,0,0), (1,0,0), (0,1,0)], [(0,1,2)])
    >>> edit = panel.edit().select(VertexIndices((1,)))
    >>> moved = edit.translated((0,0,.2)).store_selection('tip').materialize()
    >>> moved.vertices[1], panel.vertices[1]
    ((1.0, 0.0, 0.2), (1, 0, 0))
    >>> moved.vertex_set('tip').indices
    (1,)
    """

    _snapshot: _PolygonSnapshot = field(repr=False)
    _selected: VertexIndices = field(repr=False)

    def __init__(self, source: PolygonMesh):
        snapshot = _capture_polygon(source)
        object.__setattr__(self, "_snapshot", snapshot)
        object.__setattr__(
            self, "_selected", VertexIndices(tuple(range(len(snapshot.vertices))))
        )

    def _replace(self, snapshot, selected):
        result = object.__new__(MeshEdit)
        object.__setattr__(result, "_snapshot", snapshot)
        object.__setattr__(result, "_selected", selected)
        return result

    def _next(self, mesh, selected, checkpoint=None, budget=None):
        return self._replace(_capture_polygon(mesh, checkpoint, budget), selected)

    def materialize(self) -> PolygonMesh:
        """Return fresh independent polygons; no additional edit/evaluation or I/O."""
        return self._materialized()

    def _materialized(self, checkpoint=None):
        # Snapshot has already qualified geometry and canonical immutable groups.
        # Copy containers in bounded chunks when a topology deadline is active;
        # no second uninterruptible constructor membership scan is necessary.
        def copied(values):
            if checkpoint is None:
                return list(values)
            result = []
            for start in range(0, len(values), 512):
                checkpoint()
                result.extend(values[start : start + 512])
            return result

        s = self._snapshot
        result = object.__new__(PolygonMesh)
        result.name, result.role = s.name, s.role
        result.vertices, result.faces = copied(s.vertices), copied(s.faces)
        result.vertex_sets = {}
        for name, ids in s.vertex_sets:
            if checkpoint:
                checkpoint()
            result.vertex_sets[name] = ids
        if checkpoint:
            checkpoint()
        return result

    def selected_vertices(self) -> VertexIndices:
        """Return immutable active IDs for inspection or existing set algebra."""
        return self._selected

    def select(self, vertices=None):
        """Replace active IDs using current geometry; return independent context.

        Accept VertexIndices, VertexSet, VertexBox or None (all) under the existing
        selector contract. Named/box references resolve now, and IDs persist across
        later transforms/storage. Empty IDs select none; unknown/out-of-range or
        malformed selectors raise ValueError. No named group is created.
        """
        ids = _resolve(vertices, self._snapshot)
        selected = VertexIndices(
            tuple(range(len(self._snapshot.vertices))) if ids is None else ids
        )
        return self._replace(self._snapshot, selected)

    def store_selection(self, name, *, membership="add"):
        """Return new context storing active IDs in name; preserve active IDs.

        Use existing union/add or subtraction/remove semantics. Existing names
        accumulate; omitted members do not inherit. Empty names remain present;
        invalid name/membership raises ValueError. No geometry changes or files.
        """
        mesh = self.materialize().with_vertex_set(
            name, self._selected, membership=membership
        )
        return self._next(mesh, self._selected)

    def loop_cut(
        self,
        seed_edge,
        *,
        fraction=0.5,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Cut a qualified closed quad strip and select only the newly created loop.

        seed_edge uses current mesh IDs; active selection does NOT restrict strip
        traversal. Delegate PolygonMesh.loop_cut: append new IDs, preserve all old
        coordinates/IDs/sets, optional new-membership capture with add/remove rules.
        Active selection becomes exactly the appended IDs, even when the capture
        name already contains old members. This selection replacement is specific
        to this operation. Later transforms affect that new loop only.
        LoopCutBudget bounds work; invalid/unsupported strip raises ValueError,
        LoopCutStopped reports cancellation/deadline without a partial context.
        Other topology edits/remapping and open/sculpt strips are unsupported here.
        """
        budget = LoopCutBudget() if budget is None else budget
        if not isinstance(budget, LoopCutBudget):
            raise ValueError("Expected LoopCutBudget")
        deadline = perf_counter() + budget.max_seconds

        def checkpoint():
            if budget.cancellation.is_set() or perf_counter() > deadline:
                raise LoopCutStopped("Edit loop cut stopped")

        checkpoint()
        source = self._materialized(checkpoint)
        remaining = deadline - perf_counter()
        if remaining <= 0:
            raise LoopCutStopped("Edit loop cut stopped")
        inner_budget = replace(budget, max_seconds=remaining)
        mesh = source.loop_cut(
            seed_edge,
            fraction=fraction,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=inner_budget,
        )
        checkpoint()
        selected = VertexIndices(
            tuple(range(len(self._snapshot.vertices), len(mesh.vertices)))
        )
        result = self._next(mesh, selected, checkpoint, budget)
        checkpoint()
        return result

    def translated(self, offset_m):
        """Translate active IDs by finite evaluated XYZ metres; return new context.

        Delegate PolygonMesh.translated validation and empty-selection no-op.
        Preserve topology, memberships, unselected positions and active IDs.
        No implicit group capture or pivot. Invalid/collapsed output raises ValueError.
        """
        mesh = self.materialize().translated(offset_m, vertices=self._selected)
        return self._next(mesh, self._selected)

    def scaled(self, scale, *, pivot_m=(0, 0, 0)):
        """Scale active IDs with explicit XYZ factors/pivot metres; return context.

        Pivot defaults to evaluated origin, not an inferred selection median.
        Retain established reflection/winding semantics; zero/nonfinite factors,
        improper subset reflections or collapsed output raise ValueError. No set
        changes or source mutation. Selection persists even for identity/no-op.
        """
        mesh = self.materialize().scaled(
            scale, vertices=self._selected, pivot_m=pivot_m
        )
        return self._next(mesh, self._selected)

    def rotated(self, rotation_degrees, *, pivot_m=(0, 0, 0)):
        """Rotate active IDs in fixed X then Y then Z degrees around pivot metres.

        Return new context with unchanged selection/topology/sets and unaffected
        points exact. Pivot defaults to evaluated origin; no implicit local/view
        frame or inferred median. Existing invalid-input/geometry errors propagate.
        """
        mesh = self.materialize().rotated(
            rotation_degrees, vertices=self._selected, pivot_m=pivot_m
        )
        return self._next(mesh, self._selected)
