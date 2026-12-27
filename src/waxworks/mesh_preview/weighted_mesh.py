"""Indexed surfaces with named vertex groups and per-vertex weights. NumPy is a modelling dependency."""

from types import MappingProxyType

import numpy as np


class WeightedMesh:
    """Keep one topology while composing deformation and shading operations.

    Weights are per vertex in [0,1]. Independent masks may overlap. Only blend()
    normalizes its selected influences. Regions label faces for inspection and
    never introduce a vertex split. Values use the caller's coordinate units.
    """

    def __init__(self, vertices, faces, vertex_weights, *, face_regions=None):
        xyz = np.array(vertices, dtype=float, copy=True)
        indices = np.array(faces, copy=True)
        if (
            xyz.ndim != 2
            or xyz.shape[1] != 3
            or not len(xyz)
            or not np.isfinite(xyz).all()
        ):
            raise ValueError("Expected finite XYZ vertices")
        if (
            indices.ndim != 2
            or indices.shape[1] != 3
            or not len(indices)
            or indices.dtype.kind not in "iu"
            or indices.min() < 0
            or indices.max() >= len(xyz)
            or (np.diff(np.sort(indices, axis=1), axis=1) == 0).any()
        ):
            raise ValueError("Expected indexed triangles")
        vertex_groups = {}
        for key, values in vertex_weights.items():
            v = np.array(values, dtype=float, copy=True)
            if (
                not isinstance(key, str)
                or not key
                or v.shape != (len(xyz),)
                or not np.all((0 <= v) & (v <= 1))
            ):
                raise ValueError("Expected one finite weight in [0,1] per vertex")
            v.setflags(write=False)
            vertex_groups[key] = v
        labels = dict(face_regions or {})
        for start, stop in labels.values():
            if not 0 <= start < stop <= len(indices):
                raise ValueError("Invalid face region")
        xyz.setflags(write=False)
        indices.setflags(write=False)
        self.vertices = xyz
        self.faces = indices
        self.vertex_weights = MappingProxyType(vertex_groups)
        self.face_regions = MappingProxyType(labels)

    def blend(self, values):
        """Mix vectors or per-vertex vector fields using named influences."""
        if not values:
            raise ValueError("No influences")
        total = sum(self.vertex_weights[k] for k in values)
        if (total <= 0).any():
            raise ValueError("Unweighted vertex in blend")
        result = 0
        for name, value in values.items():
            v = np.asarray(value, dtype=float)
            if (
                v.ndim not in (1, 2)
                or (v.ndim == 2 and len(v) != len(total))
                or not np.isfinite(v).all()
            ):
                raise ValueError("Expected constant or per-vertex vectors")
            result = result + v * (self.vertex_weights[name] / total)[:, None]
        return result

    def displace(self, vertex_group, offset):
        """Apply a masked translation field without modifying the source."""
        delta = np.broadcast_to(np.asarray(offset, dtype=float), self.vertices.shape)
        return WeightedMesh(
            self.vertices + self.vertex_weights[vertex_group][:, None] * delta,
            self.faces,
            self.vertex_weights,
            face_regions=self.face_regions,
        )

    def vertex_normals(self):
        """Compute area-weighted unit normals over all incident regions."""
        a, b, c = self.vertices[self.faces].transpose(1, 0, 2)
        cross = np.cross(b - a, c - a)
        normal = np.zeros_like(self.vertices)
        for corner in self.faces.T:
            np.add.at(normal, corner, cross)
        lengths = np.linalg.norm(normal, axis=1, keepdims=True)
        if (lengths == 0).any():
            raise ValueError("Undefined vertex normal")
        return normal / lengths
