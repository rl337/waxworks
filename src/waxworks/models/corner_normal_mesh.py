"""Explicit captured corner shading, separate from ordinary geometry meshes."""

import math
from dataclasses import dataclass

from waxworks.models.mesh_transform import MeshSnapshot, _vector


@dataclass(frozen=True, init=False)
class CornerNormalMesh:
    """Immutable triangle snapshot with one normal per face corner, in face order.

    Args:
        mesh: Plain Mesh in metres/right-handed Z up. Captured independently.
        corner_normals: Exactly3*triangle_count finite nonzero XYZ vectors.

    Normalize supplied normals once. Cap canonical vertices at100000, triangles
    at200000, expanded delivery vertices at600000, and expanded named memberships
    at1M before allocating delivery copies. Invalid/richer inputs raise ValueError.
    to_dict supplies canonical geometry and explicit corner normals for the local
    preview. encode_glb accepts this wrapper explicitly and splits all corners.
    Other plain-Mesh editing/transform paths reject it rather than drop shading.
    No UVs, paint, rig, files or implicit geometry transformation is supplied.
    """

    _snapshot: MeshSnapshot
    corner_normals: tuple

    def __init__(self, mesh, corner_normals):
        s = MeshSnapshot._capture(
            mesh, None, vertex_limit=100_000, triangle_limit=200_000
        )
        if len(corner_normals) != 3 * len(s.triangles):
            raise ValueError("Exactly three corner normals per triangle required")
        incidence = [0] * len(s.vertices)
        for face in s.triangles:
            for i in face:
                incidence[i] += 1
        if (
            sum(incidence[i] for _, ids in s.vertex_sets for i in ids.indices)
            > 1_000_000
        ):
            raise ValueError("Expanded corner membership budget exceeded")
        normals = []
        for value in corner_normals:
            v = _vector(value, "corner_normal")
            length = math.hypot(*v)
            if length == 0 or not math.isfinite(length):
                raise ValueError("Corner normals must be finite and nonzero")
            normals.append(tuple(x / length for x in v))
        object.__setattr__(self, "_snapshot", s)
        object.__setattr__(self, "corner_normals", tuple(normals))

    def canonical_mesh(self):
        """Allocate independent plain geometry; explicitly excludes shading."""
        s = self._snapshot
        return s._materialize(s.vertices, False)

    @classmethod
    def from_smooth_mesh(cls, mesh):
        """Capture the existing area-weighted vertex shading as explicit corners.

        Input must already split vertex IDs at any required crease. This method
        does not infer creases or weld coincident IDs. Same count/vector limits as
        the constructor; undefined normals raise ValueError. Geometry is unchanged.
        """
        s = MeshSnapshot._capture(
            mesh, None, vertex_limit=100000, triangle_limit=200000
        )
        normals = [[0.0, 0.0, 0.0] for _ in s.vertices]
        for face in s.triangles:
            p, q, r = (s.vertices[i] for i in face)
            u = [q[i] - p[i] for i in range(3)]
            v = [r[i] - p[i] for i in range(3)]
            n = (
                u[1] * v[2] - u[2] * v[1],
                u[2] * v[0] - u[0] * v[2],
                u[0] * v[1] - u[1] * v[0],
            )
            for i in face:
                for k in range(3):
                    normals[i][k] += n[k]
        return cls(
            s._materialize(s.vertices, False),
            [normals[i] for f in s.triangles for i in f],
        )

    def to_dict(self):
        """Return fresh canonical preview data with explicit face-corner normals."""
        result = self.canonical_mesh().to_dict()
        result["corner_normals"] = [list(n) for n in self.corner_normals]
        return result
