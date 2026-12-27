"""Bend a straight Z-axis weighted mesh along a sampled guide curve."""

import numpy as np

from waxworks.mesh_preview.weighted_mesh import WeightedMesh


class CurveDeformer:
    """Bind by rest height once. Pose from absolute curve samples in any order.

    Each unique rest height maps to one curve sample, from the lowest Z to the
    highest. Sample indices stay attached as individual intervals grow. The
    anchor fixes roll, with minimal rotation transported in both directions.
    """

    def __init__(self, mesh, *, anchor=0, up_vector=(0.0, 1.0, 0.0)):
        self.rest_mesh = mesh
        self.rest_heights, self.sample_indices = np.unique(
            mesh.vertices[:, 2], return_inverse=True
        )
        self.sample_indices = self.sample_indices.reshape(-1)
        self.anchor = anchor
        self.up_vector = np.array(up_vector, dtype=float)
        if (
            len(self.rest_heights) < 2
            or type(anchor) is not int
            or not 0 <= anchor < len(self.rest_heights)
        ):
            raise ValueError("Invalid anchor or insufficient rest heights")
        if (
            self.up_vector.shape != (3,)
            or not np.isfinite(self.up_vector).all()
            or not np.linalg.norm(self.up_vector)
        ):
            raise ValueError("Expected a finite nonzero reference direction")
        self.up_vector /= np.linalg.norm(self.up_vector)

    def parallel_transport_frames(self, guide_curve):
        """Return local X, Y and tangent axes at each sampled curve point."""
        p = np.asarray(guide_curve, dtype=float)
        if p.shape != (len(self.rest_heights), 3) or not np.isfinite(p).all():
            raise ValueError("Supply one finite XYZ position per curve sample")
        delta = np.diff(p, axis=0)
        lengths = np.linalg.norm(delta, axis=1, keepdims=True)
        if np.any(lengths < 1e-12):
            raise ValueError("Coincident curve samples")
        unit = delta / lengths
        tangents = np.vstack((unit[0], unit[:-1] + unit[1:], unit[-1]))
        norms = np.linalg.norm(tangents, axis=1, keepdims=True)
        if np.any(norms < 1e-8):
            raise ValueError("Curve reverses at a curve sample")
        tangents /= norms
        x = np.empty_like(p)
        k = self.anchor
        x[k] = np.cross(self.up_vector, tangents[k])
        if np.linalg.norm(x[k]) < 1e-8:
            raise ValueError("Roll reference parallel to anchor tangent")
        x[k] /= np.linalg.norm(x[k])
        for step, end in ((1, len(p)), (-1, -1)):
            for i in range(k + step, end, step):
                j = i - step
                a, b = tangents[j], tangents[i]
                divisor = 1 + np.dot(a, b)
                if divisor < 1e-10:
                    raise ValueError("Ambiguous curve transport")
                x[i] = x[j] - (a + b) * (np.dot(x[j], b) / divisor)
        return x, np.cross(tangents, x), tangents

    def deform(self, guide_curve, cross_section_scale=1.0):
        """Scale cross sections independently of longitudinal stretch."""
        x, y, _ = self.parallel_transport_frames(guide_curve)
        cross_section_scale = np.broadcast_to(
            np.asarray(cross_section_scale, dtype=float), self.rest_heights.shape
        )
        if not np.isfinite(cross_section_scale).all() or np.any(
            cross_section_scale <= 0
        ):
            raise ValueError("Cross-section scales must be positive and finite")
        u, v = self.rest_mesh.vertices[:, :2].T
        ids = self.sample_indices
        pos = (
            np.asarray(guide_curve)[ids]
            + (u[:, None] * x[ids] + v[:, None] * y[ids])
            * cross_section_scale[ids, None]
        )
        return WeightedMesh(
            pos,
            self.rest_mesh.faces,
            self.rest_mesh.vertex_weights,
            face_regions=self.rest_mesh.face_regions,
        )
