"""Immutable ray snapshots for animated, opaque triangle meshes in metres."""

from dataclasses import dataclass
from math import isfinite
from struct import iter_unpack, pack

from waxworks.environment.mesh_motion import ray_vertices


@dataclass(frozen=True)
class RayGeometry:
    """Threaded bounding-volume hierarchy with stable input triangle IDs.

    A node holds lower and upper XYZ bounds, escape index, leaf start and
    count. Interior nodes have count zero. Leaves index the permutation,
    never a reordered material table. All coordinates use the same float32
    positions as the outgoing Metal vertex buffer.
    """

    topology: tuple
    vertices: bytes
    nodes: tuple
    order: tuple
    update: str

    @classmethod
    def sample(cls, meshes, previous=None, *, max_triangles=100_000):
        """Build or refit from a shutter pose. Return a new snapshot.

        Invalid indices, non-finite geometry and empty or over-budget poses
        raise ValueError. Pass no previous snapshot to force a fresh build.
        """
        meshes = tuple(meshes)
        count = sum(len(m.triangles) for m in meshes)
        if not 0 < count <= max_triangles:
            raise ValueError("Invalid triangle count or exceeded work budget")
        topology = tuple(
            (m.name, m.role, len(m.vertices), tuple(map(tuple, m.triangles)))
            for m in meshes
        )
        if len({m.name for m in meshes}) != len(meshes):
            raise ValueError("Duplicate mesh identity")
        for m in meshes:
            if any(
                len(f) != 3
                or any(type(i) is not int or not 0 <= i < len(m.vertices) for i in f)
                for f in m.triangles
            ):
                raise ValueError("Invalid triangle index")
            if any(
                len(v) != 3 or any(not isfinite(x) or abs(x) > 1e6 for x in v)
                for v in m.vertices
            ):
                raise ValueError("Invalid mesh position")
        vertices = ray_vertices(meshes)
        triangles = list(iter_unpack("<9f", vertices))
        bounds = []
        for tri in triangles:
            axes = tri[::3], tri[1::3], tri[2::3]
            (x, a, b), (y, c, d), (z, e, f) = axes
            if (
                (c - y) * (f - z) == (e - z) * (d - y)
                and (e - z) * (b - x) == (a - x) * (f - z)
                and (a - x) * (d - y) == (c - y) * (b - x)
            ):
                raise ValueError("Degenerate float32 triangle")
            bounds.append((*map(min, axes), *map(max, axes)))
        compatible = previous is not None and previous.topology == topology
        if compatible and vertices == previous.vertices:
            return cls(topology, vertices, previous.nodes, previous.order, "reuse")
        nodes = []
        order = []

        def partition(ids):
            index = len(nodes)
            nodes.append(None)
            if len(ids) <= 6:
                nodes[index] = (index + 1, len(order), len(ids))
                order.extend(ids)
                return
            span = [
                max(bounds[i][axis + 3] for i in ids)
                - min(bounds[i][axis] for i in ids)
                for axis in range(3)
            ]
            axis = span.index(max(span))
            ids.sort(key=lambda i: bounds[i][axis] + bounds[i][axis + 3])
            mid = len(ids) // 2
            partition(ids[:mid])
            partition(ids[mid:])
            nodes[index] = (len(nodes), 0, 0)

        if compatible:
            nodes = [n[-3:] for n in previous.nodes]
            order = previous.order
        else:
            partition(list(range(count)))
        for i in reversed(range(len(nodes))):
            escape, start, size = nodes[i]
            if size:
                children = [bounds[j] for j in order[start : start + size]]
            else:
                left = nodes[i + 1]
                children = (left, nodes[left[6]])
            axes = list(zip(*children))
            nodes[i] = (*map(min, axes[:3]), *map(max, axes[3:6]), escape, start, size)
        return cls(
            topology,
            vertices,
            tuple(nodes),
            tuple(order),
            "refit" if compatible else "build",
        )

    def packed_nodes(self):
        """Return little-endian bounds and traversal indices, 36 bytes per node."""
        return b"".join(pack("<6f3I", *node) for node in self.nodes)
