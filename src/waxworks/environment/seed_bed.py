"""Local, independently addressable mineral aggregates and rain response."""

from dataclasses import dataclass

import numpy as np

from waxworks.environment.river_stones import topology


@dataclass(frozen=True)
class GrainBed:
    centers: np.ndarray
    vertices: np.ndarray
    faces: np.ndarray
    albedo: np.ndarray

    @classmethod
    def scatter(cls, patch, seed=246):
        """Metre-scale coordinates. Taper density near the macro patch boundary."""
        rng = np.random.default_rng(seed)
        x, y = rng.uniform(-1, 1, (2, 3400))
        x *= 0.009
        y *= 0.005
        z, clay = patch.sample(x, y)
        radii = 0.000026 + 0.000154 * rng.random(len(x)) ** 3
        fade = np.clip((1 - np.hypot(x / 0.009, y / 0.005)) * 4, 0, 1)
        keep = (rng.random(len(x)) < fade * (1 - 0.93 * clay)) & (
            np.hypot(x + 0.00024, y) > 0.00081 + radii
        )
        chosen = []
        for k in np.flatnonzero(keep):
            if chosen:
                delta = np.hypot(x[chosen] - x[k], y[chosen] - y[k])
                if np.any(delta < 1.18 * (radii[k] + radii[chosen])):
                    continue
            chosen.append(k)
        centers = np.stack((x, y, z), axis=1)[chosen]
        verts, faces = topology(1)
        n = len(chosen)
        local = np.array(verts)[None, :, :] * rng.uniform(
            0.85, 1.12, (n, len(verts), 1)
        )
        local *= radii[chosen, None, None]
        local[:, :, 1] *= rng.uniform(0.58, 1, (n, 1))
        local[:, :, 2] *= rng.uniform(0.52, 0.95, (n, 1))
        angle = rng.uniform(0, 2 * np.pi, (n, 1))
        a, b = local[:, :, 0].copy(), local[:, :, 1].copy()
        local[:, :, 0] = np.cos(angle) * a - np.sin(angle) * b
        local[:, :, 1] = np.sin(angle) * a + np.cos(angle) * b
        vertices = centers[:, None, :] + local
        albedo = np.array([0.38, 0.251, 0.148]) * rng.uniform(0.34, 1.56, (n, 1))
        return cls(centers, vertices, np.asarray(faces), albedo)


def moisture(dose, clay, relief):
    """Dimensionless artistic wetting and washing response to local rain mass."""
    retained = np.maximum(0, dose) * np.clip(1 - 175 * relief, 0.55, 1.6)
    return 1 - np.exp(-retained * (1.15 - 0.57 * clay)), 1 - np.exp(-retained * 0.65)


def mesh_weight(pitch):
    """Blend from filtered material to resolved grains over 8–24 microns."""
    u = np.clip((24e-6 - pitch) / 16e-6, 0, 1)
    return u * u * (3 - 2 * u)
