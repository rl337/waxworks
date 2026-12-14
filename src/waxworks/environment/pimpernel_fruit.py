"""Flowering, circumscissile dehiscence and a slowed seed drop, in mm."""

from functools import lru_cache
from math import cos, pi, sin, sqrt

import numpy as np

from waxworks.environment.pimpernel import UP, ramp, surface
from waxworks.environment.pimpernel_growth import pose as juvenile
from waxworks.environment.pimpernel_growth import tube
from waxworks.environment.shell_contact import separate

SECONDS = 24
RELEASE = 19.6
GRAVITY = 9810 / 12**2


def unit(a):
    return a / np.linalg.norm(a)


def mix(a, b, w):
    return np.asarray(a) * (1 - w) + np.asarray(b) * w


def ellipsoid(name, centre, axes, radii, color, seed=False):
    u = np.linspace(0.003, pi - 0.003, 21 if seed else 11)[:, None]
    v = np.linspace(0, 2 * pi, 36 if seed else 16, endpoint=False)[None, :]
    x, y, z = axes
    relief = 1
    if seed:
        relief = (
            1
            + 0.091 * np.cos(4 * v)
            + 0.04 * np.cos(3 * v + u)
            + 0.045 * np.sin(15 * u) * np.sin(13 * v)
        )
        color = (
            np.asarray(color)
            * (
                1
                + 0.29 * np.sin(15 * u) * np.sin(13 * v)
                + 0.19 * np.cos(9 * v + 3 * u)
            )[:, :, None]
        )
    radial = radii[0] * np.cos(v)[:, :, None] * x + radii[1] * np.sin(v)[:, :, None] * y
    points = (
        centre
        + (np.sin(u) * relief)[:, :, None] * radial
        + (radii[2] * np.cos(u))[:, :, None] * z
    )
    return surface(name, points, color, True, 0.23 if seed else 0.017)


@lru_cache(maxsize=1)
def mature():
    attributes = []
    organs = juvenile(24 - 1 / 24, corner_attributes=attributes)
    return organs, attributes[0]


def attachment(i):
    # Recover the end rings of the actual pedicel, including delays in bud growth.
    triangles = mature()[0][-28 + 7 * i][1]
    return triangles[:32:2, 0].mean(0), triangles[-32::2, 2].mean(0)


def flower_frame(i, t):
    base, tip = attachment(i)
    heading = unit((tip - base) * [1, 1, 0])
    opening = ramp(t, 0, 3.7)
    bend = ramp(t, 9, 15)
    u = np.linspace(0, 1, 13)[:, None]
    start = (
        base
        + u * (tip - base)
        + UP * 1.6 * u * (1 - u) * np.linalg.norm((tip - base)[:2]) / 8.5
    )
    erect = base + heading * 11 * u + UP * (8 * u - 2 * u * u)
    arch = base + heading * (19 * u - 1.7 * u**5) + UP * (7 * u - 12 * u**3)
    path = mix(mix(start, erect, opening), arch, bend)
    axis = unit(
        mix(
            mix(
                0.73 * heading + 0.684 * UP,
                unit(0.48 * heading + np.array([0.04, -0.62, 0.89])),
                opening,
            ),
            0.17 * heading - UP,
            bend,
        )
    )
    side = unit(np.cross(UP, heading))
    front = unit(np.cross(side, axis))
    return path, front, np.cross(axis, front), axis


def seeds(t, centre, axes, heights):
    x, y, axis = axes
    for j in range(12):
        angle = j * pi / 3 + (j // 6) * pi / 6
        radial = x * cos(angle) + y * sin(angle)
        start = centre + 1.22 * radial + (0.62 if j < 6 else -0.62) * axis
        time = max(0, t - RELEASE - 0.023 * j)
        floor = heights[j]
        flight = sqrt(2 * max(0, start[2] - floor) / GRAVITY)
        impact = max(0, time - flight)
        travel = min(1, time / max(0.001, flight))
        spread = ((3.32 if j < 6 else 1.41) + 0.58 * sin(7.9 * j)) * travel**2
        p = (
            start
            + spread * radial * [1, 1, 0]
            + travel**2 * np.array([0.53 * sin(j * 2.4), 0.36 * cos(j * 2.6), 0])
        )
        p[2] = (
            start[2]
            - 0.5 * GRAVITY * min(time, flight) ** 2
            + (0.24 + 0.05 * (j % 3)) * sin(pi * min(1, impact / 0.19))
        )
        spin = (4 + 0.42 * j) * min(time, flight + 0.19)
        yield ellipsoid(
            "seed-" + str(j),
            p,
            (cos(spin) * x + sin(spin) * axis, y, cos(spin) * axis - sin(spin) * x),
            (0.51, 0.416, 0.47),
            [0.101, 0.027, 0.008],
            True,
        )


def reproductive(i, t, heights):
    name = f"bud{i}"
    old = mature()[0][-28 + i * 7 :][:7]
    if t <= 0:
        yield from old
        return
    path, x, y, axis = flower_frame(i, t)
    tip = path[-1]
    opening = ramp(t, 0, 3.7)
    fade = ramp(t, 7, 10.8)
    fruit = ramp(t, 8.1, 14.5)
    dry = ramp(t, 14, 18.7)
    stalk = mix([0.143, 0.257, 0.029], [0.31, 0.161, 0.046], dry)
    yield tube(
        name + "-pedicel",
        path,
        np.linspace(0.108, 0.081, len(path))
        * mix(
            np.linalg.norm((attachment(i)[1] - attachment(i)[0])[:2]) / 8.5,
            1.0,
            opening,
        )
        * (1 + 0.54 * fruit),
        stalk,
    )
    # The bud shell contracts inside the expanding corolla.
    bud_tip = attachment(i)[1]
    shell = old[1]
    yield (
        shell[0],
        tip + (shell[1] - bud_tip) * (1 - 0.998 * ramp(t, 0.72, 2.37)),
        *shell[2:],
    )
    lobes, sepals, pigments = [], [], []
    for j in range(5):
        phi = 2 * pi * j / 5 + 0.16 * i
        radial = x * cos(phi) + y * sin(phi)
        side = y * cos(phi) - x * sin(phi)
        u = np.linspace(0, 1, 29)[:, None]
        v = np.linspace(-1, 1, 19)[None, :]
        progress = ramp(t, 0.08 * j, 3.4 + 0.14 * j)
        length = (0.015 + 4.82 * ramp(t, 0, 2.58)) * (1 - 0.994 * fade)
        spread = length * (0.48 + 0.52 * progress)
        width = 0.372 * spread * (0.026 + np.sin(pi * u**1.55) ** 0.53) * v
        distance = length * (0.012 + u * (0.22 + 0.72 * progress))
        height = length * (
            u * (0.78 - 0.72 * progress - 0.62 * fade)
            + 0.158 * np.sin(pi * u)
            + 0.076 * v * v * np.sin(pi * u)
            + 0.032 * np.sin(9 * v + phi) * np.sin(pi * u**3)
            + 0.064 * sin(phi * 3) * u
        )
        height += 0.045 * opening
        points = (
            tip
            + distance[:, :, None] * radial
            + width[:, :, None] * side
            + height[:, :, None] * axis
        )
        red = mix(
            [0.076, 0.002, 0.053],
            [0.91, 0.044, 0.009],
            np.clip((u - 0.14) * 4, 0, 1)[:, :, None],
        )
        tint = (
            1
            + 0.092 * np.cos(v * 15 + u)
            + 0.045 * np.cos(36 * v + u * 2)
            + 0.08 * np.sin(5 * v + phi)
            + 0.14 * u
        )[:, :, None]
        lobes.append(points)
        pigments.append(mix(red * tint, [0.29, 0.094, 0.022], fade))
        # Sepals remain attached outside the maturing fruit.
        s = np.linspace(0, 1, 13)[:, None]
        q = np.linspace(-1, 1, 7)[None, :]
        a = 2 * pi * j / 5 + q * (0.61 - 0.596 * s**1.38)
        ray = np.cos(a)[:, :, None] * x + np.sin(a)[:, :, None] * y
        r = 0.12 + 0.81 * np.sin(0.88 * pi * s) ** 0.74 + 0.08 * q * q
        r = mix(r, 3.09 * s**0.72, opening) + fruit * 0.46 * np.sin(pi * s)
        h = mix(
            2.91 * s - 0.09,
            s * (0.27 + 0.98 * fruit) - 0.45 * np.sin(pi * s) - 0.09 * (1 - s),
            opening,
        )
        sepals.append(tip + r[:, :, None] * ray + h[:, :, None] * axis)
        size = 0.005 + opening * (1 - 0.999 * fade)
        filament = tip + size * (axis * 1.29 * s + radial * (0.16 + 0.83 * s**1.4))
        yield tube(
            name + "-filament" + str(j),
            filament,
            np.full(len(s), 0.064 * size),
            [0.37, 0.028, 0.142],
        )
        # Short violet filament hairs catch light around the dark eye.
        for k in range(5):
            tuft = filament[3 + k] + size * s * (side * 0.21 * (-1) ** k + axis * 0.11)
            yield tube(
                name + f"-hair{j}/{k}",
                tuft,
                np.linspace(0.031, 0.008, len(s)) * size,
                [0.32, 0.022, 0.19],
            )
        yield ellipsoid(
            name + "-anther" + str(j),
            filament[-1],
            (radial, side, axis),
            np.array([0.165, 0.249, 0.138]) * size,
            [0.99, 0.53, 0.027],
        )
    if 3.7 <= t <= 10.8:
        # Work relative to the flower so the contact grid follows the stalk.
        frame = np.column_stack([x, y, axis])
        petals, calyx = separate(
            np.asarray(lobes) - tip, np.asarray(sepals) - tip, frame
        )
        lobes, sepals = petals + tip, calyx + tip
    for j in range(5):
        yield surface(name + "-lobe" + str(j), lobes[j], pigments[j])
        sep = old[2 + j]
        sepal = surface(
            sep[0],
            sepals[j],
            mix([0.064, 0.174, 0.018], [0.41, 0.25, 0.085], dry),
            bump=0.04,
        )
        yield (sepal[0], mix(sep[1], sepal[1], ramp(t, 0, 0.75)), *sepal[2:])
    style = tip + axis * s * (size * 1.67 + 0.02)
    yield tube(
        name + "-style",
        style,
        np.linspace(0.088, 0.054, len(style)) * size,
        [0.46, 0.147, 0.087],
    )
    yield ellipsoid(
        name + "-stigma",
        style[-1],
        (x, y, axis),
        np.full(3, 0.103 * size),
        [0.82, 0.42, 0.063],
    )
    radius = 0.08 + 2.02 * fruit
    centre = tip + axis * radius
    split = ramp(t, 18.6, 19.55) if i == 1 else 0
    a = np.linspace(0, 2 * pi, 64, endpoint=False)[None, :]
    color = mix([0.104, 0.235, 0.024], [0.49, 0.265, 0.096], dry)
    for lid in (False, True):
        b = np.linspace(0.002, pi / 2, 22)[:, None]
        sign = 1 if lid else -1
        origin = centre.copy()
        if lid:
            origin += split * (axis * 4.2 - x * 5.3)
            elapsed = min(max(0, t - 19.55), 0.675) if i == 1 else 0
            origin += -x * elapsed * 6 - UP * 0.5 * GRAVITY * elapsed**2
        angle = split * 1.13 if lid else 0.0
        normal = axis * cos(angle) + x * sin(angle)
        radial = (
            np.cos(a)[:, :, None] * (x * cos(angle) - axis * sin(angle))
            + np.sin(a)[:, :, None] * y
        )
        points = origin + radius * (
            (np.sin(b) * (1 + 0.013 * np.cos(5 * a)))[:, :, None] * radial
            + sign * (np.cos(b) + 0.009)[:, :, None] * normal
        )
        yield surface(
            name + ("-lid" if lid else "-bowl"),
            points,
            color * (0.92 + 0.1 * np.cos(5 * a) + 0.05 * np.cos(13 * a))[:, :, None],
            True,
            0.155,
        )
    if i == 1 and t >= 14.5:
        yield from seeds(t, centre, (x, y, axis), heights)


def pose(t, *, corner_attributes=None, heights=None):
    if not 0 <= t <= SECONDS:
        raise ValueError("Outside reproductive study")
    organs, attr = mature()
    if corner_attributes is not None:
        corner_attributes.append(attr)
    result = organs[:-28]
    for i, delay in enumerate((1.65, 0, 0.81, 3.32)):
        result.extend(
            reproductive(i, t - delay, np.zeros(12) if heights is None else heights)
        )
    return result
