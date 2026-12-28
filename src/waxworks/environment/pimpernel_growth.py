"""Scarlet pimpernel from first leaves to closed buds, in millimetres and seconds."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from waxworks.environment.pimpernel import (
    DURATION,
    UP,
    axis_and_coat,
    blade,
    cotyledon,
    grid,
    growing_tip,
    ramp,
    root_shoot_deformer,
    sample_guide_curve,
    surface,
)

SECONDS = 24
STEPS = 7


def direction(theta):
    return np.array([cos(theta), sin(theta), 0.0])


def shoot_curve(base, t, start, heading, lengths, spread):
    """Accumulate internodes with delayed elongation and increasing load."""
    points = [base]
    for j, length in enumerate(lengths):
        age = t - start - 2.65 * j
        growth = ramp(age, 0, 7.4)
        load = ramp(age, 2.8, 11)
        reach = spread * (0.58 + 0.42 * load) * (1 - 0.15 * j)
        wind = 0.042 * sin(1.68 * t + 0.47 * j + heading) + 0.016 * sin(
            3.1 * t + 0.3 * j
        )
        axis = (
            UP
            + direction(heading + 0.22 * sin(j * 2 + heading)) * reach
            + direction(0.18) * wind * ramp(t, 0, 4)
        )
        axis /= np.linalg.norm(axis)
        initial = 0.462 if not j and start == 0 else 0.009
        delta = (initial + (length - initial) * growth) * axis
        u = np.linspace(0, 1, STEPS + 1)[1:, None]
        arc = direction(heading) * (0.064 * length * growth * np.sin(pi * u))
        points.extend(points[-1] + u * delta + arc)
    return np.array(points)


def tube(name, path, radii, color):
    """Sweep a subtly four-sided profile along a mostly ascending stem."""
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    x = np.cross([0, 1, 0], tangent)
    x /= np.linalg.norm(x, axis=1)[:, None]
    y = np.cross(tangent, x)
    a = np.arange(16) * pi / 8
    r = np.asarray(radii)[:, None] * (1 - 0.075 * np.cos(4 * a))
    pts = (
        path[:, None, :]
        + (r * np.cos(a))[:, :, None] * x[:, None, :]
        + (r * np.sin(a))[:, :, None] * y[:, None, :]
    )
    return surface(name, pts, color, True, 0.045)


@lru_cache(maxsize=64)
def _leaf_pattern(name, detail):
    """Fixed pigment fronts in leaf coordinates, in presentation seconds."""
    rows, cols = 32 * detail + 1, 24 * detail + 1
    u, v = np.meshgrid(np.linspace(0, 1, rows), np.linspace(-1, 1, cols), indexing="ij")
    phase = sum((j + 1) * ord(c) for j, c in enumerate(name)) * 1.731
    # Advance from the distal tip, with unequal margins and smaller,
    # irregular patches between the same lateral veins used for relief.
    d = abs(v)
    branch = (u - 0.36 * d + 0.055 * d * d - 0.025 * v + 0.1) % 0.21 - 0.105
    vein = np.exp(-240 * v * v) + 0.59 * np.exp(-2800 * branch**2) * (1 - d**3)
    mottling = (
        1.5 * np.sin(9 * u + 3 * v + phase)
        + 0.95 * np.cos(21 * u - 5 * v + 2 * phase)
        + 0.5 * np.sin(33 * u + 13 * v + phase)
        + 0.28 * np.cos(69 * u - 26 * v)
    )
    onset = 22.5 + 2.4 * sin(phase) + 14 * (1 - u) - 2.1 * d * d + 2.7 * vein + mottling
    # Localised desiccation is a separate effect. Only a subset show it.
    edge = np.clip((np.maximum(d, u**4) - 0.76) / 0.24, 0, 1)
    scorch = edge**1.4 * np.clip(1.7 * sin(phase + 1.1) + 0.6 * mottling, 0, 1)
    faces = grid(rows, cols, False)
    return tuple(field.ravel()[faces].mean(1)[:, None] for field in (onset, scorch))


def age_leaf(organ, age):
    """Age a blade from its original pigment, never from the previous frame."""
    if age < 14:
        return organ
    name, points, green, normals, bump = organ
    onset, edge = _leaf_pattern(name, 2 if len(points) == 6144 else 1)

    def smooth(x):
        w = np.clip(x, 0, 1)
        return w * w * (3 - 2 * w)

    loss = smooth((age - onset) / 11)
    dry = edge * smooth((age - onset - 3) / 7)
    gold = np.array([0.28, 0.207, 0.027]) * (0.78 + 1.8 * green[:, 1:2])
    pigment = green * (1 - loss) + gold * loss
    pigment = pigment * (1 - dry) + np.array([0.109, 0.038, 0.009]) * dry
    return name, points, pigment, normals, bump


def pair(
    name, node, theta, t, length, radius, first=False, tip=False, *, leaf_states=None
):
    for sign in [-1, 1]:
        phase = theta + (pi if sign < 0 else 0)
        age = t - 0.21 * sign if not (first or tip) else t
        grow = ramp(age, 0, 6.4)
        unfold = ramp(age, 0.4, 5.6)
        load = ramp(age, 3.1, 10.4)
        start_length, start_width, incline, opening = (
            (2.942, 1.028, 0.195 + 0.075 * sign, 1)
            if first
            else ((0.859, 0.273, 0.89, 0.53) if tip else (0.012, 0.004, 1.03, 0.04))
        )
        size = length * (1 + sign * 0.047 * sin(theta * 4))
        angle = incline * (1 - unfold) + unfold * (
            0.42 + 0.205 * sin(phase * 3.7) - 0.45 * load + 0.049 * sin(t * 1.8 + phase)
        )
        organ = blade(
            name + str(sign),
            node + 0.91 * radius * direction(phase + 0.085 * sign * grow),
            phase + 0.085 * sign * grow,
            start_length + (size - start_length) * grow,
            start_width + (0.335 * size - start_width) * grow,
            angle,
            opening + (1 - opening) * unfold,
            False,
            grow,
            detail=2 if name.startswith("main") and not tip else 1,
        )

        # The first two pairs emerged during the seedling shot.
        leaf_age = age + (5.7 if first else 2.8 if tip else 0)
        if leaf_states is not None:
            leaf_states[organ[0]] = (organ, leaf_age)
        yield age_leaf(organ, leaf_age)


def folded_lobe(index, j, tip, x, y, axis, size):
    """Wrapped edges and converging tips form the closed corolla."""
    u = np.linspace(0, 1, 29)[:, None]
    v = np.linspace(-1, 1, 19)[None, :]
    theta = 2 * pi * j / 5 + 0.16 * index + 0.645 * v + 0.51 * (1 - u)
    radius = (0.016 + 0.765 * np.sin(pi * u) ** 0.68) * (0.97 + 0.038 * np.cos(3 * v))
    ray = np.cos(theta)[:, :, None] * x + np.sin(theta)[:, :, None] * y
    return tip + size * ((3.34 * u)[:, :, None] * axis + radius[:, :, None] * ray)


def bud(name, base, theta, age):
    """Closed corolla and five pointed sepals on an axillary pedicel."""
    growth = ramp(age, 0, 6)
    size = 0.002 + growth
    u = np.linspace(0, 1, 13)[:, None]
    path = base + size * (direction(theta) * 8.5 * u + UP * (6 * u - 1.6 * u * u))
    yield tube(
        name + "-pedicel",
        path,
        size * np.linspace(0.108, 0.081, len(path)),
        [0.143, 0.257, 0.029],
    )
    axis = direction(theta) * 0.73 + UP * 0.684
    side = direction(theta + pi / 2)
    axis /= np.linalg.norm(axis)
    front = np.cross(side, axis)
    blush = ramp(age, 0.5, 2.8)
    color = np.array([0.37, 0.036, 0.021]) * (1 - blush) + blush * np.array(
        [0.89, 0.085, 0.022]
    )
    for j in range(5):
        points = folded_lobe(int(name[3:]), j, path[-1], front, side, axis, size)
        yield surface(name + "-lobe" + str(j), points, color)
    for j in range(5):
        v = np.linspace(-1, 1, 7)[None, :]
        phi = j * 2 * pi / 5 + v * (0.61 - 0.596 * u**1.38)
        ray = np.cos(phi)[:, :, None] * front + np.sin(phi)[:, :, None] * side
        r = 0.12 + 0.81 * np.sin(0.88 * pi * u) ** 0.74 + 0.08 * v * v
        calyx = path[-1] + size * (
            (2.91 * u - 0.09)[:, :, None] * axis + r[:, :, None] * ray
        )
        yield surface(name + "-sepal" + str(j), calyx, [0.074, 0.205, 0.021], bump=0.04)


def pose(t, *, corner_attributes=None, leaf_states=None):
    if not 0 <= t <= SECONDS:
        raise ValueError("Time outside vegetative study")
    guide, radii, node, second, _ = sample_guide_curve(DURATION)
    mature = ramp(t, 0, 15)
    main = shoot_curve(
        second, t, 0, 0.18, [5.3, 7.3, 8.4, 7.6, 6.1, 4.8, 2.6], 0.84 * mature
    )
    junction = len(guide) - STEPS - 1
    # The dormant upper nodes are already inside the growing tip at handoff.
    emerged = ramp(t, 0, 2.5)
    guide = np.vstack([guide[:junction], main])
    radius = np.r_[
        radii[:junction] * (1 + 3.4 * mature),
        radii[junction:],
        np.full(len(main) - STEPS - 1, radii[-1]),
    ]
    radius[junction:] = np.interp(
        np.arange(len(main)),
        np.arange(8) * STEPS,
        [0.075 + (0.45 - 0.037 * j) * ramp(t - 2.65 * j, 0, 9) for j in range(8)],
    ) * ramp(t, 0, 3) + radius[junction:] * (1 - ramp(t, 0, 3))
    # Blend the widening stem into the original hypocotyl.
    radius[70 : junction + 1] = np.linspace(radius[70], radius[junction], junction - 69)
    mesh = root_shoot_deformer(len(guide)).deform(guide, radius)
    organs = axis_and_coat(mesh, DURATION, corner_attributes)
    organs.append(
        growing_tip(
            "apex",
            main[STEPS] * (1 - emerged) + main[-1] * emerged,
            radius[-1],
            main[-1] - main[-2],
        )
    )
    for sign in (-1, 1):
        organs.append(cotyledon(t + DURATION, node, sign))
    organs.extend(
        pair(
            "true",
            second,
            0.94 + pi / 2,
            t,
            6.8,
            radius[junction],
            first=True,
            leaf_states=leaf_states,
        )
    )
    for j in range(7):
        theta = 0.95 + j * (pi / 2 + 0.042)
        organs.extend(
            pair(
                "main" + str(j) + "/",
                main[(j + 1) * STEPS],
                theta,
                t - 2.65 * j,
                [8.4, 9.3, 9.1, 8.6, 7.5, 5.6, 3.1][j],
                radius[junction + (j + 1) * STEPS],
                tip=j == 0,
                leaf_states=leaf_states,
            )
        )
    for i, (parent, heading, start, reach) in enumerate(
        [
            (0, 2.51, 3.3, 2.9),
            (0, -0.63, 4.2, 2.2),
            (1, 1.14, 7.1, 2.5),
            (1, 4.09, 8.3, 2.1),
        ]
    ):
        name = "lateral" + str(i) + "/"
        branch = shoot_curve(
            main[parent * STEPS], t, start, heading, [7.1, 8.5, 7.2, 4.5], reach
        )
        branch_radii = 0.003 + np.linspace(0.31, 0.08, len(branch)) * ramp(
            t - start, 0, 8
        )
        organs.append(
            growing_tip(
                name + "apex", branch[-1], branch_radii[-1], branch[-1] - branch[-2]
            )
        )
        organs.append(
            tube(
                name + "stem",
                branch,
                branch_radii,
                [0.156, 0.311, 0.036],
            )
        )
        for j in range(4):
            organs.extend(
                pair(
                    name + str(j) + "/",
                    branch[(j + 1) * STEPS],
                    heading + pi / 2 * (j + 1),
                    t - start - 2.65 * j - 1.5,
                    [7.8, 7.4, 6.7, 4.5][j],
                    branch_radii[(j + 1) * STEPS],
                    leaf_states=leaf_states,
                )
            )
    for i, (j, theta, start) in enumerate(
        [(3, 4.15, 19.3), (4, -0.5, 16.8), (4, 2.65, 17.2), (5, 1.13, 21)]
    ):
        organs.extend(bud("bud" + str(i), main[j * STEPS], theta, t - start))
    return organs
