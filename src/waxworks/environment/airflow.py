"""Seeded gust volumes following curved paths above the terrain, in mm."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Gust:
    birth: float
    lifetime: float
    reach: float
    offset: float
    bend: float
    slope: float
    radii: tuple[float, float, float]
    height: float
    strength: float

    def sample(self, t):
        """Position, horizontal path tangent and strength at absolute time."""
        age = (t - self.birth) / self.lifetime
        if not 0 < age < 1:
            return None
        s = 2 * age - 1
        y = self.offset + self.reach * (self.slope * s + self.bend * s * (1 - s * s))
        dy = self.slope + self.bend * (1 - 3 * s * s)
        direction = np.array([1.0, dy]) / np.hypot(1.0, dy)
        return (
            (self.reach * s, y, self.height * (1 - 0.4 * s * s)),
            direction,
            self.strength * np.sin(np.pi * age) ** 2,
        )


class Airflow:
    """Three nested velocity fields. Relative height follows the local ground."""

    cells = 97
    scales = (16000.0, 1500.0, 160.0)

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        self.paths = []
        for radius, duration, number in zip(self.scales, (12, 6, 3.4), (92, 172, 260)):
            paths = []
            for _ in range(number):
                paths.append(
                    Gust(
                        rng.uniform(-duration, 74),
                        duration * rng.uniform(0.72, 1.45),
                        radius * 1.35,
                        radius * rng.uniform(-0.93, 0.93),
                        rng.uniform(-0.85, 0.85),
                        rng.uniform(-0.41, 0.68),
                        (
                            radius * rng.uniform(0.12, 0.45),
                            radius * rng.uniform(0.14, 0.51),
                            rng.uniform(14, 82),
                        ),
                        rng.uniform(3, 29),
                        rng.uniform(0.45, 1.1),
                    )
                )
            self.paths.append(paths)

    def grid(self, t):
        # Ease back into real time as the camera approaches the raceme.
        dt = max(0, t - 104)
        time = t - 48 - 0.84 * (dt - 2 * (1 - np.exp(-dt / 2)))
        fields = np.zeros((3, 2, self.cells, self.cells, 2), "f")
        for grid, radius, paths in zip(fields, self.scales, self.paths):
            a = np.linspace(-radius, radius, self.cells)
            for path in paths:
                state = path.sample(time)
                if state is None:
                    continue
                (x, y, z), direction, power = state
                rx, ry, rz = path.radii
                ix = slice(*np.searchsorted(a, [x - rx, x + rx]))
                iy = slice(*np.searchsorted(a, [y - ry, y + ry]))
                horizontal = ((a[ix] - x) / rx) ** 2 + ((a[iy, None] - y) / ry) ** 2
                for layer, h in zip(grid, (6, 35)):
                    weight = np.maximum(0, 1 - horizontal - ((h - z) / rz) ** 2) ** 2
                    layer[iy, ix] += weight[..., None] * power * direction
        return fields
