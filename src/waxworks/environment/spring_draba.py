"""Spring draba in millimetres, evaluated at absolute patch time."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from waxworks.environment.pimpernel import UP, ramp, surface
from waxworks.environment.pimpernel_fruit import ellipsoid, mix, unit
from waxworks.environment.pimpernel_growth import direction, tube

GOLD = np.array([0.39, 0.155, 0.033])
GREEN = np.array([0.102, 0.202, 0.03])
STRAW = np.array([0.42, 0.254, 0.083])
U = np.linspace(0, 1, 15)[:, None]
V = np.linspace(-1, 1, 9)[None, :]


@lru_cache(maxsize=1)
def grain():
    """A slightly flattened 0.46 mm grain, reusable in the opening and pods."""
    b = np.linspace(0.01, pi - 0.01, 6)[:, None]
    a = np.arange(8) * pi / 4
    points = np.stack(
        np.broadcast_arrays(
            0.14 * np.sin(b) * np.cos(a),
            0.088 * np.sin(b) * np.sin(a),
            0.23 * np.cos(b),
        ),
        axis=-1,
    )
    return surface("grain", points, GOLD, True, 0.09)


def contents(name, origin, x, y, axis, size, age):
    # Two rows on each face of the septum. Batch their shared topology.
    _, p, rgb, normals, bump = grain()
    j = np.arange(24)
    u = 0.22 + 0.11 * (j % 6)
    face = np.where(j < 12, 1.0, -1.0)
    across = np.where(j // 6 % 2 == 0, 1.0, -1.0)
    seeds = origin + size * (
        (6.1 * u)[:, None] * axis
        + 0.37 * across[:, None] * x
        + 0.16 * face[:, None] * y
    )
    elapsed = np.maximum(0, age - 9.41 - 0.044 * (j % 6) - 0.018 * (j // 6))
    fall = np.minimum(elapsed, np.sqrt(np.maximum(0, seeds[:, 2] - 0.49) / 48))
    seeds += (
        fall[:, None]
        * [1, 1, 0]
        * (face[:, None] * y * 2.1 + np.sin(2.3 * j)[:, None] * x * 1.8)
    )
    seeds[:, 2] -= 48 * fall**2
    angle = fall * (4 + 0.29 * j)
    c, s = np.cos(angle)[:, None], np.sin(angle)[:, None]
    basis = np.stack(
        [c * x + s * axis, np.broadcast_to(y, c.shape[:-1] + (3,)), c * axis - s * x],
        axis=1,
    )

    def rotate(data):
        return (data.reshape(-1, 3) @ basis).reshape(-1, 3, 3)

    vertices = seeds[:, None, None, :] + size * rotate(p).reshape(len(j), -1, 3, 3)
    return (
        name + "seeds",
        vertices.reshape(-1, 3, 3),
        np.tile(rgb, (len(j), 1)),
        np.rint(rotate(normals)).astype("i1"),
        bump,
    )


def silicle(name, tip, x, y, axis, age, scale):
    """Two bowed valves peel off a persistent, flat central partition."""
    size = scale * (0.073 + 0.927 * ramp(age, 2.6, 5.75))
    dry = ramp(age, 5.85, 8.76)
    u, v = U, V
    span = np.sin(pi * u) ** 0.67
    width = (0.018 + 1.13 * span * (0.91 + 0.19 * u)) * v
    base = tip + size * ((6.1 * u)[:, :, None] * axis + width[:, :, None] * x)
    yield surface(
        name + "septum",
        base,
        mix(GREEN, [0.54, 0.386, 0.145], dry) * (1 + 0.27 * v**6)[:, :, None],
    )
    # The replum remains around the partition as the valves separate.
    for edge in (0, -1):
        yield tube(
            name + "rim" + str(edge),
            base[:, edge],
            np.full(len(u), 0.032 * size),
            mix(GREEN, [0.24, 0.121, 0.022], dry),
        )
    for sign in (-1, 1):
        opening = ramp(age, 8.58 + 0.10 * sign, 9.78 + 0.10 * sign)
        angle = sign * opening * 1.08
        bulge = sign * 0.46 * span * (1 - v * v)
        points = base + size * (
            (bulge * cos(angle) + 6.1 * (1 - u) * sin(angle))[:, :, None] * y
            + (6.1 * (1 - u) * (1 - cos(angle)) + bulge * sin(angle))[:, :, None] * axis
        )
        flight = min(1.35, max(0, age - 9.98 - 0.11 * sign))
        points = (
            points
            + sign * y * [1, 1, 0] * flight * 4.8
            - UP * min(48 * flight**2, max(0, points[:, :, 2].min() - 0.42))
        )
        tint = (
            mix(GREEN, STRAW, dry)
            * (1 + 0.19 * np.exp(-v * v * 35) + 0.11 * v * v)[:, :, None]
        )
        yield surface(name + "valve" + str(sign), points, tint, bump=0.045)
    yield contents(name, tip, x, y, axis, size, age)


def flower(j, base, t, stretch):
    a = j * 2.4 - 0.92
    age = t - 7.72 - 0.66 * j
    grow = 0.002 + 0.998 * ramp(age, -2.3, 0.1)
    along = direction(a)
    axis = unit(along * (0.62 + 0.53 * stretch) + UP)
    # Twist the flattened fruits around their own stalks.
    twist = 0.61 * sin(1.7 * j + 0.55)
    lateral = direction(a + pi / 2)
    x = cos(twist) * lateral + sin(twist) * np.cross(axis, lateral)
    y = np.cross(axis, x)
    name = f"raceme{j}/"
    length = (4.9 - 0.48 * j) + stretch * (4.7 - 0.35 * j)
    stalk = base + grow * (
        U * length * along + UP * ((3.25 + 0.21 * j + 1.9 * stretch) * U + 0.63 * U**2)
    )
    yield tube(
        name + "pedicel",
        stalk,
        np.full(len(U), 0.074 * grow),
        mix(GREEN, STRAW, ramp(age, 7, 10)),
    )
    tip = stalk[-1]
    u, v = U, np.linspace(-1, 1, 17)[None, :]
    opening = ramp(age, -0.4, 1.25)
    fade = ramp(age, 2, 2.86)
    for k in range(4):
        b = k * pi / 2 + 0.33
        radial, side = x * cos(b) + y * sin(b), y * cos(b) - x * sin(b)
        # Each deeply cleft petal is folded around the ovary in the bud.
        length = (2.10 - 1.04 * np.exp(-v * v * 28) - 0.23 * v**6) * u
        width = 0.64 * v * (0.043 + 0.95 * np.sin(1.94 * u**1.52) ** 0.7)
        angle = 0.23 + 1.25 * (1 - opening) + 0.25 * fade
        r = 0.12 + length * cos(angle) + 0.35 * (1 - opening) * np.sin(pi * u)
        h = length * sin(angle) + 0.12 * v * v * u + 0.085 * fade * np.sin(10 * v) * u
        points = tip + grow * (
            r[:, :, None] * radial + width[:, :, None] * side + h[:, :, None] * axis
        )
        drop = min(1.4, max(0, age - 2.71 - 0.085 * k))
        points += radial * [1, 1, 0] * 6 * drop - UP * min(
            48 * drop**2, max(0, points[:, :, 2].min() - 0.41)
        )
        tint = mix(
            [0.84, 0.48, 0.024], [0.96, 0.94, 0.86], np.clip(u * 4, 0, 1)[:, :, None]
        )
        yield surface(
            name + "petal" + str(k), points, mix(tint, [0.61, 0.395, 0.17], fade)
        )
        peel = ramp(age, -0.95, 0.62)
        reach = 0.25 + 0.53 * np.sin(pi * u) + 1.38 * u * peel
        hood = tip + grow * (1 - 0.67 * ramp(age, 2, 4)) * (
            reach[:, :, None] * radial
            + (0.54 * v * np.sin(pi * u))[:, :, None] * side
            + u[:, :, None] * (1.86 - 2.22 * peel) * axis
        )
        yield surface(
            name + "sepal" + str(k),
            hood,
            mix(GREEN, [0.29, 0.12, 0.06], ramp(age, 2, 5)),
        )
    for k in range(6):
        ray = cos(k * pi / 3) * x + sin(k * pi / 3) * y
        size = grow * (1 - 0.97 * fade)
        centre = tip + size * ((0.56 if k % 3 == 0 else 0.79) * axis + 0.37 * ray)
        yield tube(
            name + "filament" + str(k),
            tip + U[::2] * (centre - tip),
            np.full(len(U[::2]), 0.026 * size),
            [0.85, 0.69, 0.31],
        )
        yield ellipsoid(
            name + "anther" + str(k),
            centre,
            (x, y, axis),
            np.array([0.118, 0.11, 0.168]) * size,
            [0.95, 0.54, 0.014],
        )
    yield from silicle(name, tip, x, y, axis, age, grow)


def draba(rng, height, t):
    u, v = U, V
    _, p, rgb, normals, bump = grain()
    yield "seed", p + UP * 0.52, rgb, normals, bump
    emergence = ramp(t, 0.3, 2.3)
    crown = UP * (0.48 + 0.92 * emergence)
    yield tube(
        "root",
        crown - u * (0.035 + 4.3 * ramp(t, 0.05, 2.35)) * UP,
        np.full(len(u), 0.075),
        [0.63, 0.52, 0.33],
    )
    for j in range(-2, 11):
        first = j < 0
        a = (j * pi + 0.32) if first else j * 2.4
        along, side = direction(a), direction(a + pi / 2)
        age = t - (0.48 if first else 1.42 + 0.33 * j)
        grow = 0.002 + 0.998 * ramp(age, 0, 1.88 if first else 3.55)
        unfold = ramp(age, 0.35, 2.42)
        dry = ramp(age, 4.8 if first else 12.2, 7.2 if first else 19.2)
        span = 0.012 + np.sin(pi * u ** (1.2 if first else 1.45)) ** 0.64
        reach = (2.35 if first else 12 - j * 0.61) * grow
        width = (0.74 if first else 1.98) * span * grow
        elevation = (
            1.12 * (1 - unfold) + (0.19 if first else 0.08 + 0.076 * j) - 0.19 * dry
        )
        points = (
            crown
            + (reach * u * cos(elevation))[:, :, None] * along
            + (width * v)[:, :, None] * side
            + (
                reach * u * sin(elevation)
                + width * (0.43 + 0.34 * v * v - 0.09 * np.exp(-v * v * 45))
            )[:, :, None]
            * UP
        )
        tint = (
            mix([0.052, 0.143, 0.019], STRAW, dry)
            * (1 + 0.47 * np.exp(-v * v * 14))[:, :, None]
        )
        yield surface(
            ("cotyledon" if first else "rosette") + str(j), points, tint, bump=0.044
        )
    reach = rng.uniform(-6, 6)
    bolt = 0.002 + 0.998 * ramp(t, 4.25, 8.66)
    stretch = ramp(t, 8.4, 14)
    path = crown + bolt * (
        u * (height - 1.4) * (1 + 0.19 * stretch) * UP
        + reach * u**1.84 * direction(1.5)
        + 1.32 * np.sin(pi * u) * direction(0.1)
    )
    yield tube(
        "scape",
        path,
        bolt * np.linspace(0.23, 0.114, len(path)),
        mix(GREEN, STRAW, ramp(t, 14, 21)),
    )
    for j in range(7):
        fraction = (6 - j) / 6
        base = path[-1] - fraction * bolt * (6 + 15 * stretch) * UP
        base[:2] = [np.interp(base[2], path[:, 2], path[:, k]) for k in (0, 1)]
        yield from flower(j, base, t, stretch)
