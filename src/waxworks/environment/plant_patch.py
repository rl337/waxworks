"""Small four-species composition study, with a clear capsule landing zone."""

from math import pi, sin

import numpy as np

from waxworks.environment.germination import Grain
from waxworks.environment.pimpernel import UP, ramp, surface
from waxworks.environment.pimpernel_fruit import mix
from waxworks.environment.pimpernel_growth import direction
from waxworks.environment.spring_draba import draba

DRABA = ((-36, 5, 53), (-26, 17, 49), (-44, 19, 57), (32, 20, 50), (43, 14, 55))
AIRA = ((-52, -7), (-33, -12), (-19, -21), (-6, 31), (18, 30), (47, -8), (56, 10))
POA = ((-48, 24), (44, 33), (-17, 35))


HAIR_HALF_MM = (0.15, 0.25)
BLUE_HALF_MM = (0.49, 0.89)
DRY_BLADE = (0.36, 0.229, 0.06)


def grass(rng, blue, t, *, crown=None, width_scale=1.0, fold_scale=1.0):
    """A continuous leaf surface from split basal sheath to free blade."""
    if not (0.5 <= width_scale <= 1.5 and 0.5 <= fold_scale <= 1.5):
        raise ValueError("Grass dimensions outside the study range")
    # Reserve six cross sections below the collar, even on a short shoot.
    s = np.linspace(0, 1, 7)[:-1, None]
    u = np.linspace(0, 1, 19)[:, None]
    v = np.linspace(-1, 1, 11)[None, :]
    for j in range(13 if blue else 19):
        theta = j * 2.4 + rng.uniform(-0.3, 0.3)
        along, side = direction(theta), direction(theta + pi / 2)
        width = width_scale * rng.uniform(*(BLUE_HALF_MM if blue else HAIR_HALF_MM))
        height = rng.uniform(16, 31) if blue else rng.uniform(12, 24)
        arc = rng.uniform(0.12, 0.61)
        reach = rng.uniform(4, 13)
        age = t - 0.45 - j * (0.54 if blue else 0.39) - 0.22 * sin(theta)
        elongation = ramp(age, -0.75, 5.6)
        sheath_height = height * (0.052 + 0.13 * ramp(age, -0.9, 2.5))
        radius = width * 0.36
        offset = 1.5 * along * ramp(t, 1.5, 5.6)
        emergence = 0.001 + 0.999 * ramp(age, -0.3, 1.1)
        sheath = (
            (s**1.4)[:, :, None] * offset
            + (sheath_height * s)[:, :, None] * UP
            + (0.14 + 0.86 * s)[:, :, None]
            * radius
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
        fold = fold_scale * (abs(v) * 0.39 if blue else v * v * 0.82)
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
        points[:, :, 2] *= 1 - 0.28 * senescence * tip**2
        # Unopened sheaths stay inside the grain. Widen the first narrow
        # rolled blade gradually as the emerging axis turns upwards.
        points[:, :, :2] *= emergence * (0.07 + 0.93 * ramp(age, 0.55, 3.6))
        points[:, :, 2] *= emergence * ramp(t, 0.98 + min(j, 3) * 0.22, 3.8)
        if crown is not None:
            points += crown
        color = mix(color, DRY_BLADE, (senescence * tip**2)[:, :, None])
        yield surface("blade" + str(j), points, color)


def combined(organs):
    return tuple(np.concatenate([o[k] for o in organs]) for k in (1, 2, 3))


def patch_seed(species, i):
    heading = -0.31 + 2.4 * i
    pitch = 0.14 * sin(1.7 * i + 1.5)
    if species == "draba":
        return Grain(heading=heading, pitch=pitch)
    return Grain(
        0.702, 0.183, 0.141, heading + (0.8 if species == "poa" else 2.9), pitch
    )


def neighbours(t, *, supports=None):
    def origin(species, i, x, y):
        return np.array([x, y, -0.32 if supports is None else supports[species, i]])

    rng = np.random.default_rng(97)
    for i, (x, y, h) in enumerate(DRABA):
        parts = list(
            draba(
                rng,
                h,
                t - (0.0, 0.64, 0.19, 1.06, 0.91)[i],
                sparse=i % 2 == 1,
                seed=patch_seed("draba", i),
            )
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
        yield f"draba-{i}", origin("draba", i, x, y) + points, rgb, normals, 0.032
    rng = np.random.default_rng(97)
    for species, layout in [("aira", AIRA), ("poa", POA)]:
        for i, (x, y) in enumerate(layout):
            # Each tuft emerges from a single grain at ground level.
            age = t - 0.18 * (i % 3)
            seed = patch_seed(species, i)
            parts, crown = seed.growth(age, grass=True)
            parts.append(seed.shell())
            parts.extend(grass(rng, species == "poa", age, crown=crown))
            points, rgb, normals = combined(parts)
            yield f"{species}-{i}", origin(species, i, x, y) + points, rgb, normals, 0.0
