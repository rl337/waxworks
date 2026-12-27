"""Lathed hollow shells plus swept wire; all coordinates are metres, Z up."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from waxworks.assets.container_catalog import ContainerShape


@dataclass
class Mesh:
    """Evaluated static triangle geometry with nonmutating modelling operations.

    ``vertices`` are XYZ metres, right-handed Z up; ``triangles`` index them.
    ``name`` and material ``role`` survive every operation. Existing builders
    may mutate these lists; translated/rotated/scaled/transformed eagerly return
    independent meshes and never modify their source. Import from ``waxworks.mesh``.
    vertex_sets is an owned mapping of names to immutable VertexIndices. Constructor
    inputs are copied/normalized; supported methods preserve memberships. Direct
    vertex-list reordering cannot preserve set meaning. No skin bindings, skeletons,
    texture UVs or editable polygon cage are implied.

    >>> from waxworks.models import UVSphere
    >>> head, = UVSphere(.1).mesh(12)
    >>> moved = head.scaled((1, .8, 1.2)).translated((0, 0, 1.6))
    >>> round(max(v[2] for v in moved.vertices), 2)
    1.72
    >>> max(v[2] for v in head.vertices)
    0.1
    """

    name: str
    role: str
    vertices: list = field(default_factory=list)
    triangles: list = field(default_factory=list)
    vertex_sets: dict = field(default_factory=dict)

    def __post_init__(self):
        from waxworks.models.mesh_selection import _capture_sets

        self.vertex_sets = dict(
            _capture_sets(
                self.vertex_sets,
                len(self.vertices) if self.vertex_sets else 0,
                normalize=True,
            )
        )

    def vertex_set_names(self) -> tuple[str, ...]:
        """Return validated set names in sorted order; source is unchanged."""
        from waxworks.models.mesh_transform import MeshSnapshot

        return tuple(name for name, _ in MeshSnapshot.capture(self).vertex_sets)

    def vertex_set(self, name):
        """Return immutable IDs for name, or raise ValueError on invalid/missing name.

        IDs retain array membership only. VertexSet(name) instead resolves current
        membership from each snapshot. Direct vertex reordering cannot preserve it.
        """
        from waxworks.models.mesh_selection import VertexSet

        return self.selected_vertices(VertexSet(name))

    def with_vertex_set(self, name, vertices=None, *, membership="add") -> Mesh:
        """Return a fresh mesh, adding/removing selected IDs to/from name.

        None selects all; VertexIndices, VertexBox or VertexSet select a region.
        Existing names accumulate by union; membership='remove' subtracts. A new
        name starts empty and remains present even if empty. Selection resolves
        first. Invalid names/modes/indices or metadata limits raise ValueError.
        Limits: 1024 sets, 128 characters per name, 1M total memberships per mesh.
        """
        from waxworks.models.mesh_selection import _destination, _resolve, _updated_sets
        from waxworks.models.mesh_transform import MeshSnapshot

        _destination(name, membership)
        if name is None:
            raise ValueError("with_vertex_set requires an explicit name")
        snapshot = MeshSnapshot.capture(self)
        indices = _resolve(vertices, snapshot)
        sets = _updated_sets(
            snapshot.vertex_sets, indices, len(snapshot.vertices), name, membership
        )
        return snapshot._materialize(snapshot.vertices, False, vertex_sets=sets)

    def deleted_vertices(
        self, vertices, *, vertex_set_name=None, membership="add"
    ) -> Mesh:
        """Delete selected vertices and incident triangles; return independent mesh.

        Preserve survivor/face order and winding, retain isolated vertices, remap
        all named sets and retain empty sets. No hole repair or orphan cleanup.
        Pure deletion has no affected output IDs: destination capture preserves an
        existing remapped name or creates an empty one. Invalid selection/mode/name
        or a result with no triangles raises ValueError. Source is unchanged;
        units/roles remain intact. No files or renderer are accessed.
        """
        from waxworks.models.mesh_edit import _delete_vertices

        return _delete_vertices(self, vertices, vertex_set_name, membership)

    def selected_vertices(self, vertices=None):
        """Capture/validate geometry and return immutable selected VertexIndices.

        Accept VertexIndices, VertexSet, inclusive VertexBox in evaluated XYZ metres, or
        None for all. The returned IDs preserve array membership, not geometry
        or source identity. Later edits capture their own current source; IDs
        are reusable only with the intended ordering. Invalid selectors/indices
        raise ValueError. This operation does not mutate the source.
        """
        from waxworks.models.mesh_selection import VertexIndices, _resolve
        from waxworks.models.mesh_transform import MeshSnapshot

        snapshot = MeshSnapshot.capture(self)
        ids = _resolve(vertices, snapshot)
        if ids is None and len(snapshot.vertices) > VertexIndices.MAX_COUNT:
            raise ValueError("Full vertex selection exceeds index budget")
        return VertexIndices(
            tuple(range(len(snapshot.vertices))) if ids is None else ids
        )

    def transformed(
        self,
        transform,
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ) -> Mesh:
        """Return independent static geometry using a typed MeshTransform.

        Apply scale and fixed X/Y/Z rotations in degrees about pivot_m, then
        translation in metres. The pivot is evaluated XYZ metres, default origin.
        vertices is None (all), VertexIndices or inclusive VertexBox, resolved
        against the same captured source used for this operation. Empty selection
        returns fresh unchanged geometry. Unselected coordinates remain exact.
        Whole-mesh reflections reverse winding; proper-subset reflections fail.
        Invalid/nonfinite or
        degenerate triangles, unsupported richer mesh data, zero scale or output
        overflow raise ValueError before returning a result; source is unchanged.
        Positive-determinant edits can fold/intersect the surface; no collision
        or surface-quality certificate is implied. Every chain step is eager;
        supply vertices again to limit the next edit. Boxes are resolved anew.
        VertexSet resolves named membership. Optional vertex_set_name captures the
        resolved selection: add unions, remove subtracts, even for identity edits.
        A missing destination starts empty; no name means no membership update.
        Invalid membership modes fail even without a destination.
        """
        from waxworks.models.mesh_transform import MeshTransform

        if not isinstance(transform, MeshTransform):
            raise ValueError("Expected a MeshTransform")
        return transform._apply(
            self,
            vertices=vertices,
            pivot_m=pivot_m,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def translated(
        self,
        offset_m: tuple[float, float, float],
        *,
        vertices=None,
        vertex_set_name=None,
        membership="add",
    ) -> Mesh:
        """Offset all or selected vertices by finite XYZ metres; see transformed()."""
        from waxworks.models.mesh_transform import MeshTransform

        return self.transformed(
            MeshTransform(translation_m=offset_m),
            vertices=vertices,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def rotated(
        self,
        rotation_degrees: tuple[float, float, float],
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ) -> Mesh:
        """Rotate a new mesh: fixed X, then Y, then Z degrees about pivot_m.

        Rotations are right-handed about explicit evaluated pivot_m metres,
        default origin. vertices has transformed() semantics. Chaining after
        translation uses the current evaluated coordinates, not a former center.
        """
        from waxworks.models.mesh_transform import MeshTransform

        return self.transformed(
            MeshTransform(rotation_degrees=rotation_degrees),
            vertices=vertices,
            pivot_m=pivot_m,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def scaled(
        self,
        scale: tuple[float, float, float],
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ) -> Mesh:
        """Scale a new mesh by three finite nonzero XYZ factors.

        pivot_m is evaluated XYZ metres, default origin; vertices has
        transformed() semantics. Whole-mesh negative factors retain winding;
        odd-reflection proper subsets fail. Empty selection is a fresh no-op.
        Chaining is eager and order-sensitive. Singular or collapsed output fails.
        """
        from waxworks.models.mesh_transform import MeshTransform

        return self.transformed(
            MeshTransform(scale=scale),
            vertices=vertices,
            pivot_m=pivot_m,
            vertex_set_name=vertex_set_name,
            membership=membership,
        )

    def to_dict(self) -> dict:
        """Return a JSON-compatible Mesh description, preserving authored parameters and units."""
        result = {
            "name": self.name,
            "role": self.role,
            "vertices": self.vertices,
            "triangles": self.triangles,
        }
        if self.vertex_sets:
            from waxworks.models.mesh_selection import _capture_sets

            result["vertex_sets"] = {
                name: list(ids.indices)
                for name, ids in _capture_sets(self.vertex_sets, len(self.vertices))
            }
        return result


def lathe(name: str, role: str, profile: list, segments: int) -> Mesh:
    """Revolve a closed cross-section; weld axis vertices to avoid degenerate caps."""
    mesh = Mesh(name, role)
    rings = []
    for radius, z in profile:
        ids = []
        for j in range(1 if radius == 0 else segments):
            a = j * math.tau / segments
            ids.append(len(mesh.vertices))
            mesh.vertices.append((radius * math.cos(a), radius * math.sin(a), z))
        rings.append(ids)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for j in range(segments):
            k = (j + 1) % segments
            if len(a) == len(b) == 1:
                break
            if len(a) == 1:
                mesh.triangles.append((a[0], b[k], b[j]))
            elif len(b) == 1:
                mesh.triangles.append((a[j], a[k], b[0]))
            else:
                mesh.triangles.extend(((a[j], a[k], b[k]), (a[j], b[k], b[j])))
    return mesh


def tube(name: str, role: str, points: list, radius: float, closed=True) -> Mesh:
    mesh = Mesh(name, role)
    n = 8
    for i, p in enumerate(points):
        before = points[(i - 1) % len(points)] if closed or i else p
        after = points[(i + 1) % len(points)] if closed or i < len(points) - 1 else p
        tangent = [after[k] - before[k] for k in range(3)]
        length = math.sqrt(sum(v * v for v in tangent))
        t = [v / length for v in tangent]
        ref = (0, 0, 1) if abs(t[2]) < 0.9 else (0, 1, 0)
        u = [
            t[1] * ref[2] - t[2] * ref[1],
            t[2] * ref[0] - t[0] * ref[2],
            t[0] * ref[1] - t[1] * ref[0],
        ]
        length = math.sqrt(sum(v * v for v in u))
        u = [v / length for v in u]
        v = [
            t[1] * u[2] - t[2] * u[1],
            t[2] * u[0] - t[0] * u[2],
            t[0] * u[1] - t[1] * u[0],
        ]
        for j in range(n):
            a = j * math.tau / n
            mesh.vertices.append(
                tuple(
                    p[k] + radius * (math.cos(a) * u[k] + math.sin(a) * v[k])
                    for k in range(3)
                )
            )
    for i in range(len(points) if closed else len(points) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = (
                ((i + 1) % len(points)) * n + (j + 1) % n,
                ((i + 1) % len(points)) * n + j,
            )
            mesh.triangles.extend(((a, b, c), (a, c, d)))
    return mesh


def build_container(shape: ContainerShape, parameters=None, segments=64) -> list[Mesh]:
    """Compatibility adapter; delegate to the preset's polymorphic model."""
    return shape.model(parameters).mesh(segments)


def obj_text(meshes: list[Mesh]) -> str:
    lines = ["# Waxworks container mesh; metres; Z up; estimated wall thickness"]
    offset = 1
    for mesh in meshes:
        if mesh.vertex_sets:
            lines.append(
                "# Named vertex sets omitted by OBJ export; retain Mesh JSON for membership"
            )
        lines.extend([f"o {mesh.name}", f"usemtl {mesh.role}"])
        lines.extend(
            "v " + " ".join(f"{v:.8f}" for v in point) for point in mesh.vertices
        )
        lines.extend(
            "f " + " ".join(str(i + offset) for i in face) for face in mesh.triangles
        )
        offset += len(mesh.vertices)
    return "\n".join(lines) + "\n"
