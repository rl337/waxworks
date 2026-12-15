"""World-space dry mineral surface for Z-up ground. Lengths in metres."""

from dataclasses import dataclass

import numpy as np

from waxworks.environment.grassland import field


@dataclass(frozen=True)
class MineralSurface:
    """Unlit linear reflectance, roughness and filtered bump height."""

    height: np.ndarray
    albedo: np.ndarray
    roughness: np.ndarray

    def with_clay(self, weight):
        """Blend compact exposed earth into loose mineral dust via vertex paint."""
        w = np.clip(weight, 0, 1)
        packed = np.array([0.245, 0.127, 0.061]) + 0.22 * (
            self.albedo - [0.42, 0.273, 0.158]
        )
        return MineralSurface(
            self.height * (1 - 0.94 * w),
            self.albedo + (packed - self.albedo) * w[..., None],
            self.roughness + (0.79 - self.roughness) * w,
        )

    def normals(self, ground, pitch):
        """Sample a grid whose rows run south and columns run east."""
        south, east = np.gradient(ground + self.height, pitch)
        n = np.stack((-east, south, np.ones_like(east)), axis=-1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


def dust(x, y, footprint, seed=246):
    """Filter successive mineral scales towards their average at distance."""
    if np.any(np.asarray(footprint) <= 0):
        raise ValueError("Expected positive pixel footprint")

    # Rotate and translate each octave to avoid aligned grooves at the origin.
    def noise(scale, k):
        a = k * 2.39996
        c, s = np.cos(a), np.sin(a)
        return field(
            c * x + s * y + 0.371 * scale,
            c * y - s * x + 0.733 * scale,
            scale,
            seed + k,
        )

    clay = noise(0.047, 1) * 0.55 + noise(0.012, 2) * 0.3
    height = np.zeros_like(clay)
    tint = clay * 0.17
    grit = np.zeros_like(clay)
    for k, scale in enumerate(
        (0.0048, 0.0017, 0.00061, 0.00022, 0.000081, 0.000029, 0.000010, 0.0000036), 3
    ):
        weight = np.clip(scale / footprint - 0.75, 0, 1)
        if not np.any(weight):
            break
        n = noise(scale, k)
        m = noise(scale * 0.72, k + 27)
        # Sparse rounded crumbs emerge from a continuous packed matrix.
        f = np.clip((n + 0.36 * m - 0.58) / 0.36, 0, 1)
        cap = f * (2 - f)
        height += (
            scale
            * weight
            * (
                (0.021 if k < 5 else 0.045) * (n + 0.62 * m)
                + cap * (0.042 if k < 5 else 0.112)
            )
        )
        tint += weight * (0.057 * m + 0.044 * n + cap * (0.34 * m - 0.09))
        grit += weight * cap
    for k, scale in enumerate(
        (
            0.0029,
            0.0011,
            0.00058,
            0.00039,
            0.00024,
            0.00016,
            0.00010,
            0.000066,
            0.00004,
            0.000025,
            0.000015,
            0.000009,
        ),
        70,
    ):
        weight = np.clip(scale / footprint * 0.36 - 0.84, 0, 1)
        if not np.any(weight):
            break
        angle = k * 2.4
        u = (np.cos(angle) * x + np.sin(angle) * y) / scale + 0.314
        v = (np.cos(angle) * y - np.sin(angle) * x) / scale + 0.625
        i, j = np.floor(u), np.floor(v)
        # Jitter bounded grains inside independently rotated cells.
        key = (
            i.astype(np.int64) * 73856093
            + j.astype(np.int64) * 19349663
            + (seed + k) * 83492791
        ) & 0xFFFFFFFF

        def rand(n):
            a = (key + n * 2654435761) & 0xFFFFFFFF
            a = ((a ^ (a >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
            return ((a ^ (a >> 16)) * 0x45D9F3B & 0xFFFFFFFF) / 4294967296

        radius = (0.052 if k < 72 else 0.111) + 0.19 * rand(1) ** 1.45
        a = (u - i - 0.5 - (rand(2) - 0.5) * (0.96 - 2 * radius)) / radius
        b = (v - j - 0.5 - (rand(3) - 0.5) * (0.96 - 2 * radius)) / radius
        power = 1.65 + rand(4) * 1.42
        dist = abs(a) ** power + abs(b * (1 + 0.8 * rand(5))) ** power
        dome = (
            np.maximum(0, 1 - dist) ** 0.66
            * weight
            * (rand(6) < min(1, 0.35 + 0.15 * (k - 70)))
        )
        height += dome * radius * scale * (0.26 + 0.46 * rand(7))
        tint += dome**0.5 * (1.46 * rand(8) - 0.71)
        grit += dome
    albedo = np.clip(
        np.array([0.42, 0.273, 0.158]) * (1 + tint[..., None]), 0.015, 0.92
    )
    return MineralSurface(
        height, albedo, np.clip(0.94 - 0.14 * grit + 0.035 * clay, 0.55, 1)
    )
