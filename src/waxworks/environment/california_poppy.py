"""California poppy study. Geometry in millimetres, season in days, visits in seconds."""

from dataclasses import dataclass
from functools import cached_property
from math import cos, exp, pi, sin, sqrt

import numpy as np

from waxworks.environment.bumblebee import oval, pitch, sheet, tube
from waxworks.environment.pimpernel import ramp
from waxworks.models.detail import (
    AdaptableDetailObject,
    DetailLevel,
    DetailProfile,
    FullDetailObject,
)
from waxworks.models.exhibition import Exhibit

UP = np.array([0.0, 0.0, 1.0])
GREEN = np.array([0.071, 0.205, 0.115])
GOLD = np.array([1.0, 0.32, 0.007])
CUP_TOUCH = 16.0
CUP_LIFT = 21.2


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Peduncle(FullDetailObject):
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

    def response(self, t, start=CUP_TOUCH, stop=CUP_LIFT):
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

        return step(t - start) - step(t - stop)

    def frame(self, t, tip, contacts=None):
        # Euler-Bernoulli slope for tip force and moment. Integrate unit
        # tangents so the arc cannot stretch as the corolla descends.
        length = self.length_mm * 0.001
        # Each contact is (weight on, weight off, signed offset in mm).
        if contacts is None:
            contacts = ((CUP_TOUCH, CUP_LIFT, self.eccentricity_mm),)
        loads = [
            (self.mass_kg * 9.81 * self.response(t, start, stop), offset)
            for start, stop, offset in contacts
        ]
        force = sum(f for f, _ in loads)
        moment = sum(f * offset * 0.001 for f, offset in loads)

        def angle(u):
            return (
                length
                / self.rigidity
                * (force * sin(self.lean) * length * u * (1 - u / 2) + moment * u)
            )

        u = (np.arange(48) + 0.5) / 48
        theta = self.lean + angle(u)
        delta = np.c_[-np.sin(theta), np.zeros(48), np.cos(theta)] * self.length_mm / 48
        base = tip - self.length_mm * np.array([-sin(self.lean), 0, cos(self.lean)])
        path = base + np.vstack([np.zeros(3), delta.cumsum(0)])
        return path, pitch(-angle(1.0))


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Poppy(AdaptableDetailObject):
    seed: int
    length: float
    breadth: float
    elevation: float
    yellow: float
    patch: float
    stamens: int
    bloom_day: float
    pleat: float = 1.0

    def __post_init__(self):
        if not 0 <= self.pleat <= 1.5:
            raise ValueError("Petal pleat multiplier outside study range")

    detail_profile = DetailProfile(((0,DetailLevel.DISTANT),(14,DetailLevel.MEDIUM),(64,DetailLevel.CLOSE),(240,DetailLevel.FULL)))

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

    @cached_property
    def footholds(self):
        return self.landing_sites(0.)

    def landing_sites(self, heading):
        """Upper petal surface under the six landing claws in the open cup, mm."""
        faces = np.concatenate([part.triangles for part in self.flower() if part.name == "petal"])
        a, b, c = faces.transpose(1, 0, 2)
        u, v = b - a, c - a
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        holds = []
        for sign in (-1, 1):
            for x, spread in ((-3.6, 3.1), (-6.4, 3.5), (-9.2, 2.8)):
                y = sign * spread
                # Both claw tips must clear the higher of the two supporting faces.
                sweep = np.array([y - .12, y + .12])[:, None]
                dx = x * cos(heading) - sweep * sin(heading) - a[:, 0]
                dy = x * sin(heading) + sweep * cos(heading) - a[:, 1]
                with np.errstate(divide="ignore", invalid="ignore"):
                    m = (dx * v[:, 1] - dy * v[:, 0]) / det
                    n = (dy * u[:, 0] - dx * u[:, 1]) / det
                inside = (m >= 0) & (n >= 0) & (m + n <= 1)
                height = (a[:, 2] + m * u[:, 2] + n * v[:, 2])[inside]
                holds.append((x, y, height.max()))
        result = np.array(holds)
        result.flags.writeable = False
        return result

    def flower(self, age=1.0, light=1.0, detail=True):
        """Age relative to first opening. The cap drops before the daily cycles."""
        level = detail if isinstance(detail, DetailLevel) else (DetailLevel.FULL if detail else DetailLevel.DISTANT)
        level = min(level, self.detail_profile.levels[-1][1])
        rows, columns = ((5,10),(9,17),(16,31),(30,57))[level]
        detail = level == DetailLevel.FULL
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
                u = np.linspace(0.001, 1, rows)[:, None]
                w = np.linspace(-1, 1, columns)[None, :]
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
                # Retain shallow folds in the closed bud. Pin the basal rim.
                fold = self.pleat * (0.24 + 0.76 * opening) * u**2
                z = arc * np.sin(slope) + fold * (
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
                color *= (1 + self.pleat * (0.021 * np.sin(37 * w) + 0.012 * np.sin(64 * w + i)))[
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
            if level >= DetailLevel.MEDIUM:
                for j in range(10 if level==DetailLevel.MEDIUM else 18):
                    a = j*2.39996
                    radial = np.array([cos(a),sin(a),0])
                    end = radial*(1.9+.6*sin(4*a))+UP*(3.4+.65*sin(7*a))
                    yield tube("filament",[radial,end],.16,GOLD,4)
                    yield oval("anther",end,[.38,.38,.91],GOLD,detail=3)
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

    def stem_color(self, day):
        dry = ramp(day - self.bloom_day, 12, 38)
        return GREEN * (1 - dry) + np.array([0.46, 0.26, 0.071]) * dry

    def foliage(self, organs, day, index, anchor):
        """Dry, droop and shed individual leaves while the supporting axis stands."""
        onset = self.bloom_day + 18 + ((index * 11 + self.seed * 3) % 15)
        age = day - onset
        if age >= 6:
            return
        if age <= 0:
            yield from organs
            return
        for organ in organs:
            xyz = organ.triangles.copy()
            reach = np.linalg.norm(xyz[..., :2] - anchor[:2], axis=-1)
            xyz[..., 2] = np.maximum(0.1, xyz[..., 2] - 0.63 * reach * ramp(age, 2, 6))
            normals = organ.normals
            if age > 2:
                # Transform normals by the inverse transpose of the droop shear.
                normal = normals.astype(float)
                slope = (
                    0.63
                    * ramp(age, 2, 6)
                    * (xyz[..., :2] - anchor[:2])
                    / np.maximum(reach[..., None], 1e-9)
                )
                normal[..., :2] += normal[..., 2:] * slope
                normal[xyz[..., 2] <= 0.1] = UP
                normals = (
                    127
                    * normal
                    / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
                ).astype("i1")
            dry = ramp(age, 0, 3)
            yield organ._replace(
                triangles=xyz,
                normals=normals,
                colors=organ.colors * (1 - dry) + dry * np.array([0.39, 0.21, 0.055]),
            )

    def plant(self, day, light=1.0, detail=True):
        """A spring cohort measured from wetting, with overlapping lateral shoots."""
        age = day - self.bloom_day
        emerge = ramp(day, 5, 12)
        if not emerge:
            return
        green = self.stem_color(day)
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
            maturity = ramp(day, 10 + i * 2.8, 26 + i * 3.6)
            size = 19 + min(i, 11) * 9
            size *= (0.73 + 0.27 * vigor) * (0.92 + 0.12 * sin(i * 3.74))
            if maturity > 0.001:
                yield from self.foliage(
                    divided_leaf(
                        UP * emerge * 2,
                        i * 2.4 + self.seed,
                        size,
                        green * (0.83 + 0.22 * sin(i * 1.64) + 0.16 * i / 28),
                        1 + min(i // 3, 3),
                        maturity,
                        detail,
                    ),
                    day,
                    i,
                    UP * emerge * 2,
                )
        bolt = ramp(age, -55, -2)
        if bolt <= 0:
            return
        tip = np.array([9, 0, 128]) * bolt
        yield tube("stem", [np.zeros(3), tip * 0.4, tip], 0.92 * bolt, green, 9)
        for i in range(4):
            yield from self.foliage(
                divided_leaf(
                    tip * (0.12 + 0.105 * i),
                    i * 2.4,
                    47 - i * 6,
                    green,
                    4 - i // 2,
                    bolt,
                    detail,
                ),
                day,
                28 + i,
                tip * (0.12 + 0.105 * i),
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
                    yield from self.foliage(
                        divided_leaf(
                            path[2 + j],
                            angle + (-1) ** j * 1.2 + j * 0.5,
                            58 - j * 8,
                            green * (0.92 + 0.09 * j),
                            4,
                            extension,
                            detail,
                        ),
                        day,
                        32 + 3 * i + j,
                        path[2 + j],
                    )
            bloom = self if not i else Poppy.sample(self.seed + 71 * i)
            for part in bloom.flower(local, light, detail):
                yield part._replace(triangles=part.triangles + end)


def divided_leaf(base, angle, size, color, pairs, maturity=1.0, detail=True):
    """Build the rachis, pinnae and rounded terminal lobes in leaf coordinates."""
    from waxworks.environment.bumblebee import Part

    m = float(np.clip(maturity, 0, 1))
    if m <= 0 or size <= 0:
        return
    # A long undivided petiole, then successively finer ternate divisions.
    juvenile = 1 / pairs
    width = (0.009 + 0.021 * juvenile) * (0.5 + 0.5 * m)
    segments = []

    def add(x, y, dx, dy, r, blade):
        segments.append((x, y, dx, dy, r, blade))

    def fan(x, y, direction, length, stage):
        if stage <= 0:
            return
        c, s = cos(direction), sin(direction)
        add(x, y, c * length, s * length, width * stage, 1)
        fork = ramp(stage, 0.09, 0.84)
        for sign in (-1, 1):
            if not fork:
                continue
            a = direction + sign * (
                0.19 + 0.29 * stage + 0.08 * sin(7 * direction + angle)
            )
            reach = length * (0.53 + 0.09 * sin(direction * 5 + sign + angle)) * fork
            bend = (
                0.081 * length * sin(pi * 0.47) * sin(26 * y + 8 * s * length + angle)
            )
            add(
                x + 0.47 * c * length - s * bend,
                y + 0.47 * s * length + c * bend,
                cos(a) * reach,
                sin(a) * reach,
                width * 0.92 * fork,
                1,
            )

    # Distal tissue expands later than the petiole.
    petiole = 0.43 + 0.12 * juvenile
    end = 0.84 - 0.06 * juvenile
    add(0, 0, end + 0.009, 0, width * 0.76, 0)
    for j in range(pairs):
        u = (j / pairs) ** 0.86
        x = petiole + (end - petiole) * u
        for sign in (-1, 1):
            stage = ramp(m, 0.035 + 0.32 * u, 0.67 + 0.22 * u + 0.035 * sign)
            if stage <= 0:
                continue
            a = sign * (
                0.23 + 0.61 * stage - 0.33 * u + 0.11 * sin(angle + j * 3 + sign)
            )
            length = (
                (0.30 - 0.16 * u) * stage * (1 + 0.105 * sin(4 * j + angle + 2 * sign))
            )
            dx, dy = length * cos(a), length * sin(a)
            if pairs > 2 and j < 2:
                add(x, 0, dx * 0.53, dy * 0.53, width * 0.62 * stage, 0)
                for k in [-1, 0, 1]:
                    f = ramp(stage, 0.12 + 0.05 * abs(k), 0.92)
                    fan(
                        x + dx * 0.53,
                        dy * 0.53,
                        a + 0.56 * k,
                        length * (0.57 - 0.18 * abs(k)) * f,
                        f,
                    )
            else:
                fan(x, 0, a, length, stage)
    fan(
        end,
        0,
        0,
        (1 - end) * (0.18 + 0.82 * ramp(m, 0.10, 0.88)),
        0.18 + 0.82 * ramp(m, 0.10, 0.88),
    )
    x, y, dx, dy, r, blade = np.asarray(segments).T[:, :, None, None]
    # Concentrate samples at the tips to round the lobes without sharp corners.
    u = (1 - np.cos(np.linspace(0, pi, 21 if detail else 5)))[None, :, None] * 0.5
    v = np.linspace(-1, 1, 9 if detail else 3)[None, None, :]
    radius = r * (
        (1 - blade) * (1 - 0.48 * u)
        + blade * (0.39 + 1.11 * u**1.5) * np.sqrt(np.maximum(0.0001, 1 - u**8))
    )
    side = radius * v / np.hypot(dx, dy) + blade * 0.081 * np.sin(pi * u) * np.sin(
        26 * y + 8 * dy + angle
    )
    X = x + dx * u - dy * side
    Y = y + dy * u + dx * side
    X *= 1 - 0.48 * (1 - m) * X
    opening = ramp(m, 0.14, 0.98)
    arc = (
        X * (1.24 - 0.92 * opening + 0.15 * sin(angle * 2))
        + 0.14 * np.sin(pi * X)
        - 0.095 * X**2
    )
    z = (
        arc
        + np.abs(Y) * (0.78 - 0.68 * opening)
        + radius * (0.25 - 0.29 * v * v)
        + 0.11 * Y * np.sin(5 * X + angle)
    )
    Y = Y * (0.24 + 0.76 * opening) + 0.045 * np.sin(pi * X + angle) * X
    points = base + size * m * np.stack(
        [X * cos(angle) - Y * sin(angle), X * sin(angle) + Y * cos(angle), z], -1
    )

    def triangles(grid):
        a, b, c, d = (
            grid[:, :-1, :-1],
            grid[:, 1:, :-1],
            grid[:, 1:, 1:],
            grid[:, :-1, 1:],
        )
        return np.stack([a, b, c, a, c, d], axis=-2).reshape(-1, 3, 3)

    tri = triangles(points)
    normals = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=2))
    normals /= np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-24)
    colors = color * np.array([1 + 0.68 * (1 - m), 1 + 0.33 * (1 - m), 0.93 + 0.13 * m])
    tone = 1 + 0.11 * np.exp(-v * v * 16) + 0.08 * u - 0.05 * blade
    yield Part(
        "leaf",
        tri,
        triangles(tone[..., None] * colors).mean(1),
        (triangles(normals) * 127).astype("i1"),
        "leaf",
    )
