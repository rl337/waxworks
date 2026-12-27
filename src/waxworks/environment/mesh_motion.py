"""Sample fixed-topology deformation between two authored mesh poses."""

from dataclasses import dataclass
from math import isfinite
from struct import pack

from waxworks.mesh_preview.container_mesh import Mesh


@dataclass(frozen=True)
class MeshInterval:
    """Snapshot two matching poses in metres, then sample by absolute seconds.

    Names identify objects across poses. Invalid time bounds, nonfinite
    positions and changes in topology or material raise ValueError.
    This is vertex interpolation, not a rigid-body rotation solver.
    """

    start: float
    end: float
    _tracks: tuple

    @classmethod
    def between(cls, start, first, end, last):
        """Copy two mesh collections, accepting arbitrary ordering at the end."""
        if not (isfinite(start) and isfinite(end) and start < end):
            raise ValueError("Expected increasing finite pose times")
        first, last = tuple(first), tuple(last)
        targets = {m.name: m for m in last}
        names = {m.name for m in first}
        if (
            not first
            or names != targets.keys()
            or len(names) != len(first)
            or len(names) != len(last)
        ):
            raise ValueError("Each mesh needs a unique stable name")
        tracks = []
        for a in first:
            b = targets[a.name]
            faces = tuple(map(tuple, a.triangles))
            count = len(a.vertices)
            if (
                not faces
                or a.role != b.role
                or faces != tuple(map(tuple, b.triangles))
                or count != len(b.vertices)
                or any(
                    len(f) != 3
                    or len(set(f)) != 3
                    or any(type(i) is not int or not 0 <= i < count for i in f)
                    for f in faces
                )
            ):
                raise ValueError("Invalid or changed mesh topology or role")
            poses = tuple(tuple(map(tuple, m.vertices)) for m in (a, b))
            if any(
                len(v) != 3 or not all(map(isfinite, v)) for pose in poses for v in pose
            ):
                raise ValueError("Expected finite XYZ coordinates")
            tracks.append((a.name, a.role, faces, *poses))
        return cls(start, end, tuple(tracks))

    def sample(self, seconds: float) -> tuple[Mesh, ...]:
        """Return independent meshes at a time inside the closed interval."""
        if not self.start <= seconds <= self.end:
            raise ValueError("Sample outside pose interval")
        u = (seconds - self.start) / (self.end - self.start)
        return tuple(
            Mesh(
                name,
                role,
                [
                    tuple((1 - u) * x + u * y for x, y in zip(a, b))
                    for a, b in zip(first, last)
                ],
                list(faces),
            )
            for name, role, faces, first, last in self._tracks
        )


def ray_vertices(meshes):
    """Pack sampled triangles as little-endian float32 XYZ for a ray vertex buffer."""
    return b"".join(
        pack("<3f", *m.vertices[i]) for m in meshes for f in m.triangles for i in f
    )
