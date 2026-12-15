"""California poppy study. Geometry in millimetres, season in days, visits in seconds."""

from dataclasses import dataclass
from math import cos, exp, pi, sin, sqrt

import numpy as np

from waxworks.environment.bumblebee import oval, pitch, sheet, tube
from waxworks.environment.pimpernel import ramp

UP = np.array([0.0, 0.0, 1.0])
GREEN = np.array([0.071, 0.205, 0.115])
GOLD = np.array([1.0, 0.32, 0.007])


@dataclass(frozen=True)
class Peduncle:
    length_mm: float = 136.3
    radius_mm: float = 1.14
    lean: float = 0.35
    modulus_pa: float = 5.0e7
    mass_kg: float = 0.00026
    eccentricity_mm: float = 6
    damping: float = 0.41

    def __post_init__(self):
        if (
            not all(np.isfinite(list(vars(self).values())))
            or min(self.length_mm, self.radius_mm, self.modulus_pa, self.mass_kg) <= 0
            or not 0 < self.damping < 1
        ):
            raise ValueError("Invalid stem dimensions, load or damping")

    @property
    def rigidity(self):
        return self.modulus_pa * pi * (self.radius_mm * 0.001) ** 4 / 4

    def response(self, t):
        # First-mode approximation with an effective moving floral mass.
        w = sqrt(
            3
            * self.rigidity
            / ((self.length_mm * 0.001) ** 3 * (self.mass_kg + 0.00053))
        )
        b = w * sqrt(1 - self.damping**2)

        def step(u):
            if u <= 0:
                return 0.0
            return 1 - exp(-self.damping * w * u) * (
                cos(b * u) + self.damping * w / b * sin(b * u)
            )

        return step(t - 16.1) - step(t - 21.1)

    def frame(self, t, tip):
        # Euler-Bernoulli slope for tip force and moment. Integrate unit
        # tangents so the arc cannot stretch as the corolla descends.
        length = self.length_mm * 0.001
        force = self.mass_kg * 9.81 * self.response(t)

        def angle(u):
            return (
                force
                * length
                / self.rigidity
                * (
                    sin(self.lean) * length * u * (1 - u / 2)
                    + self.eccentricity_mm * 0.001 * u
                )
            )

        u = (np.arange(48) + 0.5) / 48
        theta = self.lean + angle(u)
        delta = np.c_[-np.sin(theta), np.zeros(48), np.cos(theta)] * self.length_mm / 48
        base = tip - self.length_mm * np.array([-sin(self.lean), 0, cos(self.lean)])
        path = base + np.vstack([np.zeros(3), delta.cumsum(0)])
        return path, pitch(-angle(1.0))


@dataclass(frozen=True)
class Poppy:
    seed: int
    length: float
    breadth: float
    elevation: float
    yellow: float
    patch: float
    stamens: int
    bloom_day: float

    @classmethod
    def sample(cls, seed):
        rng = np.random.default_rng(seed)
        return cls(
            seed,
            rng.uniform(20, 33),
            rng.uniform(0.97, 1.14),
            rng.uniform(0.36, 0.86),
            rng.uniform(0.21, 0.63),
            rng.uniform(0.26, 0.58),
            int(rng.choice([22, 28, 34])),
            rng.uniform(115, 144),
        )

    def flower(self, age=1.0, light=1.0, detail=True):
        """Age relative to first opening. The cap drops before the daily cycles."""
        rng = np.random.default_rng(self.seed)
        ripen = ramp(age, 10, 28)
        split = ramp(age, 30, 30.3)
        grown = ramp(age, -12, -0.1)
        if grown <= 0:
            return
        green = GREEN * (1 - ripen) + np.array([0.34, 0.18, 0.041]) * ripen
        yield tube(
            "receptacle",
            [[0, 0, -3.6], [0, 0, -1], [0, 0, -0.6], [0, 0, 0]],
            np.array([0.85, 1.65, 2.9, 2.8]) * grown,
            green,
            14 if detail else 6,
        )
        if age < 0.22:
            fall = ramp(age, 0.015, 0.24)
            lift = ramp(age, -0.12, 0.04)
            # A single detachable hood of two fused sepals.
            z = np.array([0, 3, 9, 14, 17, 19]) * grown
            path = np.c_[np.zeros((6, 2)), z] @ pitch(fall * 2.6) + [
                fall * 22,
                0,
                lift * 15 + fall * (34 - 204 * fall),
            ]
            yield tube(
                "calyptra",
                path,
                np.array([2.55, 2.6, 2.12, 1.47, 0.65, 0.08]) * grown,
                np.array([0.152, 0.249, 0.14]),
                14,
            )
        if age < -0.12:
            return
        if age < 5.4:
            opening = ramp(age, 0.055, 0.49) * (0.04 + 0.96 * ramp(light, 0.13, 0.82))
            for i in range(4):
                inner = i % 2
                u = np.linspace(0.001, 1, 30 if detail else 5)[:, None]
                w = np.linspace(-1, 1, 57 if detail else 10)[None, :]
                drop = ramp(age, 4.4 + 0.16 * i, 4.9 + 0.16 * i)
                theta = i * pi / 2 + 0.28 + rng.uniform(-0.065, 0.065)
                a = (
                    theta
                    + w * (0.94 + (0.13 + 0.04 * inner) * u) * self.breadth
                    + 0.54 * (1 - opening) * u
                )
                arc = self.length * (1 - 0.055 * inner) * rng.uniform(0.93, 1.06) * u
                arc *= 0.48 + 0.52 * ramp(age, -0.12, 0.42)
                arc = arc * (
                    1
                    - 0.31 * w**4
                    + 0.023 * u * np.sin(8 * w + i)
                    + 0.01 * u * np.sin(22 * w + 3 * i)
                )
                slope = (
                    self.elevation
                    + 0.115 * inner
                    + 0.14 * w * w
                    + 0.065 * (1 - u)
                    + 0.105 * u**2
                    + rng.uniform(-0.08, 0.08)
                )
                slope = 1.553 * (1 - opening) + opening * slope
                r = 1.52 + arc * np.cos(slope) + 0.65 * inner * (1 - opening)
                z = arc * np.sin(slope) + opening * u * u * (
                    0.23 * np.sin(14 * w + i)
                    + 0.14 * np.sin(29 * w + i)
                    + 0.42 * np.sin(5 * w + i)
                )
                pts = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
                if drop:
                    pts = pts @ pitch(1.6 * drop) + [
                        30 * drop * cos(theta),
                        30 * drop * sin(theta),
                        -135 * drop**2,
                    ]
                band = np.clip(
                    (u - self.patch + 0.025 * np.sin(9 * w + i)) / 0.46 + 0.5, 0, 1
                )
                color = np.stack(
                    [
                        0.81 + 0.09 * band,
                        0.092 + band * (self.yellow - 0.092),
                        0.004 + 0.018 * band,
                    ],
                    -1,
                )
                color *= (1 + 0.021 * np.sin(37 * w) + 0.012 * np.sin(64 * w + i))[
                    ..., None
                ]
                yield sheet("petal", pts, color, "flower", False)
            if detail and age < 4.8:
                for j in range(self.stamens):
                    ring = 0 if j < 4 else 1 + (j - 4) // 6
                    a = (j if not ring else j - 4) * 2 * pi / (
                        6 if ring else 4
                    ) + ring * 0.49
                    axis = np.array([cos(a), sin(a), 0])
                    radial = axis * (0.9 + opening * (0.72 + ring * 0.61))
                    end = radial + UP * rng.uniform(2.3, 4.5)
                    yield tube(
                        "filament", [axis, radial * 0.8 + UP * 2, end], 0.115, GOLD, 5
                    )
                    for sign in [-1, 1]:
                        yield oval(
                            "anther",
                            end
                            + UP * 1.25
                            + axis * 0.38
                            + sign * np.cross(axis, UP) * 0.13,
                            [0.19, 0.19, 1.48],
                            [1, 0.48 + 0.18 * sin(j) ** 2, 0.015],
                            detail=4,
                            axes=(
                                UP * 0 + [1, 0, 0],
                                UP * 0 + [0, 1, 0],
                                UP + axis * 0.28,
                            ),
                        )
        if not detail:
            if age >= 5.4:
                yield tube(
                    "capsule", [UP * 0, UP * (5 + 49 * ramp(age, 4, 19))], 1.2, green, 5
                )
                return
            yield oval("heart", UP * 1.5, [3, 3, 2], GOLD, detail=3)
            return
        height = 5 + 49 * ramp(age, 4, 19)
        z = np.linspace(0, height, 25)
        for sign in [-1, 1]:
            a = np.linspace(0, pi, 9)[None, :]
            radius = (0.78 + 0.54 * ramp(age, 4, 14)) * (1 - 0.32 * (z / height) ** 4)[
                :, None
            ]
            x = (
                sign * radius * np.sin(a)
                + (1 + sign) * split * height * 0.33 * (1 - z[:, None] / height) ** 2
            )
            yield sheet(
                "valve",
                np.stack([x, radius * np.cos(a), z[:, None] + 0 * a], -1),
                green,
                "flower",
                False,
            )
        for j in range(4):
            axis = np.array([cos(j * pi / 2), sin(j * pi / 2), 0])
            length = (4 if j % 2 else 6) * (1 - 0.82 * ripen)
            yield tube(
                "stigma",
                [
                    UP * height,
                    UP * (height + length * 0.8) + axis * 0.9,
                    UP * (height + length * 0.67) + axis * (0.65 * length),
                ],
                0.17,
                green if ripen > 0.5 else GOLD,
                5,
            )
        if age >= 30:
            for i in range(32):
                dt = age - 30 - i * 0.007
                if dt < 0:
                    continue
                x = 0.5 + dt * (54 + 32 * sin(3 * i))
                pos = np.array(
                    [x, 14 * dt * sin(i), 2 + 1.53 * i + dt * 26 - 670 * dt**2]
                )
                if pos[2] > -130:
                    yield oval(
                        "seed", pos, [0.79, 0.75, 0.8], [0.048, 0.029, 0.018], detail=3
                    )

    def plant(self, day, light=1.0, detail=True):
        """A spring cohort measured from wetting, with overlapping lateral shoots."""
        age = day - self.bloom_day
        emerge = ramp(day, 5, 12)
        if not emerge:
            return
        dry = ramp(age, 12, 38)
        green = GREEN * (1 - dry) + np.array([0.46, 0.26, 0.071]) * dry
        scale = emerge * (1 - ramp(day, 22, 45))
        yield tube("hypocotyl", [-UP * 1.8, UP * 2 * emerge], 0.43 * emerge, green, 6)
        if scale > 0:
            for sign in [-1, 1]:
                spread = ramp(day, 5, 11)
                fork = (
                    np.array([8 * sign * spread, 0, 10 - 5 * spread]) * scale
                    + UP * 2 * emerge
                )
                yield tube("cotyledon", [UP * 2 * emerge, fork], 0.45 * scale, green, 5)
                for side in [-1, 1]:
                    yield tube(
                        "cotyledon lobe",
                        [
                            fork,
                            fork
                            + np.array(
                                [9 * sign * spread, side * 2 * spread, 9 - 7 * spread]
                            )
                            * scale,
                        ],
                        np.array([0.55, 0.22]) * scale,
                        green,
                        5,
                    )
        vigor = 0.80 + 0.20 * sin(self.seed * 1.47)
        for i in range(18 + int(10 * vigor)):
            size = (19 + min(i, 11) * 9) * ramp(day, 10 + i * 2.8, 26 + i * 3.6)
            size *= (0.73 + 0.27 * vigor) * (0.92 + 0.12 * sin(i * 3.74))
            if size > 0.01:
                yield from divided_leaf(
                    UP * emerge * 2,
                    i * 2.4 + self.seed,
                    size,
                    green * (0.83 + 0.22 * sin(i * 1.64) + 0.16 * i / 28),
                    2 + min(i // 2, 3),
                )
        bolt = ramp(age, -55, -2)
        if bolt <= 0:
            return
        tip = np.array([9, 0, 128]) * bolt
        yield tube("stem", [np.zeros(3), tip * 0.4, tip], 0.92 * bolt, green, 9)
        for i in range(4):
            yield from divided_leaf(
                tip * (0.12 + 0.105 * i),
                i * 2.4,
                bolt * (47 - i * 6),
                green,
                4 - i // 2,
            )
        # Lateral shoots share a crown but reach anthesis independently.
        delays = [0, 0.86, 1.82, 2.29 if vigor > 0.85 else 5.8, 7, 16]
        for i, delay in enumerate(delays):
            local = age - delay
            end = tip
            if i:
                extension = ramp(local, -32, -2)
                if not extension:
                    continue
                root = tip * (0.07 + 0.04 * i)
                angle = (i - 1) * 2.4 + self.seed * 0.29
                reach = (73 + 14 * sin(i * 4)) * vigor
                end = (
                    root
                    + np.array(
                        [
                            reach * cos(angle),
                            reach * sin(angle),
                            112 + 15 * sin(i * 3.8),
                        ]
                    )
                    * extension
                )
                u = np.linspace(0, 1, 12)[:, None]
                path = root + (end - root) * np.hstack(
                    [1 - (1 - u) ** 2, 1 - (1 - u) ** 2, u]
                )
                yield tube("branch", path, 0.7 * extension, green, 8)
                for j in range(3):
                    yield from divided_leaf(
                        path[2 + j],
                        angle + (-1) ** j * 1.2 + j * 0.5,
                        (58 - j * 8) * extension,
                        green * (0.92 + 0.09 * j),
                        4,
                    )
            bloom = self if not i else Poppy.sample(self.seed + 71 * i)
            for part in bloom.flower(local, light, detail):
                yield part._replace(triangles=part.triangles + end)


def divided_leaf(base, angle, size, color, pairs):
    axis = np.array([cos(angle), sin(angle), 0.38 + 0.17 * sin(2 * angle)])
    side = np.array([-sin(angle), cos(angle), 0])
    origins = [base]
    ends = [base + axis * size]
    for j in range(pairs):
        u = 0.34 + 0.49 * j / pairs
        for sign in [-1, 1]:
            p = base + axis * (u * size)
            d = (axis * 0.23 + sign * side * (0.22 - 0.12 * u)) * size
            origins.append(p)
            ends.append(p + d)
            for s in [-1, 1]:
                origins.append(p + d * 0.52)
                ends.append(p + d * 1.03 + side * (s * 0.058 * size))
    starts = np.asarray(origins)
    delta = np.asarray(ends) - starts
    cross = np.cross(delta, UP)
    cross *= (
        size * 0.029 / np.maximum(np.linalg.norm(cross, axis=1, keepdims=True), 1e-9)
    )
    # Separate forked lobes share their rachis but have no web between them.
    u = np.array([0, 0.48, 0.87, 1])[None, :, None, None]
    points = (
        starts[:, None, None, :]
        + delta[:, None, None, :] * u
        + cross[:, None, None, :]
        * np.array([-1, 0, 1])[None, None, :, None]
        * np.array([0.48, 1, 0.85, 0.05])[None, :, None, None]
    )
    distance = np.linalg.norm(points[..., :2] - base[:2], axis=-1) / size
    points[..., 2] += size * (0.15 * np.sin(distance * 3.1) - 0.10 * distance**2)
    points[:, :, 1, 2] += size * 0.009
    from waxworks.environment.bumblebee import Part

    a, b, c, d = (
        points[:, :-1, :-1],
        points[:, 1:, :-1],
        points[:, 1:, 1:],
        points[:, :-1, 1:],
    )
    tri = np.stack([a, b, c, a, c, d], axis=-2).reshape(-1, 3, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    yield Part(
        "leaf",
        tri,
        np.broadcast_to(color, (len(tri), 3)),
        np.broadcast_to((n * 127).astype("i1")[:, None], tri.shape),
        "leaf",
    )
