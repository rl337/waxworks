"""Spring draba in millimetres, evaluated at absolute patch time."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from waxworks.environment.germination import Grain
from waxworks.environment.pimpernel import UP, grid, ramp, surface
from waxworks.environment.pimpernel_fruit import ellipsoid, mix, unit
from waxworks.environment.pimpernel_growth import direction, tube

RUSSET = np.array([0.44, 0.105, 0.031])
ROSETTE_LEAVES = 11
BLADE_ROWS = 32
BLADE_COLS = 24
BLADE_FACES = 2 * BLADE_ROWS * BLADE_COLS
WINE = np.array([0.135, 0.032, 0.041])
POD_LENGTH = 5.05
POD_WIDTH_SCALE = 0.91
GREEN = np.array([0.102, 0.202, 0.03])
STRAW = np.array([0.42, 0.254, 0.083])
U = np.linspace(0, 1, 15)[:, None]
V = np.linspace(-1, 1, 9)[None, :]
FLOWERS = 7
SEPTUM_FACES = 2 * (len(U) - 1) * (V.size - 1)


@lru_cache(maxsize=1)
def grain():
    """A slightly flattened 0.54 mm grain, reusable in the opening and pods."""
    b = np.linspace(0.01, pi - 0.01, 6)[:, None]
    a = np.arange(8) * pi / 4
    points = np.stack(
        np.broadcast_arrays(
            0.174 * np.sin(b) * np.cos(a),
            0.088 * np.sin(b) * np.sin(a),
            0.27 * np.cos(b),
        ),
        axis=-1,
    )
    return surface("grain", points, RUSSET, True, 0.09)


def half_width(u):
    return POD_WIDTH_SCALE * (0.018 + 1.32 * np.sin(pi * u) ** 0.48 * (0.90 + 0.20 * u))


def contents(name, origin, x, y, axis, size, age, *, sparse=False):
    """Two ranks per margin in each chamber, with short curved funicles."""
    _, p, rgb, normals, bump = grain()
    j = np.arange(48)
    if sparse:
        j = j[j // 6 % 2 == 1]
    row = j // 6
    outer = row % 2
    face = np.where(j < 24, 1.0, -1.0)
    across = np.where(row // 2 % 2 == 0, 1.0, -1.0)
    u = (
        0.157
        + (0.135 - 0.025 * outer) * (j % 6)
        + 0.068 * outer
        + 0.006 * np.sin(2.3 * j)
    )
    offset = (
        0.29
        + outer * (0.49 - 0.092 * (j % 6 == 0) + 0.032 * (j % 6 == 4))
        + 0.015 * np.cos(2.7 * j)
    )
    seeds = origin + size * (
        (POD_LENGTH * u)[:, None] * axis
        + (POD_WIDTH_SCALE * offset * across)[:, None] * x
        + 0.148 * face[:, None] * y
    )
    elapsed = np.maximum(0, age - 9.41 - 0.044 * (j % 6) - 0.013 * row)

    # Detach at the seed end. The loose stalk stays on the replum.
    at = np.clip(u + 0.056 * np.cos(j * 2.2), 0.12, 0.88)
    rim = origin + size * (
        (POD_LENGTH * at)[:, None] * axis + (half_width(at) * across)[:, None] * x
    )
    q = np.linspace(0, 1, 6)[None, :, None]
    arch = face[:, None, None] * y * size * np.sin(pi * q) * 0.115
    slack = np.minimum(1, elapsed * 9)[:, None, None]
    path = (
        rim[:, None, :]
        + q * (seeds - rim)[:, None, :] * (1 - 0.74 * slack)
        + arch * (1 - 0.8 * slack)
    )
    ribbon = 0.018 * size * axis
    edges = np.stack([path - ribbon, path + ribbon], axis=2)
    triangles = edges.reshape(len(j), -1, 3)[:, grid(6, 2, False)].reshape(-1, 3, 3)
    yield (
        name + "funicles",
        triangles,
        np.tile([0.92, 0.71, 0.38], (len(triangles), 1)),
        np.tile(np.rint(127 * y).astype("i1"), (len(triangles), 3, 1)),
        0.0,
    )
    fall = np.minimum(elapsed, np.sqrt(np.maximum(0, seeds[:, 2] - 0.49) / 48))
    seeds += (
        fall[:, None]
        * [1, 1, 0]
        * (face[:, None] * y * 2.1 + np.sin(2.3 * j)[:, None] * x * 1.8)
    )
    seeds[:, 2] -= 48 * fall**2
    angle = across * np.where(
        (outer == 1) & (j % 6 == 0), 0.1, 0.76 + 0.41 * np.sin(3.6 * j)
    ) + fall * (4 + 0.29 * j)
    c, s = np.cos(angle)[:, None], np.sin(angle)[:, None]
    basis = np.stack(
        [c * x + s * axis, np.broadcast_to(y, c.shape[:-1] + (3,)), c * axis - s * x],
        axis=1,
    )

    def rotate(data):
        return (data.reshape(-1, 3) @ basis).reshape(-1, 3, 3)

    # Apply the same transverse fit to both ranks after rotating each seed.
    # Normals follow the inverse transpose of that stretch.
    local = rotate(p)
    local += (POD_WIDTH_SCALE - 1) * (local @ x)[..., None] * x
    n = rotate(normals)
    n += (1 / POD_WIDTH_SCALE - 1) * (n @ x)[..., None] * x
    n *= 127 / np.maximum(1e-12, np.linalg.norm(n, axis=-1, keepdims=True))
    vertices = seeds[:, None, None, :] + size * local.reshape(len(j), -1, 3, 3)
    yield (
        name + "seeds",
        vertices.reshape(-1, 3, 3),
        (rgb[None, :, :] * (0.83 + 0.18 * np.cos(4 * j))[:, None, None]).reshape(-1, 3),
        np.rint(n).astype("i1"),
        bump,
    )


def silicle(name, tip, x, y, axis, age, scale, *, sparse=False, valve_depth=0.58):
    """Two bowed valves peel off a persistent, flat central partition."""
    if not 0.57 <= valve_depth <= 0.75:
        raise ValueError("Invalid valve depth in mm")
    size = scale * (0.073 + 0.927 * ramp(age, 2.6, 5.75))
    dry = ramp(age, 5.85, 8.76)
    u, v = U, V
    span = np.sin(pi * u) ** 0.67
    width = half_width(u) * v
    base = tip + size * ((POD_LENGTH * u)[:, :, None] * axis + width[:, :, None] * x)
    # Fine relief in the dry membrane, pinned to the replum at both edges.
    phase = 39 * u + 3 * v + np.sin(11 * v + 5 * u)
    pleat = np.sin(phase) * np.sin(8 * v + 7 * u)
    base += (size * 0.038 * span * (1 - v * v) * pleat)[:, :, None] * y
    paper = 0.85 + 0.17 * pleat + 0.28 * v**6
    yield surface(
        name + "septum",
        base,
        mix(GREEN, [0.87, 0.90, 0.93], dry) * paper[:, :, None],
    )
    # The replum remains around the partition as the valves separate.
    for edge in (0, -1):
        yield tube(
            name + "rim" + str(edge),
            base[:, edge],
            np.full(len(u), 0.032 * size),
            mix(GREEN, [0.65, 0.48, 0.21], dry),
        )
    yield tube(
        name + "style",
        tip + size * (POD_LENGTH + 0.31 * U[::7]) * axis,
        size * np.array([0.079, 0.057, 0.068]),
        mix(GREEN, STRAW, dry),
    )
    for sign in (-1, 1):
        opening = ramp(age, 8.58 + 0.10 * sign, 9.78 + 0.10 * sign)
        angle = sign * opening * 1.08
        bulge = sign * valve_depth * span**0.48 * (1 - v**6)
        points = base + size * (
            (bulge * cos(angle) + POD_LENGTH * (1 - u) * sin(angle))[:, :, None] * y
            + (POD_LENGTH * (1 - u) * (1 - cos(angle)) + bulge * sin(angle))[:, :, None]
            * axis
        )
        flight = min(1.35, max(0, age - 9.98 - 0.11 * sign))
        points = (
            points
            + sign * y * [1, 1, 0] * flight * 4.8
            - UP * min(48 * flight**2, max(0, points[:, :, 2].min() - 0.42))
        )
        # Pigment stays in valve coordinates as it swings and falls.
        mottling = np.sin(52 * u + sign * 9 * v) * np.sin(19 * v - 32 * u)
        blush = np.clip(0.55 * v**4 + 0.64 * u**6 + 0.14 * mottling, 0, 1)
        skin = mix([0.164, 0.249, 0.024], WINE, blush[:, :, None])
        tint = (
            mix(skin, STRAW, dry)
            * (1 + 0.18 * np.exp(-v * v * 35) + 0.17 * mottling)[:, :, None]
        )
        yield surface(name + "valve" + str(sign), points, tint, bump=0.045)
    yield from contents(name, tip, x, y, axis, size, age, sparse=sparse)


def scape(height, reach, t, crown):
    u = U
    bolt = 0.0001 + 0.0019 * ramp(t, 1, 3) + 0.998 * ramp(t, 4.25, 8.66)
    stretch = ramp(t, 8.4, 14)
    path = crown + bolt * (
        u * (height - 1.4) * (1 + 0.19 * stretch) * UP
        + reach * u**1.84 * direction(1.5)
        + 1.32 * np.sin(pi * u) * direction(0.1)
    )
    return path, bolt, stretch


def bloom_time(j, height):
    # Uneven intervals within each raceme. Keep the filmed lower fruit on cue.
    pauses = (0.0, 0.43, 0.70, 2.58, 2.97, 3.42, 4.15)
    return 7.72 + pauses[j] + 0.14 * sin((height - 53) * 1.31) * sin(1.9 * j)


def attachment(j, t, path, bolt, stretch, height):
    fraction = 1 - j / (FLOWERS - 1)
    age = t - bloom_time(j, height)
    spacing = 1 - 0.82 * (1 - ramp(age, -0.5, 1.6)) * (1 - stretch)
    base = path[-1] - fraction * bolt * (1.8 + 19.2 * stretch) * spacing * UP
    base[:2] = [np.interp(base[2], path[:, 2], path[:, k]) for k in (0, 1)]
    return base, age


@lru_cache(maxsize=512)
def release_tip(j, height, bend, age):
    """Freeze the detachment point even while the raceme continues elongating."""
    t = bloom_time(j, height) + age
    path, bolt, stretch = scape(height, bend, t, 1.4 * UP)
    base, _ = attachment(j, t, path, bolt, stretch, height)
    return pedicel(j, base, age, stretch)[0][-1]


def pedicel(j, base, age, stretch):
    a = j * 2.4 - 0.92
    grow = 0.002 + 0.998 * ramp(age, -5.4, -0.32)
    extension = ramp(age, -0.65, 1.8)
    lift = 0.23 + 0.77 * extension
    along = direction(a)
    axis = unit(along * (0.62 + 0.53 * stretch) + UP)
    # Twist the flattened fruits around their own stalks.
    twist = 0.61 * sin(1.7 * j + 0.55)
    lateral = direction(a + pi / 2)
    x = cos(twist) * lateral + sin(twist) * np.cross(axis, lateral)
    y = np.cross(axis, x)
    length = (4.9 - 0.48 * j) + stretch * (4.7 - 0.35 * j)
    stalk = base + grow * (
        U * length * lift * along
        + UP
        * (0.47 + 0.53 * extension)
        * ((3.25 + 0.21 * j + 1.9 * stretch) * U + 0.63 * U**2)
    )
    return stalk, grow, x, y, axis


def pistil(name, tip, x, y, axis, size):
    """Fluted ovary narrowing into a short style and a papillose stigma."""
    z = np.linspace(0, 1, 25)[:, None]
    a = np.arange(32)[None, :] * pi / 16
    spoke = np.cos(a)[:, :, None] * x + np.sin(a)[:, :, None] * y
    radius = (0.108 + 0.246 * np.sin(pi * z**0.8) ** 0.85) * (1 + 0.065 * np.cos(4 * a))
    body = tip + size * (radius[:, :, None] * spoke + 0.87 * z[:, :, None] * axis)
    yield surface(
        name + "ovary",
        body,
        np.array([0.14, 0.276, 0.014])
        * (0.85 + 0.17 * np.cos(4 * a) + 0.18 * z)[:, :, None],
        True,
        0.045,
    )
    b = pi * z
    relief = np.sin(11 * a + 17 * b) * np.cos(7 * a - 9 * b)
    crown = 0.174 * np.sin(b) * (1 + 0.09 * np.cos(6 * a) + 0.1 * relief)
    h = 0.89 + 0.105 * np.cos(b) + 0.017 * relief * np.sin(b)
    yield surface(
        name + "stigma",
        tip + size * (crown[:, :, None] * spoke + h[:, :, None] * axis),
        np.array([0.59, 0.64, 0.095]) * (1 + 0.38 * relief)[:, :, None],
        True,
        0.16,
    )


def stamens(name, tip, x, y, axis, size, opening):
    """Four long and two short stamens with paired pollen sacs."""
    for k in range(6):
        a = 0.33 + pi / 4 + k * pi / 3
        ray = cos(a) * x + sin(a) * y
        side = cos(a) * y - sin(a) * x
        height = (0.72 if k % 3 == 0 else 0.93) + 0.036 * sin(3.9 * k)
        # Rise around the ovary from the receptacle, bending inward near the tip.
        radius = 0.216 + 0.24 * np.sin(pi * U * 0.83) + (0.11 + 0.105 * opening) * U
        path = tip + size * (radius * ray + (0.015 + height * U) * axis)
        yield tube(
            name + "filament" + str(k),
            path,
            size * (0.041 - 0.016 * U[:, 0]),
            [0.55, 0.61, 0.118],
        )
        tilt = 0.32 + 0.23 * sin(2.4 * k) + 0.32 * opening
        long = axis * cos(tilt) - ray * sin(tilt)
        outward = ray * cos(tilt) + axis * sin(tilt)
        b = np.arange(24)[None, :] * pi / 12
        grain = np.sin(13 * b + 23 * U + k) * np.cos(37 * U - 7 * b)
        span = np.sin(pi * U) ** 0.55
        profile = span * (1 + 0.07 * grain)
        width = 0.143 * profile * np.cos(b)
        depth = 0.092 * profile * np.sin(b) * (1 - 0.65 * np.exp(-19 * np.cos(b) ** 2))
        length = 0.31 * (U - 0.37) + 0.018 * np.cos(2 * b) * span
        sacs = path[-1] + size * (
            width[:, :, None] * side
            + depth[:, :, None] * outward
            + length[:, :, None] * long
        )
        colour = (
            np.array([0.96, 0.57, 0.014])
            * (0.96 + 0.22 * grain - 0.33 * np.exp(-19 * np.cos(b) ** 2))[:, :, None]
        )
        yield surface(name + "anther" + str(k), sacs, colour, True, 0.105)


def flower(j, base, age, stretch, height, bend, *, sparse=False):
    name = f"raceme{j}/"
    stalk, grow, x, y, axis = pedicel(j, base, age, stretch)
    yield tube(
        name + "pedicel",
        stalk,
        np.full(len(U), 0.074 * grow),
        mix(mix(GREEN, WINE, 0.55), [0.62, 0.41, 0.13], ramp(age, 7, 10)),
    )
    tip = stalk[-1]
    u, v = U, np.linspace(-1, 1, 33)[None, :]
    opening = ramp(age, -0.4, 1.25)
    fade = ramp(age, 2, 2.86)
    # Green pistil surrounded by two short and four long stamens.
    size = grow * (1 - 0.97 * fade)
    yield ellipsoid(
        name + "receptacle",
        tip - 0.025 * grow * axis,
        (x, y, axis),
        grow * np.array([0.327, 0.327, 0.095]) * (1 - 0.65 * ramp(age, 2.8, 3.9)),
        GREEN,
    )
    yield from pistil(name, tip, x, y, axis, size)
    yield from stamens(name, tip, x, y, axis, size, opening)
    for k in range(4):
        b = k * pi / 2 + 0.33
        radial, side = x * cos(b) + y * sin(b), y * cos(b) - x * sin(b)
        # Round each lobe independently, keeping a deep shared cleft.
        arc = np.sqrt(np.maximum(0, 1 - (2 * np.abs(v) - 1) ** 2))
        length = (1.98 + 0.34 * arc - 0.99 * np.exp(-v * v * 50)) * u
        width = 0.81 * v * (0.08 + 0.92 * np.sin(1.88 * u) ** 0.75)
        # Integrate the tangent of a bent blade. The distal end rolls back
        # during emergence and relaxes as the petal spreads.
        curvature = 1.24 * sin(pi * opening) + 0.11 * opening
        angle = 1.47 - 1.06 * opening + 0.07 * sin(j + 3 * k) + 0.22 * fade
        mid = angle + curvature * (0.44 - 0.5 * u)
        travel = length * (0.69 + 0.31 * opening) * np.sinc(0.5 * curvature * u / pi)
        r = 0.32 + travel * np.cos(mid) + 0.19 * (1 - opening) * np.sin(pi * u)
        h = travel * np.sin(mid) + 0.12 * v * v * u + 0.085 * fade * np.sin(10 * v) * u
        # Fold the two lobes inward while the calyx still surrounds them.
        tucked = 1 - ramp(age, -0.23, 0.48)
        folded = 0.30 + 0.30 * np.sin(pi * u) + 0.11 * u - 0.15 * u**5
        r = r * (1 - tucked) + folded * tucked
        h *= 1 - 0.105 * tucked
        width *= (0.47 + 0.53 * opening) * (1 - 0.27 * tucked)
        # The folded corolla wraps around the stamens before unfurling.
        clearance = 0.295 + (0.355 + 0.10 * opening) * np.sin(
            np.minimum(1, h / 0.82) * pi / 2
        )
        clearance *= 1 - 0.55 * np.clip((h - 1.08) / 0.39, 0, 1) ** 2
        r = 0.5 * (r + clearance + np.sqrt((r - clearance) ** 2 + 0.001))
        # Longitudinal ribs fan along each lobe in its own material coordinates.
        phase = 26 * v + 0.44 * np.sin(5 * u + k) + 0.8 * u * v
        ribs = np.sin(phase) + 0.47 * np.sin(1.66 * phase + j)
        ridge = 0.011 * ribs * np.sin(2.6 * u)
        r -= ridge * np.sin(mid)
        h += ridge * np.cos(mid)
        points = tip + grow * (
            r[:, :, None] * radial + width[:, :, None] * side + h[:, :, None] * axis
        )
        drop = min(1.4, max(0, age - 2.71 - 0.085 * k))
        points += radial * [1, 1, 0] * 6 * drop - UP * min(
            48 * drop**2, max(0, points[:, :, 2].min() - 0.41)
        )
        tint = mix(
            [0.14, 0.31, 0.016],
            [0.91, 0.935, 0.96],
            np.clip((u - 0.06) / 0.37, 0, 1)[:, :, None],
        )
        yield surface(
            name + "petal" + str(k),
            points,
            mix(
                tint
                * (0.98 + 0.041 * ribs + 0.018 * np.sin(53 * u + 37 * v))[:, :, None],
                [0.61, 0.395, 0.17],
                fade,
            ),
            bump=0.06,
        )
        peel = ramp(age, -0.46, 0.88)
        # Sepals alternate with petals. Curved margins enclose the folded corolla.
        radial, side = (radial + side) / np.sqrt(2), (side - radial) / np.sqrt(2)
        dome = np.sin(pi * u) ** 0.63
        # Rotate a cupped sepal around its base. Its rolled margins and
        # bowed midline stay in the local frame throughout anthesis.
        bowl = 0.74 * dome - 0.235 * u - 0.29 * v * v * dome
        pitch = 1.405 * peel
        shed = 3.10 + 0.091 * ((k + 2 * j) % 4)
        curl = ramp(age, 2.28, shed)
        flight = max(0, age - shed)
        anchor = release_tip(j, height, bend, shed) if flight else tip
        hood_size = grow
        pitch += 0.58 * curl
        outward = cos(pitch) * radial - sin(pitch) * axis
        along = sin(pitch) * radial + cos(pitch) * axis
        hood = anchor + hood_size * (
            0.235 * radial
            + (bowl - 0.32 * curl * u**2)[:, :, None] * outward
            + ((0.64 - 0.13 * peel) * v * dome)[:, :, None] * side
            + 1.76 * u[:, :, None] * along
        )
        if flight:
            clearance = max(0, hood[:, :, 2].min() - 0.41)
            elapsed = min(flight, (clearance / 48) ** 0.5)
            hood += radial * [1, 1, 0] * (1.7 * elapsed) - UP * 48 * elapsed**2
        yield surface(
            name + "sepal" + str(k),
            hood,
            mix(
                mix(GREEN, WINE, (0.42 * v**4 + 0.26 * (1 - u))[:, :, None]),
                [0.29, 0.12, 0.06],
                ramp(age, 2, 5),
            )
            * (1 + 0.35 * np.exp(-v * v * 60))[:, :, None],
        )
        # Tapered trichomes anchored to the same sepal vertices throughout opening.
        i = np.arange(12)
        col = 2 * ((i * 7 + 3 * k) % 15 + 1)
        roots = hood[2 + (5 * i + k) % 11, col]
        rays = outward + 0.045 * (col[:, None] - 16) * side + 0.32 * along
        ends = roots + hood_size * (0.19 + 0.09 * np.sin(i * 4 + j + k))[:, None] * rays
        delta = 0.017 * hood_size * side
        hairs = np.stack([roots - delta, roots + delta, ends], axis=1)
        normal = np.cross(side, rays)
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        yield (
            name + "trichomes" + str(k),
            hairs,
            np.tile([0.54, 0.59, 0.39], (len(i), 1)),
            np.repeat(np.rint(normal * 127).astype("i1")[:, None, :], 3, axis=1),
            0.0,
        )
    # A few upper fruits stay green as the lower ones shed their valves.
    delay = max(0, j - 3) * 0.21 * max(0, age - 5.75)
    yield from silicle(name, tip, x, y, axis, age - delay, grow, sparse=sparse)


@lru_cache(maxsize=ROSETTE_LEAVES)
def hair_bindings(j):
    """Stable barycentric roots, with extra samples along the margins."""
    rng = np.random.default_rng(701 + j)
    rows = rng.integers(3, BLADE_ROWS - 1, 210)
    cols = rng.integers(0, BLADE_COLS, len(rows))
    cols[:82] = rng.choice([0, BLADE_COLS - 1], 82)
    faces = grid(BLADE_ROWS + 1, BLADE_COLS + 1, False)
    indices = faces[2 * (rows * BLADE_COLS + cols) + rng.integers(0, 2, len(rows))]
    weights = rng.dirichlet(np.ones(3), len(rows))
    outward = (2 * (cols + 0.5) / BLADE_COLS - 1) ** 5
    return indices, weights, outward, rng.uniform(0, 2 * pi, len(rows))


def leaf_hairs(j, points, grow, along, side, elevation, dry, *, fork_spread=0.6):
    """Forked hairs follow the blade as it uncurls, including both margins."""
    indices, weights, outward, phase = hair_bindings(j)
    roots = (points.reshape(-1, 3)[indices] * weights[:, :, None]).sum(axis=1)
    normal = cos(elevation) * UP - sin(elevation) * along
    tangent = sin(elevation) * UP + cos(elevation) * along
    length = grow * (0.173 + 0.061 * np.cos(phase))
    fork = roots + length[:, None] * (0.58 * normal + outward[:, None] * side)
    branch = np.sin(phase)[:, None] * side + np.cos(phase)[:, None] * tangent
    width = grow * 0.018 * tangent
    ends = fork + length[:, None] * (0.47 * normal + 0.48 * outward[:, None] * side)
    if not 0.25 <= fork_spread <= 0.95:
        raise ValueError("Invalid hair fork spread")
    tips = fork_spread * length[:, None] * branch
    hairs = np.concatenate(
        [
            np.stack([roots - width, roots + width, fork], axis=1),
            np.stack([fork - width, fork + width, ends + tips], axis=1),
            np.stack([fork - width, fork + width, ends - tips], axis=1),
        ]
    )
    return (
        f"leaf_hairs{j}",
        hairs,
        np.tile(mix([0.56, 0.63, 0.42], STRAW, dry), (len(hairs), 1)),
        np.tile(np.rint(127 * normal).astype("i1"), (len(hairs), 3, 1)),
        0.0,
    )


def draba(rng, height, t, *, sparse=False, seed=Grain(), leaves=None):
    yield seed.shell()
    organs, crown = seed.growth(t)
    yield from organs
    yield from (leaves or _procedural_leaves)(t, crown)
    reach = rng.uniform(-6, 6)
    path, bolt, stretch = scape(height, reach, t, crown)
    yield tube(
        "scape",
        path,
        bolt * np.linspace(0.23, 0.114, len(path)),
        mix(mix(GREEN, WINE, 0.66), [0.54, 0.33, 0.09], ramp(t, 14, 21)),
    )
    for j in range(FLOWERS):
        base, age = attachment(j, t, path, bolt, stretch, height)
        yield from flower(j, base, age, stretch, height, reach, sparse=sparse)



def _procedural_leaves(t, crown):
    u = np.linspace(0, 1, BLADE_ROWS + 1)[:, None]
    v = np.linspace(-1, 1, BLADE_COLS + 1)[None, :]
    for j in range(-2, ROSETTE_LEAVES):
        first = j < 0
        a = (j * pi + 0.32) if first else j * 2.4
        along, side = direction(a), direction(a + pi / 2)
        age = t - (0.85 if first else 1.42 + 0.33 * j)
        grow = 0.002 + 0.998 * ramp(age, 0, 1.88 if first else 3.55)
        unfold = ramp(age, 0.35, 2.42)
        dry = ramp(age, 4.8 if first else 12.2, 7.2 if first else 19.2)
        span = 0.012 + np.sin(pi * u ** (1.2 if first else 1.45)) ** 0.64
        reach = (2.35 if first else 12 - j * 0.61) * grow
        width = (0.74 if first else 1.98) * span * grow
        elevation = (
            1.12 * (1 - unfold) + (0.19 if first else 0.08 + 0.076 * j) - 0.19 * dry
        )
        fleck = np.sin(71 * u + 17 * v + j) * np.sin(13 * u - 37 * v + 3 * j)
        crinkle = 0.024 * fleck + 0.036 * np.sin(29 * u - 8 * np.abs(v) + j)
        points = (
            crown
            + (reach * u * cos(elevation))[:, :, None] * along
            + (width * v)[:, :, None] * side
            + (
                reach * u * sin(elevation)
                + width * (0.43 + crinkle + 0.34 * v * v - 0.09 * np.exp(-v * v * 45))
            )[:, :, None]
            * UP
        )
        # The oldest outer leaves blush at the tips and edges first.
        edge = np.clip(0.86 * v**6 + 0.8 * u**4 + 0.12 * fleck, 0, 1)
        blush = ramp(age, 1.5, 6.8) * (0.48 + 0.42 * cos(j * 2.3)) if not first else 0.0
        green = mix([0.095, 0.218, 0.021], [0.029, 0.113, 0.017], ramp(age, 0.8, 5.2))
        pigment = mix(green, WINE, (edge * blush)[:, :, None])
        tint = (
            mix(pigment, STRAW, dry)
            * (1 + 0.32 * np.exp(-v * v * 95) + 0.13 * fleck)[:, :, None]
        )
        yield surface(
            ("cotyledon" if first else "rosette") + str(j), points, tint, bump=0.044
        )
        if not first:
            yield leaf_hairs(j, points, grow, along, side, elevation, dry)
