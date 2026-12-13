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


def grass(rng, blue):
    u = np.linspace(0, 1, 19)[:, None]
    v = np.linspace(-1, 1, 5)[None, :]
    for j in range(13 if blue else 19):
        theta = j * 2.4 + rng.uniform(-0.3, 0.3)
        along = direction(theta)
        side = direction(theta + pi / 2)
        width = rng.uniform(0.49, 0.89) if blue else rng.uniform(0.105, 0.235)
        height = rng.uniform(16, 31) if blue else rng.uniform(12, 24)
        arc = rng.uniform(0.12, 0.61)
        reach = rng.uniform(4, 13)
        span = width * (1 - u ** (6 if blue else 2.2) + 0.008)
        fold = abs(v) * 0.39 if blue else v * v * 0.82
        points = (
            (1.5 + reach * u**1.65 + span * fold)[:, :, None] * along
            + (span * v)[:, :, None] * side
            + (height * (u - arc * u**3))[:, :, None] * UP
        )
        green = np.array(
            [0.034, 0.165, 0.048] if blue else [0.103, 0.212, 0.021]
        ) * rng.uniform(0.69, 1.35)
        color = (0.48 + 0.61 * u + 0.2 * v * v)[:, :, None] * green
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


@lru_cache(maxsize=1)
def plants():
    rng = np.random.default_rng(97)
    groups = []
    for species, layout in [("draba", DRABA), ("aira", AIRA), ("poa", POA)]:
        for i, (x, y, *h) in enumerate(layout):
            organs = list(draba(rng, h[0]) if h else grass(rng, species == "poa"))
            arrays = [np.concatenate([o[k] for o in organs]) for k in (1, 2, 3)]
            groups.append((f"{species}-{i}", np.array([x, y, -0.32]), *arrays))
    return groups


def neighbours(t):
    for i, (name, base, points, rgb, normals) in enumerate(plants()):
        age = ramp(t, 0.1 + 0.11 * (i % 5), 6.1 + 0.53 * (i % 4))
        size = 0.54 + 0.46 * age if name.startswith("draba") else 0.26 + 0.74 * age
        yield name, base + points * size, rgb, normals, 0.0
