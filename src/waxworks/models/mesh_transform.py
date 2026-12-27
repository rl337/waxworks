"""Source-preserving static mesh transforms; no skeleton or binding transport."""

import math
from dataclasses import dataclass

from waxworks.mesh_preview.container_mesh import Mesh


def _triple(value, name):
    try:
        if len(value) != 3:
            raise ValueError(f"{name} needs three components")
        return tuple(value[i] for i in range(3))
    except (TypeError, KeyError, IndexError, OverflowError) as exc:
        raise ValueError(f"{name} needs three components") from exc


def _finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _vector(value, name):
    result = _triple(value, name)
    if not all(_finite_number(v) for v in result):
        raise ValueError(f"{name} needs three finite numbers")
    return result


@dataclass(frozen=True)
class MeshTransform:
    """Static local-origin scale, fixed-axis X/Y/Z rotation, world translation.

    Args:
        translation_m: World XYZ translation in metres, default zero.
        rotation_degrees: Right-handed rotations in degrees, applied first about
            fixed X, then fixed Y, then fixed Z. Default zero.
        scale: Local XYZ scale factors, default one. Negative factors reflect;
            zero factors are rejected. Scale precedes every rotation.

    Inputs are copied to tuples. Invalid/nonfinite vectors or zero scale raise
    ValueError. Mesh methods accept an explicit evaluated-coordinate pivot_m in
    metres, default origin; translation follows pivoted scale/rotation. Methods evaluate eagerly;
    chained rotations/scales preserve their order, including resulting shear,
    without decomposing the result into another transform triple.
    No files, renderer, mesh bindings or skeletons are accessed.

    >>> from waxworks.mesh import MeshTransform
    >>> MeshTransform(scale=[-1, 2, 1]).scale
    (-1, 2, 1)
    """

    translation_m: tuple[float, float, float] = (0, 0, 0)
    rotation_degrees: tuple[float, float, float] = (0, 0, 0)
    scale: tuple[float, float, float] = (1, 1, 1)

    def __post_init__(self):
        for name in ("translation_m", "rotation_degrees", "scale"):
            object.__setattr__(self, name, _vector(getattr(self, name), name))
        if 0 in self.scale:
            raise ValueError("scale factors must be nonzero")

    def _matrix(self, pivot_m=(0, 0, 0)):
        pivot = _vector(pivot_m, "pivot_m")
        x, y, z = map(math.radians, self.rotation_degrees)
        sx, cx = math.sin(x), math.cos(x)
        sy, cy = math.sin(y), math.cos(y)
        sz, cz = math.sin(z), math.cos(z)
        rows = (
            (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
            (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
            (-sy, cy * sx, cy * cx),
        )
        linear = tuple(
            tuple(v * s for v, s in zip(row, self.scale, strict=True)) for row in rows
        )
        result = tuple(
            row + (t + (p - sum(v * q for v, q in zip(row, pivot, strict=True))),)
            for row, t, p in zip(linear, self.translation_m, pivot, strict=True)
        )
        if not all(math.isfinite(v) for row in result for v in row):
            raise ValueError("Transform matrix overflow")
        return result

    def _apply(
        self,
        mesh,
        *,
        vertices=None,
        pivot_m=(0, 0, 0),
        vertex_set_name=None,
        membership="add",
    ):
        from waxworks.models.mesh_selection import (
            _destination,
            _reflection,
            _resolve,
            _updated_sets,
        )

        _destination(vertex_set_name, membership)
        snapshot = MeshSnapshot.capture(mesh)
        indices = _resolve(vertices, snapshot)
        matrix = self._matrix(pivot_m)
        reflected = _reflection(self, indices, len(snapshot.vertices))
        sets = _updated_sets(
            snapshot.vertex_sets,
            indices,
            len(snapshot.vertices),
            vertex_set_name,
            membership,
        )
        transformed = _transform_vertices(snapshot.vertices, matrix, indices=indices)
        return snapshot._materialize(
            transformed, reflected, indices=indices, vertex_sets=sets
        )


@dataclass(frozen=True)
class MeshSnapshot:
    """Captured static geometry for one request, independent of mutable sources.

    Names/roles, metre XYZ vertices, triangle tuples and sorted named immutable
    vertex sets contain no device handles. Capture rejects non-VertexIndices
    values inserted by direct mapping mutation; normalization occurs at Mesh
    construction/JSON ingestion.
    Use capture() to copy first and validate that captured version. Concurrent
    mutation during capture is unsupported; no thread-safe document is implied.
    A snapshot is not an indefinite cache against its original mutable Mesh.
    """

    name: str
    role: str
    vertices: tuple
    triangles: tuple
    vertex_sets: tuple = ()

    @classmethod
    def capture(cls, mesh: Mesh):
        """Copy and validate one plain Mesh; malformed/richer geometry raises ValueError."""
        return cls._capture(mesh, None)

    @classmethod
    def _capture(
        cls,
        mesh,
        checkpoint,
        *,
        vertex_limit=None,
        triangle_limit=None,
        membership_limit=1_000_000,
        set_limit=1024,
    ):
        if type(mesh) is not Mesh or set(vars(mesh)) != {
            "name",
            "role",
            "vertices",
            "triangles",
            "vertex_sets",
        }:
            raise ValueError(
                "Only static Mesh geometry is supported; richer attributes need explicit transport"
            )
        name, role = mesh.name, mesh.role
        if type(name) is not str or not name or type(role) is not str or not role:
            raise ValueError("Named mesh and material role required")
        try:
            vertex_limit = len(mesh.vertices) if vertex_limit is None else vertex_limit
            triangle_limit = (
                len(mesh.triangles) if triangle_limit is None else triangle_limit
            )
            vertices = []
            triangles = []
            for i, p in enumerate(mesh.vertices):
                if checkpoint and i % 1024 == 0:
                    checkpoint()
                if i >= vertex_limit:
                    raise ValueError("Vertex capture budget exceeded")
                vertices.append(_triple(p, "vertex"))
            for i, f in enumerate(mesh.triangles):
                if checkpoint and i % 1024 == 0:
                    checkpoint()
                if i >= triangle_limit:
                    raise ValueError("Triangle capture budget exceeded")
                triangles.append(_triple(f, "triangle"))
        except TypeError as exc:
            raise ValueError(
                "Mesh arrays must contain coordinate/triangle sequences"
            ) from exc
        checked = []
        for i, p in enumerate(vertices):
            if checkpoint and i % 1024 == 0:
                checkpoint()
            checked.append(_vector(p, "vertex"))
        vertices = tuple(checked)
        triangles = tuple(_faces(triangles, vertices, checkpoint))
        from waxworks.models.mesh_selection import _capture_sets

        sets = _capture_sets(
            mesh.vertex_sets,
            len(vertices),
            membership_limit,
            checkpoint,
            set_limit=set_limit,
        )
        return cls(name, role, vertices, triangles, sets)

    def _materialize(
        self, vertices, reflected, checkpoint=None, *, indices=None, vertex_sets=None
    ):
        if not isinstance(vertices, (tuple, list)) or len(vertices) != len(
            self.vertices
        ):
            raise ValueError("Kernel vertex count mismatch")
        checked = []
        for i, p in enumerate(vertices):
            if checkpoint and i % 1024 == 0:
                checkpoint()
            checked.append(_vector(p, "transformed vertex"))
        vertices = tuple(checked)
        if indices is not None:
            selected = iter(indices)
            next_id = next(selected, None)
            for i, (before, after) in enumerate(
                zip(self.vertices, vertices, strict=True)
            ):
                if checkpoint and i % 1024 == 0:
                    checkpoint()
                if i == next_id:
                    next_id = next(selected, None)
                elif any(
                    a != b or (a == 0 and math.copysign(1, a) != math.copysign(1, b))
                    for a, b in zip(before, after, strict=True)
                ):
                    raise ValueError("Kernel changed an unselected vertex")
        if len(vertices) != len(self.vertices):
            raise ValueError("Kernel vertex count mismatch")
        faces = _faces(self.triangles, vertices, checkpoint)
        if reflected:
            faces = [tuple(reversed(f)) for f in faces]
        return Mesh(
            self.name,
            self.role,
            list(vertices),
            faces,
            dict(self.vertex_sets if vertex_sets is None else vertex_sets),
        )


def _transform_vertices(vertices, matrix, checkpoint=None, *, indices=None):
    result = []
    a, b, c = matrix
    selected = iter(indices) if indices is not None else None
    next_id = next(selected, None) if selected is not None else None
    for i, (x, y, z) in enumerate(vertices):
        if checkpoint and i % 1024 == 0:
            checkpoint()
        if selected is not None:
            if i != next_id:
                result.append(vertices[i])
                continue
            next_id = next(selected, None)
        p = (
            a[0] * x + a[1] * y + a[2] * z + a[3],
            b[0] * x + b[1] * y + b[2] * z + b[3],
            c[0] * x + c[1] * y + c[2] * z + c[3],
        )
        if not all(math.isfinite(v) for v in p):
            raise ValueError("Transformed vertex overflow")
        result.append(p)
    return tuple(result)


def _faces(indices, vertices, checkpoint=None):
    if not vertices:
        raise ValueError("Nonempty mesh required")
    faces = []
    try:
        indices = iter(indices)
    except TypeError as exc:
        raise ValueError("Indexed triangles required") from exc
    for number, face in enumerate(indices):
        if checkpoint and number % 1024 == 0:
            checkpoint()
        face = _triple(face, "triangle")
        if (
            len(face) != 3
            or any(type(i) is not int or not 0 <= i < len(vertices) for i in face)
            or len(set(face)) != 3
        ):
            raise ValueError("Indexed triangles required")
        a, b, c = (vertices[i] for i in face)
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        factor = max(map(abs, u + v))
        if not math.isfinite(factor) or factor == 0:
            raise ValueError("Collapsed or overflowing triangle")
        u = [x / factor for x in u]
        v = [x / factor for x in v]
        cross = (
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        )
        if not any(cross):
            raise ValueError("Collapsed triangle")
        faces.append(face)
    if not faces:
        raise ValueError("Nonempty triangle mesh required")
    return faces
