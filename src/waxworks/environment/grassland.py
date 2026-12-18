"""Deterministic ground and annual plant placement in metres, Z up."""

from dataclasses import dataclass

import numpy as np

from waxworks.environment.plant_detail import MeadowPlant
from waxworks.models.detail import AdaptableDetailObject, FullDetailObject
from waxworks.models.exhibition import Exhibit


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


def seams(x, y, scale):
    """Distance to warped Voronoi boundaries, with irregular cell centres."""
    u = (
        x / scale
        + 0.36
        + 0.08 * np.sin(y * 6 / scale)
        + 0.025 * np.sin(x * 23 / scale + y * 16 / scale)
    )
    v = (
        y / scale
        + 0.41
        + 0.07 * np.sin(x * 7 / scale)
        + 0.018 * np.sin(y * 28 / scale - x * 13 / scale)
    )
    i, j = np.floor(u), np.floor(v)
    first = second = np.full_like(u, 8.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            phase = (i + a) * 19.73 + (j + b) * 47.52
            d = (u - i - a - 0.48 - 0.29 * np.sin(phase)) ** 2 + (
                v - j - b - 0.45 - 0.31 * np.sin(phase * 2.32)
            ) ** 2
            second = np.minimum(second, np.maximum(first, d))
            first = np.minimum(first, d)
    return np.sqrt(second) - np.sqrt(first)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class CreviceMesh(FullDetailObject):
    """Rectilinear Z-up triangle patch with a paintable hard-clay channel."""

    vertices: np.ndarray
    faces: np.ndarray
    clay: np.ndarray
    shape: tuple[int, int]

    def sample(self, x, y):
        """Interpolate height and vertex paint on the same triangle diagonal."""
        rows, cols = self.shape

        def coordinate(axis, value):
            i = np.clip(np.searchsorted(axis, value) - 1, 0, len(axis) - 2)
            return i + (value - axis[i]) / (axis[i + 1] - axis[i])

        u = coordinate(self.vertices[:cols, 0], x)
        v = coordinate(self.vertices[::cols, 1], y)
        if np.any(
            (u < -1e-8) | (v < -1e-8) | (u > cols - 1 + 1e-8) | (v > rows - 1 + 1e-8)
        ):
            raise ValueError("Outside crevice mesh")
        i = np.clip(np.floor(u).astype(int), 0, cols - 2)
        j = np.clip(np.floor(v).astype(int), 0, rows - 2)
        a, b = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        k = j * cols + i

        def interpolate(values):
            return (
                values[k] * np.maximum(0, 1 - a - b)
                + values[k + 1] * np.minimum(a, 1 - b)
                + values[k + cols] * np.minimum(b, 1 - a)
                + values[k + cols + 1] * np.maximum(0, a + b - 1)
            )

        return interpolate(self.vertices[:, 2]), interpolate(self.clay)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class PlantSite(AdaptableDetailObject):
    identity: str
    species: str
    xyz: tuple[float, float, float]
    heading: float
    emergence_day: float
    scale: float
    fertility: float = 0.5

    @property
    def detail_profile(self):
        if self.species == "poppy":
            from waxworks.environment.california_poppy import Poppy

            return Poppy.detail_profile
        return MeadowPlant.detail_profile

    def age(self, day):
        """Days relative to emergence, including the pre-emergence interval."""
        return day - self.emergence_day


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Grassland(FullDetailObject):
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
        depth, _ = self.fracture(x, y)
        return h - depth

    def fracture(self, x, y, *, moisture=0.0, clay_fraction=0.35, crust_mm=1.72):
        """Depth and clay exposure at a weathered Y-shaped fracture."""
        # Study response only. Keep the dry rest surface for collision and
        # route water on that surface before sampling a wetted section.
        if not (0 <= moisture <= 1 and 0 <= clay_fraction <= 1 and 0.5 <= crust_mm <= 3):
            raise ValueError("Invalid soil section")
        closure = moisture * clay_fraction
        # Millimetres in the local hollow. Anchor both branches to the seed.
        x, y = x * 1000, y * 1000

        def jag(t):
            return 2 / np.pi * np.arcsin(np.sin(t))

        u = (
            x
            - 1.25 * jag(0.27 * y)
            - 0.46 * jag(0.93 * y)
            - 0.13 * jag(3.37 * y)
            - 0.034 * jag(11 * y)
        )
        t = np.maximum(0, (0.66 * u + y) / (1 + 0.66**2))
        gap = np.minimum(abs(u + 0.24 * y), np.hypot(u - 0.66 * t, y - t))
        rim = (
            0.68
            + 0.17 * np.sin(0.42 * y)
            + 0.09 * np.sin(1.9 * y)
            + 0.045 * np.sin(5 * x + 4 * y)
        )
        rim *= 1 - 0.42 * closure
        wall = _smooth((rim - gap) / (0.235 + 0.15 * closure))
        reach = np.exp(-((np.hypot(x, y) / 90) ** 2))
        depth = reach * (
            (crust_mm + 0.21 * np.sin(0.6 * y)) * wall * (1 - 0.35 * closure)
            - 0.09 * (1 - 0.75 * moisture) * np.exp(-(((gap - rim - 0.21) / 0.45) ** 2))
        )
        width = (
            3.5 + 1.3 * np.sin(0.47 * x + 0.38 * y) + 0.66 * np.sin(1.3 * y - 0.8 * x)
        )
        clay = (
            reach
            * (1 - _smooth((gap - rim) / width))
            * (0.32 + 0.68 * _smooth((gap - rim + 0.32) / 0.24))
        )
        return depth * 0.001, clay

    def crevice(self):
        """Refine the same connected grid down to five micrometres at the seed."""

        def axis(inner, middle, outer):
            positive = (
                np.r_[0:inner:5, inner:middle:20, middle : outer + 1 : 100] * 1e-6
            )
            return np.r_[-positive[:0:-1], positive]

        xs = axis(2000, 8000, 45000)
        ys = axis(1200, 5200, 25500)
        shape = len(ys), len(xs)
        vertices = np.empty((*shape, 3))
        clay = np.empty(shape, dtype=np.float32)
        for start in range(0, len(ys), 64):
            rows = slice(start, start + 64)
            x, y = np.meshgrid(xs, ys[rows])
            vertices[rows] = np.stack((x, y, self.height(x, y)), axis=-1)
            clay[rows] = self.fracture(x, y)[1]
        n = len(xs)
        k = np.arange(clay.size, dtype=np.int32).reshape(shape)[:-1, :-1].reshape(-1, 1)
        faces = (k + np.array([0, 1, n, n, 1, n + 1], dtype=np.int32)).reshape(-1, 3)
        return CreviceMesh(vertices.reshape(-1, 3), faces, clay.ravel(), shape)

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

    def basin(self, x, y, water):
        # Local depressions retain water preferentially.
        hollow = (
            field(x, y, 0.48, 82)
            + 0.48 * field(x, y, 0.137, 64)
            + 0.17 * field(x, y, 0.023, 19)
        )
        # Blend into broader depressions before fine pools fall below pixel size.
        far = np.clip((np.hypot(x, y) - 1.8) / 6, 0, 1)
        broad = field(x, y, 3.7, 31) + 0.45 * field(x, y, 1.35, 47)
        hollow += far * (broad - hollow)
        pool = np.clip(3.5 * (hollow + 0.55 * water - 0.6), 0, 1)
        return pool

    def fertility(self, x, y):
        """Art-directed nutrient retention in clay seams and rain basins."""
        water, _ = self.habitat(x, y)
        r = np.hypot(x, y)
        basin = self.basin(x, y, water) * _smooth((r - 0.123) / 0.17)
        channel = self.fracture(x, y)[1]
        for scale in (0.032, 0.188):
            near = 1 - _smooth(seams(np.asarray(x), np.asarray(y), scale) / 0.28)
            channel = np.maximum(
                channel,
                near * _smooth((r / scale - 0.093) * 7) * _smooth((18 - r / scale) / 8),
            )
        soil = (
            0.05
            + 0.47 * water
            + 0.28 * field(x, y, 0.87, self.seed + 13)
            + 0.12 * field(x, y, 6, self.seed + 14)
        )
        return np.clip(soil + 0.45 * basin + 0.46 * channel, 0, 1)

    def poppy_probability(self, x, y):
        """Recruit on lean soil, with fewer survivors on depleted or saturated sites."""
        richness = self.fertility(x, y)
        water, _ = self.habitat(x, y)
        return (
            _smooth((richness - 0.04) / 0.11)
            * _smooth((0.43 - richness) / 0.20)
            * _smooth((water - 0.10) / 0.24)
            * _smooth((0.95 - water) / 0.21)
        )

    def plants(self, i, j):
        """Half-open metre tile with stable candidate IDs even after thinning."""
        rng = np.random.default_rng([self.seed, i % 2**32, j % 2**32])
        x, y, keep, kind, heading, delay, scale = (
            rng.random((3, 7, 1800)).transpose(1, 0, 2).reshape(7, -1)
        )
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
        richness = self.fertility(x, y)
        for k, z in zip(ids, self.height(x[ids], y[ids])):
            species = ("draba", "pimpernel", "aira", "poa")[
                np.searchsorted([0.31, 0.55, 0.79], kind[k])
            ]
            yield PlantSite(
                f"{i}/{j}/{k}",
                species,
                (float(x[k]), float(y[k]), float(z)),
                float(heading[k] * 2 * np.pi),
                float(
                    0.65
                    + delay[k] ** 1.35 * 3.45
                    + 1.85 * (1 - richness[k])
                    + 0.95 * (1 - water[k])
                ),
                float((0.83 + 0.35 * scale[k]) * (0.71 + 0.59 * richness[k])),
                float(richness[k]),
            )

    def landmarks(self, patch=None):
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
        ground = self.height(x, y) if patch is None else patch.sample(x, y)[0]
        shell[:, :, 2] += np.max(ground - z)
        return v[np.asarray(mesh.triangles)], shell
