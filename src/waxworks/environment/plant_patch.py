"""Small four-species composition study, with a clear capsule landing zone."""

from math import pi, sin

import numpy as np

from waxworks.environment.pimpernel import UP, ramp, surface
from waxworks.environment.pimpernel_fruit import mix
from waxworks.environment.pimpernel_growth import direction
from waxworks.environment.spring_draba import draba, grain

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
        age = t - 0.45 - j * (0.54 if blue else 0.39) - 0.22 * sin(theta)
        elongation = ramp(age, -0.75, 5.6)
        sheath_height = height * (0.052 + 0.13 * ramp(age, -0.9, 2.5))
        radius = width * 0.36
        offset = 1.5 * along
        emergence = 0.001 + 0.999 * ramp(age, -0.3, 1.1)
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
        # The oldest blades bend and age while the later tillers stay green.
        senescence = ramp(age, 12 if not blue else 16, 22 if not blue else 26)
        tip = np.vstack([0.18 * s, 0.18 + 0.82 * u])
        points[:, :, 2] *= emergence * (1 - 0.28 * senescence * tip**2)
        color = mix(color, [0.36, 0.229, 0.06], (senescence * tip**2)[:, :, None])
        yield surface("blade" + str(j), points, color)


def combined(organs):
    return tuple(np.concatenate([o[k] for o in organs]) for k in (1, 2, 3))


def neighbours(t):
    rng = np.random.default_rng(97)
    for i, (x, y, h) in enumerate(DRABA):
        parts = list(
            draba(rng, h, t - (0.0, 0.64, 0.19, 1.06, 0.91)[i], sparse=i % 2 == 1)
        )
        # Material ranges match plant_textures.blade_coordinates.
        parts.sort(
            key=lambda part: (
                0
                if part[0].startswith("rosette")
                else 1
                if part[0].endswith("/septum")
                else 2
            )
        )
        points, rgb, normals = combined(parts)
        yield f"draba-{i}", np.array([x, y, -0.32]) + points, rgb, normals, 0.032
    rng = np.random.default_rng(97)
    _, kernel, seed_rgb, seed_normals, _ = grain()
    for species, layout in [("aira", AIRA), ("poa", POA)]:
        for i, (x, y) in enumerate(layout):
            # Each tuft emerges from a single grain at ground level.
            parts = list(grass(rng, species == "poa", t - 0.18 * (i % 3)))
            parts.append(
                (
                    "grain",
                    kernel[:, :, [2, 0, 1]] * [2.6, 1.05, 1.6] + UP * 0.54,
                    seed_rgb,
                    seed_normals[:, :, [2, 0, 1]],
                    0.05,
                )
            )
            points, rgb, normals = combined(parts)
            yield f"{species}-{i}", np.array([x, y, -0.32]) + points, rgb, normals, 0.0
