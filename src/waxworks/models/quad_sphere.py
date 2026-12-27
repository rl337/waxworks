"""Owned all-quad spherical cube construction with deferred coordinate evaluation."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from waxworks.models.base import MeshObject, validate_segments
from waxworks.models.mesh_modifiers import _check_counts, _ModifierValue, _value, _work
from waxworks.models.mesh_primitives import _positive
from waxworks.models.mesh_selection import _capture_sets, _updated_sets
from waxworks.models.polygon_mesh import MeshTopologyBudget
from waxworks.models.sphere_layout import (
    QuadSphereLayout,
    RadialCubeLayout,
    _layout_record,
    _load_layout,
)


@dataclass(frozen=True)
class QuadSphere(MeshObject):
    """Strategy-selected spherical projection of a regularly divided cube, centred at origin/Z-up.

    radius_m is positive finite metres, default0.1. Each cube-face edge has n
    cells; shared boundary keys give6n²+2 vertices and6n² outward quads. The default layout radially
    normalizes regular cube coordinates; an explicit QuadSphereLayout strategy
    changes coordinate distribution without changing topology/IDs. layout is
    captured at recipe construction. Only built-ins persist. This is
    not Catmull–Clark or a claim about a reference template's hidden preparation.
    No source mesh, UVs, rig, smoothing or subdivision operation is imported.
    Invalid parameters/count limits raise ValueError. Evaluation is CPU.

    >>> from waxworks.models import QuadSphere
    >>> virtual = QuadSphere(1).mesh_modifier(divisions=64)
    >>> virtual.stored_vertex_count, virtual.logical_vertex_count, virtual.logical_face_count
    (0, 24578, 24576)
    """

    radius_m: float = 0.1
    layout: QuadSphereLayout = field(default_factory=RadialCubeLayout)

    def __post_init__(self):
        _positive(self.radius_m, "radius_m")
        if not isinstance(self.layout, QuadSphereLayout):
            raise ValueError("Expected a QuadSphereLayout strategy")

    def mesh_modifier(
        self,
        *,
        divisions: int = 64,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ) -> QuadSphereMesh:
        """Return a procedural recipe without allocating evaluated coordinates.

        divisions is builtin int1..256, cells per cube edge. MeshTopologyBudget
        bounds full logical output/memberships before acceptance, independently
        of coordinate storage. Optional name captures all generated logical IDs;
        add unions, remove creates an empty set. No name registers no set.
        ValueError rejects invalid inputs/limits; MeshTopologyStopped reports
        cooperative cancellation/deadline. No files/device/source mesh accessed.
        """
        budget, checkpoint = _work(budget)
        layout = self.layout.snapshot()
        if not isinstance(layout, QuadSphereLayout):
            raise ValueError("Layout snapshot must implement QuadSphereLayout")
        value = _sphere(self.radius_m, divisions, (), budget, checkpoint, layout=layout)
        sets = _updated_sets(
            (),
            None,
            value.logical_vertex_count,
            vertex_set_name,
            membership,
            budget.max_vertex_set_memberships,
            checkpoint,
        )
        return _sphere(
            self.radius_m, divisions, sets, budget, checkpoint, layout=layout
        )

    def control_mesh(
        self,
        *,
        divisions: int = 64,
        vertex_set_name=None,
        membership="add",
        budget=None,
    ):
        """Explicitly allocate this recipe's editable PolygonMesh; see mesh_modifier.

        Each call owns fresh containers; full output validation and the caller's
        MeshTopologyBudget apply. No alternate eager construction is used.
        """
        return self.mesh_modifier(
            divisions=divisions,
            vertex_set_name=vertex_set_name,
            membership=membership,
            budget=budget,
        ).materialize(budget=budget)

    def mesh(self, segments: int = 64) -> list:
        """Allocate one triangle Mesh; segments12..256 means cube-edge divisions.

        This legacy MeshObject interface uses the same recipe at declared hard
        topology ceilings (1Mvertices/1Mfaces/2Mtriangles,30cooperative seconds
        per construction/evaluation). Use mesh_modifier for caller-owned budgets
        and the wider1..256 direct division range. No implicit preview LOD.
        """
        validate_segments(segments)
        budget = MeshTopologyBudget(
            max_seconds=30,
            max_vertices=1_000_000,
            max_faces=1_000_000,
            max_triangles=2_000_000,
        )
        return [
            self.mesh_modifier(divisions=segments, budget=budget).triangulated(
                budget=budget
            )
        ]


@dataclass(frozen=True, init=False)
class QuadSphereMesh(_ModifierValue):
    """Immutable procedural quad-sphere recipe; create via QuadSphere.mesh_modifier.

    No coordinate records are retained. Logical IDs enumerate boundary grid keys
    (i,j,k) lexicographically, each component0..n. At interior i/j only k=0,n
    occurs. Faces enumerate -X,+X,-Y,+Y,-Z,+Z, then their two increasing grid
    coordinates. Seam vertices share one logical ID. Eight cube corners have
    valence3; other vertices havevalence4. Delivery anchors each quad at v0.
    Counts/sets are logical, not XYZ allocation or a total-memory estimate.
    Parameters and explicitly named memberships still consume storage.
    """

    _radius: float
    _layout: QuadSphereLayout
    _divisions: int
    _sets: tuple
    _count: int
    _face_count: int
    _triangle_count: int
    _name: str
    _role: str

    def __init__(self):
        raise TypeError("Use QuadSphere.mesh_modifier() or QuadSphereMesh.from_dict()")

    @property
    def stored_vertex_count(self) -> int:
        """Zero retained XYZ records; parameters and logical metadata still occupy memory."""
        return 0

    def _points(self, checkpoint):
        n = self._divisions
        for count, (i, j, k) in enumerate(_keys(n)):
            if count % 512 == 0:
                checkpoint()
            p = (2 * i / n - 1, 2 * j / n - 1, 2 * k / n - 1)
            unit = self._layout.unit_point(*p)
            if (
                len(unit) != 3
                or not all(math.isfinite(v) for v in unit)
                or not math.isclose(math.hypot(*unit), 1, rel_tol=0, abs_tol=2e-12)
            ):
                raise ValueError("Layout must return finite unit-sphere XYZ")
            yield tuple(self._radius * v for v in unit)

    def _faces(self):
        n = self._divisions
        for side in range(6):
            for u in range(n):
                for v in range(n):
                    if side == 0:
                        keys = (
                            (0, u, v),
                            (0, u, v + 1),
                            (0, u + 1, v + 1),
                            (0, u + 1, v),
                        )
                    elif side == 1:
                        keys = (
                            (n, u, v),
                            (n, u + 1, v),
                            (n, u + 1, v + 1),
                            (n, u, v + 1),
                        )
                    elif side == 2:
                        keys = (
                            (u, 0, v),
                            (u + 1, 0, v),
                            (u + 1, 0, v + 1),
                            (u, 0, v + 1),
                        )
                    elif side == 3:
                        keys = (
                            (u, n, v),
                            (u, n, v + 1),
                            (u + 1, n, v + 1),
                            (u + 1, n, v),
                        )
                    elif side == 4:
                        keys = (
                            (u, v, 0),
                            (u, v + 1, 0),
                            (u + 1, v + 1, 0),
                            (u + 1, v, 0),
                        )
                    else:
                        keys = (
                            (u, v, n),
                            (u + 1, v, n),
                            (u + 1, v + 1, n),
                            (u, v + 1, n),
                        )
                    yield tuple(_index(n, *key) for key in keys)

    def to_dict(self) -> dict:
        """Return versioned radius/divisions/mapping and logical sets, no XYZ data."""
        layout = _layout_record(self._layout)
        if type(self._layout) is not RadialCubeLayout:
            return dict(
                kind="waxworks.quad-sphere/2",
                layout=layout,
                radius_m=self._radius,
                divisions=self._divisions,
                vertex_sets={name: list(ids.indices) for name, ids in self._sets},
            )
        return dict(
            kind="waxworks.quad-sphere/1",
            mapping="radial-cube-grid",
            radius_m=self._radius,
            divisions=self._divisions,
            vertex_sets={name: list(ids.indices) for name, ids in self._sets},
        )

    @classmethod
    def from_dict(cls, record: dict, *, budget=None) -> QuadSphereMesh:
        """Validate a versioned recipe, preflighting complete logical output.

        Unknown fields/mapping/version, bad dimensions/resolution/memberships or
        MeshTopologyBudget overflow raise ValueError. JSON parsing is outside the
        budget; MeshTopologyStopped reports cancellation/deadline. No XYZ evaluated.
        """
        budget, checkpoint = _work(budget)
        return cls._load(record, budget, checkpoint)

    @classmethod
    def _load(cls, record, budget, checkpoint):
        if type(record) is not dict:
            raise ValueError("Expected a versioned quad-sphere recipe")
        if (
            record.get("kind") == "waxworks.quad-sphere/1"
            and set(record)
            == {"kind", "mapping", "radius_m", "divisions", "vertex_sets"}
            and record["mapping"] == "radial-cube-grid"
        ):
            layout = RadialCubeLayout()
        elif record.get("kind") == "waxworks.quad-sphere/2" and set(record) == {
            "kind",
            "layout",
            "radius_m",
            "divisions",
            "vertex_sets",
        }:
            layout = _load_layout(record["layout"])
        else:
            raise ValueError("Expected a supported versioned quad-sphere recipe")
        return _sphere(
            record["radius_m"],
            record["divisions"],
            record["vertex_sets"],
            budget,
            checkpoint,
            normalize=True,
            layout=layout,
        )


def _sphere(radius, n, sets, budget, checkpoint, *, normalize=False, layout):
    checkpoint()
    _positive(radius, "radius_m")
    if type(n) is not int or not 1 <= n <= 256:
        raise ValueError("divisions must be a builtin integer in1..256")
    value = _value(
        QuadSphereMesh,
        _radius=radius,
        _layout=layout,
        _divisions=n,
        _sets=(),
        _count=6 * n * n + 2,
        _face_count=6 * n * n,
        _triangle_count=12 * n * n,
        _name="quad_sphere",
        _role="primitive",
    )
    _check_counts(value, budget)
    if normalize and type(sets) is not dict:
        raise ValueError("Expected a logical vertex-set mapping")
    sets = _capture_sets(
        sets if type(sets) is dict else dict(sets),
        value._count,
        budget.max_vertex_set_memberships,
        checkpoint,
        normalize=normalize,
    )
    object.__setattr__(value, "_sets", sets)
    checkpoint()
    return value


def _keys(n):
    for i in range(n + 1):
        for j in range(n + 1):
            for k in range(n + 1) if i in (0, n) or j in (0, n) else (0, n):
                yield i, j, k


def _index(n, i, j, k):
    full = (n + 1) ** 2
    if i == 0:
        return j * (n + 1) + k
    if i == n:
        return full + (n - 1) * 4 * n + j * (n + 1) + k
    base = full + (i - 1) * 4 * n
    if j == 0:
        return base + k
    if j == n:
        return base + 3 * n - 1 + k
    return base + n + 1 + (j - 1) * 2 + (0 if k == 0 else 1)
