"""Deterministic ground and annual plant placement in metres, Z up."""

from dataclasses import dataclass

import numpy as np


def _smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def field(x, y, spacing, seed):
    """Continuous value noise with shared lattice corners across tiles."""
    u, v = x / spacing, y / spacing
    i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    a, b = _smooth(u - i), _smooth(v - j)

    def value(i, j):
        n = (i * 73856093 ^ j * 19349663 ^ seed * 83492791) & 0xFFFFFFFF
        n = ((n ^ (n >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
        n = ((n ^ (n >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
        return (n ^ (n >> 16)) / 2147483648.0 - 1

    return (1 - b) * ((1 - a) * value(i, j) + a * value(i + 1, j)) + b * (
        (1 - a) * value(i, j + 1) + a * value(i + 1, j + 1)
    )


@dataclass(frozen=True)
class PlantSite:
    identity: str
    species: str
    xyz: tuple[float, float, float]
    heading: float
    emergence_day: float
    scale: float

    def age(self, day):
        """Days relative to emergence, including the pre-emergence interval."""
        return day - self.emergence_day


@dataclass(frozen=True)
class Grassland:
    """Fictional foothill bench with an explicit seed and a fork in the clay."""

    seed: int = 246
    stone: tuple[float, float, float, float] = (0.024, 0.009, 0.015, 0.010)
    species = ("pimpernel", "draba", "aira", "poa")

    def height(self, x, y):
        """Elevation in metres including the hollow and distant stepped ridges."""
        x, y = np.asarray(x), np.asarray(y)
        r = np.hypot(x, y)
        h = 0.004 * np.sin(x * 0.55) + 0.007 * np.sin(y * 0.75)
        for k, (size, amp) in enumerate(
            (
                (480, 52),
                (120, 9),
                (32, 1.1),
                (6, 0.16),
                (0.8, 0.029),
                (0.13, 0.004),
                (0.018, 0.00065),
            )
        ):
            h = h + amp * field(x, y, size, self.seed + k) * _smooth(r / (size * 1.8))
        saddle = 1 - 0.57 * np.exp(-(((x - 0.07 * y) / 550) ** 2))
        h += saddle * (75 * _smooth((y - 650) / 630) + 245 * _smooth((y - 1550) / 1000))
        h -= 0.013 * np.exp(-((r / 0.29) ** 2))
        # Continuous distance to the main fissure and a branching half-line.
        offset = 0.0018 * np.sin(128 * y) + 0.00042 * np.sin(610 * y)
        u = x - offset
        branch = np.maximum(0, (0.66 * u + y) / (1 + 0.66**2))
        crack = np.minimum(abs(u + 0.24 * y), np.hypot(u - 0.66 * branch, y - branch))
        return h - 0.0014 * np.exp(-((crack / 0.0012) ** 2) - (r / 0.09) ** 2)

    def habitat(self, x, y):
        """Relative retention and establishment probability, independent of light."""
        x, y = np.asarray(x), np.asarray(y)
        low = field(x, y, 14, self.seed + 9)
        seams = field(x, y, 2.1, self.seed + 10)
        stone = field(x, y, 0.39, self.seed + 11)
        retention = np.clip(0.58 + 0.34 * low + 0.28 * seams - 0.12 * stone, 0, 1)
        cover = _smooth((retention - 0.13) / 0.49) * (
            1 - 0.87 * _smooth((stone - 0.32) / 0.53)
        )
        return retention, cover

    def mesh(self, i, j, segments=32):
        """Indexed one-metre tile. Adjacent tiles share their boundary samples."""
        if segments < 1:
            raise ValueError("Positive subdivision count required")
        t = np.linspace(0, 1, segments + 1)
        x, y = np.meshgrid(i + t, j + t)
        vertices = np.stack((x, y, self.height(x, y)), axis=-1).reshape(-1, 3)
        a = np.arange(len(vertices)).reshape(x.shape)[:-1, :-1].reshape(-1, 1)
        n = segments + 1
        return vertices, (a + [0, 1, n, n, 1, n + 1]).reshape(-1, 3)

    def plants(self, i, j):
        """Half-open metre tile with stable candidate IDs even after thinning."""
        rng = np.random.default_rng([self.seed, i % 2**32, j % 2**32])
        x, y, keep, kind, heading, delay, scale = rng.random((7, 1800))
        x += i
        y += j
        water, cover = self.habitat(x, y)
        sx, sy, rx, ry = self.stone
        free = ((x - sx) / (rx + 0.003)) ** 2 + ((y - sy) / (ry + 0.003)) ** 2 > 1
        ids = np.flatnonzero((keep < cover) & free & (np.hypot(x, y) > 0.012))
        if i == j == 0:
            yield PlantSite(
                "hero",
                "pimpernel",
                (0.0, 0.0, float(self.height(0.0, 0.0))),
                0.37,
                1.6,
                1.0,
            )
        for k, z in zip(ids, self.height(x[ids], y[ids])):
            species = self.species[np.searchsorted([0.065, 0.18, 0.62], kind[k])]
            yield PlantSite(
                f"{i}/{j}/{k}",
                species,
                (float(x[k]), float(y[k]), float(z)),
                float(heading[k] * 2 * np.pi),
                float(0.95 + delay[k] * 2 + 2 * (1 - water[k])),
                float(0.68 + 0.59 * scale[k]),
            )

    def landmarks(self):
        """Return worn stone and intact hero coat triangles, in world metres."""
        from waxworks.environment.pimpernel import coat
        from waxworks.environment.river_stones import pebble

        sx, sy, rx, ry = self.stone
        mesh, _ = pebble(self.seed, rx, 4)
        v = np.asarray(mesh.vertices)
        v -= (v.max(0) + v.min(0)) / 2
        v *= np.array([rx, ry, 0.006]) / v.max(0)
        v += [sx, sy, self.height(sx, sy) + 0.002]
        hero = next(self.plants(0, 0))
        shell = np.concatenate([coat(0, k)[1] for k in (-1, 1)]) * 0.001
        c, s = np.cos(hero.heading), np.sin(hero.heading)
        shell = shell @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        x, y, z = shell.reshape(-1, 3).T
        shell[:, :, 2] += np.max(self.height(x, y) - z)
        return v[np.asarray(mesh.triangles)], shell
