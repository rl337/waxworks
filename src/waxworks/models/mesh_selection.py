"""Explicit component data for eager, topology-preserving mesh edits."""

from dataclasses import dataclass
from typing import ClassVar

from waxworks.models.mesh_transform import _vector


@dataclass(frozen=True)
class VertexIndices:
    """Canonical vertex IDs; empty means none, duplicates apply only once.

    Args:
        indices: List or tuple of at most 1,000,000 nonnegative builtin integers.

    IDs are copied, sorted and deduplicated. Booleans and malformed inputs raise
    ValueError; source-dependent upper bounds are checked during evaluation.
    This value preserves membership, not geometry or source identity. Reuse only
    with the intended vertex ordering. Set methods/operators require VertexIndices
    operands and return new canonical values; invalid operands or oversized
    results raise ValueError. No mutation, device or filesystem access.

    >>> from waxworks.mesh import VertexIndices
    >>> VertexIndices([3, 1, 3]).indices
    (1, 3)
    >>> (VertexIndices((1, 3)) | VertexIndices((3, 4))).indices
    (1, 3, 4)
    """

    indices: tuple[int, ...]
    MAX_COUNT: ClassVar[int] = 1_000_000

    def __post_init__(self):
        if (
            type(self.indices) not in (list, tuple)
            or len(self.indices) > self.MAX_COUNT
        ):
            raise ValueError("Expected at most 1000000 bounded vertex indices")
        copied = []
        for index in range(len(self.indices)):
            value = self.indices[index]
            if type(value) is not int or value < 0:
                raise ValueError("Vertex indices must be nonnegative integers")
            copied.append(value)
        object.__setattr__(self, "indices", tuple(sorted(set(copied))))

    def union(self, other):
        """Return sorted unique IDs in either operand; enforce MAX_COUNT."""
        return _algebra(self, other, "add")

    def intersection(self, other):
        """Return IDs in both operands, without changing either operand."""
        return _algebra(self, other, "intersect")

    def difference(self, other):
        """Return IDs in this operand excluding the other operand."""
        return _algebra(self, other, "remove")

    def symmetric_difference(self, other):
        """Return IDs present in exactly one operand; enforce MAX_COUNT."""
        return _algebra(self, other, "xor")

    def __or__(self, other):
        return self.union(other)

    def __and__(self, other):
        return self.intersection(other)

    def __sub__(self, other):
        return self.difference(other)

    def __xor__(self, other):
        return self.symmetric_difference(other)


def _algebra(left, right, mode, limit=None, checkpoint=None):
    if type(left) is not VertexIndices or type(right) is not VertexIndices:
        raise ValueError("Set algebra requires VertexIndices operands")
    limit = VertexIndices.MAX_COUNT if limit is None else limit
    a, b = left.indices, right.indices
    i = j = steps = 0
    result = []
    while i < len(a) or j < len(b):
        if checkpoint and steps % 1024 == 0:
            checkpoint()
        steps += 1
        if j == len(b) or (i < len(a) and a[i] < b[j]):
            value, has_a, has_b = a[i], True, False
            i += 1
        elif i == len(a) or b[j] < a[i]:
            value, has_a, has_b = b[j], False, True
            j += 1
        else:
            value, has_a, has_b = a[i], True, True
            i += 1
            j += 1
        include = {
            "add": has_a or has_b,
            "remove": has_a and not has_b,
            "intersect": has_a and has_b,
            "xor": has_a != has_b,
        }[mode]
        if include:
            if len(result) >= limit:
                raise ValueError("Vertex membership budget exceeded")
            result.append(value)
    return _canonical(tuple(result))


def _canonical(indices):
    result = object.__new__(VertexIndices)
    object.__setattr__(result, "indices", indices)
    return result


def _name(name):
    if type(name) is not str or not name.strip() or len(name) > 128:
        raise ValueError("Vertex set names need 1–128 nonblank characters")
    return name


def _destination(name, membership):
    if type(membership) is not str or membership not in ("add", "remove"):
        raise ValueError("Membership must be add or remove")
    if name is not None:
        _name(name)


@dataclass(frozen=True)
class VertexSet:
    """Resolve a named set from the operation's captured mesh.

    name is a nonblank string of at most 128 characters; invalid names raise
    ValueError. Unknown names fail at evaluation. Unlike retrieved VertexIndices,
    this reference resolves current membership independently for every operation.
    It carries no mesh identity, mutable selection state or device handle.

    >>> from waxworks.mesh import VertexSet
    >>> VertexSet("cuff").name
    'cuff'
    """

    name: str

    def __post_init__(self):
        _name(self.name)


def _capture_sets(
    mapping, count, limit=1_000_000, checkpoint=None, *, set_limit=1024, normalize=False
):
    if type(mapping) is not dict or len(mapping) > min(1024, set_limit):
        raise ValueError("Expected at most 1024 vertex sets in a plain mapping")
    result = []
    total = 0
    for name, values in mapping.items():
        if checkpoint:
            checkpoint()
        _name(name)
        if type(values) is not VertexIndices:
            if not normalize:
                raise ValueError(
                    "Mesh vertex sets must contain immutable VertexIndices"
                )
            if type(values) not in (list, tuple) or len(values) > limit - total:
                raise ValueError("Vertex membership budget exceeded")
            values = VertexIndices(values)
        total += len(values.indices)
        if total > limit:
            raise ValueError("Vertex membership budget exceeded")
        if values.indices and values.indices[-1] >= count:
            raise ValueError("Vertex set index out of range")
        result.append((name, values))
    return tuple(sorted(result))


def _updated_sets(
    sets,
    indices,
    count,
    name,
    membership,
    limit=1_000_000,
    checkpoint=None,
    *,
    set_limit=1024,
):
    _destination(name, membership)
    if len(sets) + int(name is not None and all(key != name for key, _ in sets)) > min(
        1024, set_limit
    ):
        raise ValueError("Vertex set count budget exceeded")
    result = dict(sets)
    total = sum(len(v.indices) for v in result.values())
    if name is None and total > limit:
        raise ValueError("Vertex membership budget exceeded")
    if name is not None:
        before = result.get(name, _canonical(()))
        if total - len(before.indices) > limit:
            raise ValueError("Vertex membership budget exceeded")
        available = min(VertexIndices.MAX_COUNT, limit - total + len(before.indices))
        if indices is None:
            if membership == "remove":
                updated = _canonical(())
            else:
                if count > available:
                    raise ValueError("Vertex membership budget exceeded")
                updated = _canonical(tuple(range(count)))
        else:
            updated = _algebra(
                before, _canonical(indices), membership, available, checkpoint
            )
        if name not in result and len(result) >= 1024:
            raise ValueError("Vertex set count budget exceeded")
        result[name] = updated
    return tuple(sorted(result.items()))


@dataclass(frozen=True)
class VertexBox:
    """Inclusive axis-aligned selection in captured, evaluated XYZ metres.

    Args:
        minimum_m: Finite XYZ lower bounds, copied to a tuple.
        maximum_m: Finite XYZ upper bounds, copied to a tuple.

    Componentwise minimum must not exceed maximum; zero-width bounds are valid.
    Invalid vectors raise ValueError. Every edit resolves the box before its
    transform, so reusing a box on changed geometry can select different IDs.
    It is not a local object box, soft selection or anatomical classifier.

    >>> from waxworks.mesh import VertexBox
    >>> VertexBox([0, 0, 0], [1, 1, 0]).maximum_m
    (1, 1, 0)
    """

    minimum_m: tuple[float, float, float]
    maximum_m: tuple[float, float, float]

    def __post_init__(self):
        for name in ("minimum_m", "maximum_m"):
            object.__setattr__(self, name, _vector(getattr(self, name), name))
        if any(a > b for a, b in zip(self.minimum_m, self.maximum_m, strict=True)):
            raise ValueError("Selection minimum exceeds maximum")


def _resolve(selector, snapshot, checkpoint=None):
    if selector is None:
        return None
    if type(selector) is VertexIndices:
        indices = selector.indices
        if indices and indices[-1] >= len(snapshot.vertices):
            raise ValueError("Vertex selection index out of range")
    elif type(selector) is VertexSet:
        values = dict(snapshot.vertex_sets).get(selector.name)
        if values is None:
            raise ValueError(f"Unknown vertex set: {selector.name}")
        indices = values.indices
    elif type(selector) is VertexBox:
        result = []
        for i, point in enumerate(snapshot.vertices):
            if checkpoint and i % 1024 == 0:
                checkpoint()
            if all(
                selector.minimum_m[k] <= point[k] <= selector.maximum_m[k]
                for k in range(3)
            ):
                result.append(i)
        indices = tuple(result)
    else:
        raise ValueError("Expected VertexIndices, VertexBox, VertexSet or None")
    return None if len(indices) == len(snapshot.vertices) else indices


def _reflection(transform, indices, count):
    reflected = bool(sum(v < 0 for v in transform.scale) % 2)
    if reflected and indices and len(indices) < count:
        raise ValueError("Partial vertex reflections are unsupported")
    return reflected and indices is None
