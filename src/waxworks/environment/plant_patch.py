"""Small four-species composition study, with a clear capsule landing zone."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from waxworks.environment.pimpernel import UP, ramp, surface
from waxworks.environment.pimpernel_fruit import ellipsoid, unit
from waxworks.environment.pimpernel_growth import direction, tube

DRABA = ((-36, 5, 53), (-26, 17, 49), (-44, 19, 57), (32, 20, 50), (43, 14, 55))
AIRA = ((-52, -7), (-33, -12), (-19, -21), (-6, 31), (18, 30), (47, -8), (56, 10))
POA = ((-48, 24), (44, 33), (-17, 35))


def grass(rng, blue, t):
    """A continuous leaf surface from split basal sheath to free blade."""
    # Reserve six cross sections below the collar, even on a short shoot.
    s = np.linspace(0, 1, 7)[:-1, None]
    u = np.linspace(0, 1, 19)[:, None]
    v = np.linspace(-1, 1, 11)[None, :]
    for j in range(13 if blue else 19):
        theta = j * 2.4 + rng.uniform(-0.3, 0.3)
        along, side = direction(theta), direction(theta + pi / 2)
        width = rng.uniform(0.49, 0.89) if blue else rng.uniform(0.105, 0.235)
        height = rng.uniform(16, 31) if blue else rng.uniform(12, 24)
        arc = rng.uniform(0.12, 0.61)
        reach = rng.uniform(4, 13)
        age = t - (j % 5) * 0.67 - 0.22 * sin(theta)
        elongation = ramp(age, -0.75, 5.6)
        sheath_height = height * (0.052 + 0.13 * ramp(age, -0.9, 2.5))
        radius = width * 0.36
        offset = 1.5 * along
        sheath = (
            offset
            + (sheath_height * s)[:, :, None] * UP
            + radius
            * (
                np.cos(v * 3.04)[:, :, None] * along
                + np.sin(v * 3.04)[:, :, None] * side
            )
        )
        # The emerging blade straightens first. Its sides open progressively
        # above the collar and retain species-specific transverse curvature.
        opened = ramp(age, 0.65, 6.05)
        bend = (0.03 + 0.97 * opened) * reach * u**1.65
        z = sheath_height + (0.02 + 0.98 * elongation) * height * 0.82 * (
            u - arc * opened * u**3
        )
        free = np.clip(u * (0.15 + opened * 5), 0, 1)
        free = free * free * (3 - 2 * free)
        taper = 1 - u ** (6 if blue else 2.2) + 0.008
        fold = abs(v) * 0.39 if blue else v * v * 0.82
        x = bend + taper * (
            (1 - free) * radius * np.cos(v * 3.04) + free * width * fold
        )
        y = taper * ((1 - free) * radius * np.sin(v * 3.04) + free * width * v)
        blade = (
            offset + x[:, :, None] * along + y[:, :, None] * side + z[:, :, None] * UP
        )
        points = np.concatenate([sheath, blade])
        green = np.array(
            [0.034, 0.165, 0.048] if blue else [0.103, 0.212, 0.021]
        ) * rng.uniform(0.69, 1.35)
        color = (0.48 + 0.61 * np.vstack([0.18 * s, 0.18 + 0.82 * u]) + 0.2 * v * v)[
            :, :, None
        ] * green
        yield surface("blade" + str(j), points, color)


def draba(rng, height):
    u = np.linspace(0, 1, 15)[:, None]
    v = np.linspace(-1, 1, 9)[None, :]
    for j in range(11):
        a = 2.4 * j
        along, side = direction(a), direction(a + pi / 2)
        span = 0.012 + np.sin(pi * u**1.45) ** 0.64
        points = (
            (u * (12 - j * 0.61))[:, :, None] * along
            + (1.98 * span * v)[:, :, None] * side
            + (1 + (0.8 + 0.6 * j) * u + 1.1 * span + 0.5 * span * v * v)[:, :, None]
            * UP
        )
        yield surface(
            "rosette" + str(j),
            points,
            [0.052, 0.143, 0.019] * (1 + 0.47 * np.exp(-v * v * 14))[:, :, None],
        )
    reach = rng.uniform(-6, 6)
    path = (
        u * height * UP
        + reach * u**1.84 * direction(1.5)
        + 1.32 * np.sin(pi * u) * direction(0.1)
    )
    yield tube(
        "scape", path, np.linspace(0.23, 0.114, len(path)), [0.121, 0.215, 0.037]
    )
    for j in range(7):
        a = j * 2.4
        base = path[9 + j // 2] if j < 6 else path[-1]
        axis = unit(direction(a) * 0.68 + UP)
        x = direction(a + pi / 2)
        y = np.cross(axis, x)
        pedicel = base + u * (direction(a) * (4.9 - 0.53 * j) + UP * (3.25 + 0.31 * j))
        name = f"raceme{j}/"
        yield tube(
            name + "pedicel", pedicel, np.full(len(u), 0.074), [0.131, 0.223, 0.035]
        )
        tip = pedicel[-1]
        if j == 6:
            yield ellipsoid(
                name + "bud", tip, (x, y, axis), [0.53, 0.53, 0.77], [0.28, 0.34, 0.076]
            )
            continue
        for k in range(4):
            b = k * pi / 2 + 0.33
            radial, side = x * cos(b) + y * sin(b), y * cos(b) - x * sin(b)
            length = (1.66 - 0.63 * np.exp(-v * v * 24)) * u
            width = 0.55 * v * (0.055 + np.sin(pi * u**1.67) ** 0.47)
            pts = (
                tip
                + length[:, :, None] * radial
                + width[:, :, None] * side
                + (0.41 * u + 0.11 * v * v * u)[:, :, None] * axis
            )
            yield surface(name + "petal" + str(k), pts, [0.9, 0.86, 0.73])
        for k in range(6):
            centre = (
                tip + 0.34 * axis + 0.29 * (cos(k * pi / 3) * x + sin(k * pi / 3) * y)
            )
            yield ellipsoid(
                name + "anther" + str(k),
                centre,
                (x, y, axis),
                [0.127, 0.116, 0.18],
                [0.87, 0.52, 0.02],
            )


def combined(organs):
    return tuple(np.concatenate([o[k] for o in organs]) for k in (1, 2, 3))


@lru_cache(maxsize=1)
def rosettes():
    rng = np.random.default_rng(97)
    return [combined(list(draba(rng, h))) for _, _, h in DRABA]


def neighbours(t):
    for i, ((x, y, _), (points, rgb, normals)) in enumerate(
        zip(DRABA, rosettes(), strict=True)
    ):
        age = ramp(t, 0.1 + 0.11 * (i % 5), 6.1 + 0.53 * (i % 4))
        yield (
            f"draba-{i}",
            np.array([x, y, -0.32]) + points * (0.54 + 0.46 * age),
            rgb,
            normals,
            0.0,
        )
    rng = np.random.default_rng(97)
    for species, layout in [("aira", AIRA), ("poa", POA)]:
        for i, (x, y) in enumerate(layout):
            points, rgb, normals = combined(
                list(grass(rng, species == "poa", t - 0.18 * (i % 3)))
            )
            yield f"{species}-{i}", np.array([x, y, -0.32]) + points, rgb, normals, 0.0
