"""Absolute-time scarlet pimpernel blocking poses in millimetres.

The growth curves are screen choreography. The shell split, root path and
release are inferred, not measured time series. NumPy is a study dependency.
"""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from waxworks.mesh_preview.curve_deformer import CurveDeformer
from waxworks.mesh_preview.weighted_mesh import WeightedMesh

DURATION = 15
UP = np.array([0.0, 0.0, 1.0])
SEED_PITCH = 0.105  # Resting radicle end points slightly down.
NECK = np.array([0.23, -0.08, 0.345])


def ramp(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


@lru_cache(maxsize=32)
def seating_offset(pitch):
    """Keep the lowest testa point embedded in the settled damp bed (mm)."""
    bottom = min(
        (0.39 - (0.63 * x - 0.395) * sin(pitch) + z * cos(pitch)).min()
        for x, _, z, _ in (coat_profile(-1), coat_profile(1))
    )
    return -0.105 - bottom


def root(t, s, *, pitch=SEED_PITCH):
    """Trace a fixed guide curve by extending the tip along it."""
    u = np.asarray(s) * (0.015 + 0.985 * ramp(t, 3, 7.6))
    # Only the exposed collar straightens. Buried coordinates stay fixed.
    bend = ramp(t, 5.35, 7.8) * np.maximum(0, 1 - u / 0.28) ** 3
    return (
        NECK
        + seating_offset(pitch) * UP
        + np.stack(
            [
                0.33 * (1 - np.exp(-7 * u)) + 0.043 * np.sin(9 * u) + 0.226 * bend,
                -0.13 * np.sin(4 * u),
                -1.43 * u**1.18 - sin(pitch) * 2.7 * u * np.exp(-10 * u),
            ],
            axis=-1,
        )
    )


def shoot(t, *, pitch=SEED_PITCH):
    rise = ramp(t, 5.1, 9.7)
    straight = ramp(t, 5.25, 7.65)
    hook = sin(pi * straight)
    node = np.array(
        [
            0.105 + 0.355 * straight,
            0.005 * straight,
            0.39
            + seating_offset(pitch) * (1 - straight)
            + 0.35 * straight
            + 2.35 * rise,
        ]
    )
    second = node + np.array([-0.15, 0.12, 1.52]) * (0.026 + 0.974 * ramp(t, 9.35, 14))
    apex = second + UP * (0.032 + 0.43 * ramp(t, 12.1, 14.7))
    u = np.linspace(0, 1, 31)[:, None]
    stem = (
        (1 - u) * root(t, 0.0, pitch=pitch)
        + u * node
        + np.sin(pi * u)
        * np.array(
            [-0.106 * hook + 0.082 * straight, -0.09 * straight, 0.018 + 0.11 * hook]
        )
    )
    return stem, node, second, apex


def collar_weights(indices):
    """Procedural vertex weights. Every vertex in a ring shares two weights."""
    u = np.clip((np.asarray(indices) - 30) / 17, 0, 1)
    stem = u * u * (3 - 2 * u)
    return np.stack([1 - stem, stem], axis=-1)


def root_shoot_centerline(t, *, pitch=SEED_PITCH):
    """Interpolate the root collar with a cubic Hermite curve.

    The Hermite basis matches both incoming directions. Applying weights
    to the centreline keeps the cross sections from shrinking at the bend.
    """
    stem, node, second, apex = shoot(t, pitch=pitch)
    guide_curve = np.vstack(
        (root(t, np.linspace(0, 1, 41), pitch=pitch)[::-1], stem[1:])
    )
    a, b = 30, 47
    indices = np.arange(a, b + 1)
    u = ((indices - a) / (b - a))[:, None]
    endpoints = guide_curve[[a, b]]
    slopes = np.array(
        [guide_curve[a] - guide_curve[a - 1], guide_curve[b + 1] - guide_curve[b]]
    )
    slopes /= np.linalg.norm(slopes, axis=1, keepdims=True)
    scale = np.linalg.norm(endpoints[1] - endpoints[0])
    tangents = u * (1 - u) * ((1 - u) * slopes[0] - u * slopes[1])
    guide_curve[a : b + 1] = collar_weights(indices) @ endpoints + scale * tangents
    return guide_curve, node, second, apex


def contact_shapes(t, *, pitch=SEED_PITCH):
    """Spherical contact proxies for the swelling coat and growing radicle."""
    beads = root_shoot_centerline(t, pitch=pitch)[0][40::-2]
    coat = []
    for sign in (-1, 1):
        points, _ = _coat_points(t, sign, pitch=pitch)
        # Follow the broad side of the testa through lift and settling.
        for row in (17, 28, 39):
            ring = points[row]
            centre = ring.mean(0)
            coat.append((*centre, 0.63 * np.linalg.norm(ring[0] - ring[-1]) / 2))
    return np.vstack((np.column_stack((beads, axis_radii(t)[40::-2])), coat))


@lru_cache(None)
def grid(rows, cols, closed):
    a = (
        np.arange(rows - 1)[:, None] * cols + np.arange(cols if closed else cols - 1)
    ).ravel()
    b = a + 1
    if closed:
        b = np.where(b % cols == 0, b - cols, b)
    return np.stack([a, b, b + cols, a, b + cols, a + cols], axis=1).reshape(-1, 3)


def surface(name, points, color, closed=False, bump=0.0):
    faces = grid(*points.shape[:2], closed)
    verts = points.reshape(-1, 3)
    triangles = verts[faces]
    a, b, c = triangles.transpose(1, 0, 2)
    normals = np.zeros_like(verts)
    cross = np.cross(b - a, c - a)
    for j in faces.T:
        np.add.at(normals, j, cross)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-22)
    rgb = np.broadcast_to(color, points.shape).reshape(-1, 3)[faces].mean(axis=1)
    return name, triangles, rgb, np.rint(normals[faces] * 127).astype("i1"), bump


@lru_cache(maxsize=2)
def root_shoot_deformer(rings=90):
    """Straight unit-radius rest mesh, weighted once from root to apex."""
    a = np.linspace(0, 2 * pi, 16, endpoint=False)
    z = np.arange(rings)
    points = np.stack(np.broadcast_arrays(np.cos(a), np.sin(a), z[:, None]), axis=-1)
    vertex_weights = collar_weights(z).repeat(16, axis=0)
    mesh = WeightedMesh(
        points.reshape(-1, 3),
        grid(rings, 16, True),
        {"root": vertex_weights[:, 0], "shoot": vertex_weights[:, 1]},
        face_regions={"radicle": (0, 40 * 32), "stem": (40 * 32, (rings - 1) * 32)},
    )
    # Move only the transverse coordinates towards a four-sided stem.
    offset = points * (-0.075 * np.cos(4 * a))[:, None]
    offset[:, :, 2] = 0
    return CurveDeformer(mesh.displace("shoot", offset.reshape(-1, 3)), anchor=30)


def seed_profile(u, az, index):
    """Rounded polygonal testa with scattered raised scales in angular coordinates."""
    pole = np.cos(u)
    sides = (4, 3, 5)[index % 3]
    angle = az + 0.29 * index + 0.12 * np.sin(3 * u)
    lobes = np.cos(sides * angle)
    # Broad, nearly flat distal face narrows towards the hilum.
    radius = np.sin(u) ** (0.76 + 0.23 * pole) * (1 - 0.24 * pole)
    radius = radius * (0.98 + 0.088 * lobes + 0.024 * lobes**2 + 0.027 * np.sin(az + u))
    # Irregular raised cells. Wrap azimuth so both seam edges agree.
    rng = np.random.default_rng(1523 + index)
    rows, cols = 16, 32
    centres = rng.uniform(0.14, 0.86, (rows, cols, 2))
    lat, lon = u * rows / pi, az * cols / (2 * pi)
    row, col = np.floor(lat).astype(int), np.floor(lon).astype(int)
    nearest = np.full(radius.shape, 4.0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            jitter = centres[(row + dy) % rows, (col + dx) % cols]
            dist = (lat - row - dy - jitter[..., 0]) ** 2 + (
                lon - col - dx - jitter[..., 1]
            ) ** 2
            nearest = np.minimum(nearest, dist)
    scales = np.exp(-11 * nearest) * np.sin(u) ** 1.5
    radius *= 1 + 0.046 * scales
    pigment = (
        np.array([0.031, 0.014, 0.013])
        * (0.81 + 0.16 * lobes + 0.14 * np.sin(5 * az + 3 * u + index))[..., None]
    )
    pigment += scales[..., None] * [0.045, 0.024, 0.012]
    return radius, pigment


@lru_cache(maxsize=2)
def coat_profile(sign):
    u = np.linspace(0.004, pi - 0.004, 57)[:, None]
    v = np.linspace(0, pi, 45)[None, :]
    # One repeatable fracture shared by both lips, with coarse excursions
    # and finer teeth. Both ends of the seam converge at the poles.
    rng = np.random.default_rng(1523)
    teeth = rng.uniform(-0.115, 0.115, u.shape)
    az = sign * v + np.sin(u) * (0.126 * np.sin(8 * u) + 0.073 * np.sin(21 * u) + teeth)
    radius, pigment = seed_profile(u, az, 0)
    return np.cos(u), 0.47 * radius * np.sin(az), 0.40 * radius * np.cos(az), pigment


def seed_frame(t, node, *, pitch=SEED_PITCH):
    """Cotyledon expansion fills the testa before exceeding its capacity."""
    hydration = ramp(t, 0.45, 2.8)
    pressure = ramp(t, 2.55, 5.15)
    expansion = 0.145 * hydration + 0.26 * pressure
    size = 1 + min(0.145, expansion)
    strain = max(0.0, expansion - 0.145) / 0.26
    lift = ramp(t, 4.95, 7.25)
    tilt = pitch * (1 - lift) + pi / 2 * lift
    axis = np.array([cos(tilt), 0, -sin(tilt)])
    across = np.array([sin(tilt), 0, cos(tilt)])
    centre = node - 0.395 * axis + UP * (0.05 * hydration * (1 - lift))
    return centre, axis, across, size, strain


def _coat_points(t, sign, *, pitch=SEED_PITCH):
    # The halves ride up on the lobes until flattening releases their grip.
    detach = 6.93 + 0.14 * sign
    attached = min(t, detach)
    node = shoot(attached, pitch=pitch)[1]
    centre, axis, across, size, strain = seed_frame(attached, node, pitch=pitch)
    x, y, z, _ = coat_profile(sign)
    # The crack propagates from the radicle end. Expansion behind the
    # advancing front holds each half against the cotyledons.
    split = np.clip(1.65 * strain - 0.325 * (1 - x), 0, 1)
    split = split * split * (3 - 2 * split)
    slip = ramp(t, detach - 0.32, detach + 0.45)
    flight = min(1.0, max(0.0, (t - detach) / 0.9))
    turn = sign * (split * (0.077 + 0.067 * x) + 0.93 * slip)
    lateral = size * (y * np.cos(turn) + z * np.sin(turn)) + sign * (
        split * (0.145 + 0.048 * x) + 0.59 * slip
    )
    vertical = size * (z * np.cos(turn) - y * np.sin(turn))
    pts = centre + (0.63 * size * x)[..., None] * axis + vertical[..., None] * across
    pts[:, :, 1] += lateral
    pts[:, :, 0] -= 0.39 * slip
    pts[:, :, 2] += (0.035 - pts[:, :, 2].min()) * flight**2
    return pts, split


def coat(t, sign, *, pitch=SEED_PITCH):
    points, split = _coat_points(t, sign, pitch=pitch)
    pigment = coat_profile(sign)[-1]
    # Borrow one column from across the split for smooth normals where
    # the shell remains closed. Discard the extra faces before rendering.
    opposite, _ = _coat_points(t, -sign, pitch=pitch)
    weight = np.clip(split * 10, 0, 1)

    def adjacent(edge, inner):
        ghost = 2 * points[:, edge] - points[:, inner]
        return ghost * weight + opposite[:, inner] * (1 - weight)

    padded = np.concatenate(
        [adjacent(0, 1)[:, None], points, adjacent(-1, -2)[:, None]], axis=1
    )
    name, tri, rgb, normals, bump = surface(
        "coat" + str(sign),
        padded,
        np.pad(pigment, ((0, 0), (1, 1), (0, 0)), mode="edge"),
        bump=0.135,
    )

    def trim(data):
        return data.reshape(len(points) - 1, -1, *data.shape[1:])[:, 2:-2].reshape(
            -1, *data.shape[1:]
        )

    return name, trim(tri), trim(rgb), trim(normals), bump


@lru_cache(maxsize=2)
def _reserve_profile(sign):
    # A D-shaped cross section gives each cotyledon a rounded outer
    # surface and a nearly flat inner face against its partner.
    u = np.linspace(0.04, pi - 0.04, 41)[:, None]
    v = np.arange(32) * pi / 16
    angle = sign * np.arccos(np.cos(v))
    r, _ = seed_profile(u, angle, 0)
    # Round the shoulders where the two inner faces meet. A smooth
    # positive part avoids a crease at the edge of the folded reserve.
    y = np.sin(v)
    rounded = (y + np.sqrt(y * y + 0.075)) / (1 + np.sqrt(1.075))
    return np.cos(u), r * np.cos(v), r * rounded


def blade(
    name,
    base,
    theta,
    length,
    width,
    angle,
    age,
    seed_leaf,
    maturity=0.0,
    detail=1,
    *,
    corrugation=0.022,
    vein_relief=0.025,
    edge_curl=0.13,
    tip_taper=1.0,
):
    # A folded blade opens around its midrib. Transverse curvature and
    # secondary veins are expressed in the evolving blade's own coordinates.
    u = np.linspace(0, 1, 32 * detail + 1)[:, None]
    v = np.linspace(-1, 1, 24 * detail + 1)[None, :]
    along = np.array([cos(theta), sin(theta), 0])
    side = np.cross(UP, along)
    span = (0.013 + np.sin(pi * u) ** (0.62 if seed_leaf else 0.87)) * (
        0.77 + 0.42 * u if seed_leaf else 1.15 - 0.34 * u
    )
    # Mature ovate blades widen towards the base, with a pointed apex.
    span += maturity * (0.012 + 2.05 * u**0.51 * (1 - u) ** 0.88 * 1.23 - span)
    if not (0.5 <= tip_taper <= 1.5 and 0 <= vein_relief <= 0.08 and 0 <= edge_curl <= 0.4):
        raise ValueError("Blade section outside the study range")
    span *= 1 + (1 - tip_taper) * u**3
    fold = (1 - age) * 1.06 + 0.12
    transverse = v * width * span
    w = transverse * np.cos(fold)
    bend = length * (u * sin(angle) + (0.095 * age) * np.sin(pi * u))
    edge = (
        abs(transverse) * sin(fold) + width * 0.055 * np.sin(5 * u + theta) * v * span
    )
    veins = np.exp(
        -(((u - 0.23 * abs(v) + 0.025 * np.sin(4 * v)) * 5 % 1 - 0.5) ** 2) * 330
    )
    rib = np.exp(-v * v * 170) + 0.52 * veins
    # Paired, arching lateral veins taper before reaching the margin.
    d = abs(v)
    branch = (u - 0.36 * d + 0.055 * d * d - 0.025 * v + 0.1) % 0.21 - 0.105
    veins_mature = np.exp(-(branch**2) * 2800)
    rib += maturity * (np.exp(-v * v * 240) + 0.59 * veins_mature * (1 - d**3) - rib)
    edge += (
        maturity
        * width
        * span
        * (
            edge_curl * v * v
            + 0.09 * v * np.sin(5 * u + theta)
            + 0.022 * np.cos(12 * u + theta) * v * v
        )
    )
    # Soft troughs midway between successive ribs. Taper into the midrib
    # and the rim so the silhouette stays smooth as the blade unfolds.
    folds = np.sin(pi * branch / 0.21) ** 2
    envelope = (
        (1 - np.exp(-65 * d * d))
        * (1 - d**3)
        * (1 + 0.18 * np.sin(9 * u + theta + 3 * v))
    )
    lift = edge + width * span * (
        vein_relief * rib - corrugation * maturity * envelope * folds
    )
    pts = (
        base
        + (u * length * cos(angle) - lift * sin(angle))[:, :, None] * along
        + w[:, :, None] * side
        + (bend + lift * cos(angle))[:, :, None] * UP
    )
    pigment = np.array([0.161, 0.392, 0.024] if seed_leaf else [0.068, 0.293, 0.017])
    pigment = pigment * (
        1 + 0.22 * (1 - age) + 0.105 * np.sin(8 * u + theta)[:, :, None]
    ) + rib[:, :, None] * [0.136, 0.137, 0.028]
    pigment += maturity * (
        np.array([0.025, 0.113, 0.019])
        * (
            1
            + 0.14 * np.sin(6 * u + theta)
            + 0.12 * v * v
            + 0.045 * np.sin(28 * u + theta) * np.cos(19 * v)
            + 0.045 * np.sin(13 * u + 6 * v)
        )[:, :, None]
        + rib[:, :, None] * [0.081, 0.114, 0.017]
        - pigment
    )
    return surface(name, pts, pigment, bump=0.054)


def sample_guide_curve(t, *, pitch=SEED_PITCH):
    """Sample the guide curve, taper and leaf attachments at presentation time."""
    if not 0 <= t <= DURATION:
        raise ValueError("Time outside pimpernel study")
    stem, node, second, apex = root_shoot_centerline(t, pitch=pitch)
    # Weld the radicle and shoot at one fixed root collar ring. Preserve each
    # organ's own triangle range for identity and diagnostics.
    guide_curve = np.vstack(
        (
            stem,
            np.linspace(node, second, 13)[1:],
            np.linspace(second, apex, 8)[1:],
        )
    )
    return guide_curve, axis_radii(t), node, second, apex


def axis_radii(t):
    age = ramp(t, 5.2, 10)
    s = np.linspace(0, 1, 41)
    neck = 0.029 + 0.022 * ramp(t, 3, 6) + 0.064 * ramp(t, 5.9, 9.6)
    return np.r_[
        neck * (1 - 0.94 * s[::-1] ** 3),
        np.linspace(neck, 0.027 + 0.037 * age, 90 - len(s)),
    ]


def plant_axis(t, *, pitch=SEED_PITCH):
    """Deform the same straight mesh at any growth time."""
    guide_curve, radius, node, second, apex = sample_guide_curve(t, pitch=pitch)
    return root_shoot_deformer().deform(guide_curve, radius), node, second, apex


def growing_tip(name, base, radius, tangent=UP):
    """Close the central shoot above the last pair of lateral primordia."""
    axis = tangent / np.linalg.norm(tangent)
    side = np.cross(axis, [1.0, 0.0, 0.0])
    side /= np.linalg.norm(side)
    u = np.linspace(0, 1, 12)[:, None]
    v = np.arange(16) * pi / 8
    ring = np.cos(v)[:, None] * side + np.sin(v)[:, None] * np.cross(axis, side)
    points = base + radius * (
        (2.65 * u - 0.23)[:, :, None] * axis
        + (0.01 + 1.1 * np.cos(u * pi / 2))[:, :, None] * ring
    )
    return surface(name, points, [0.19, 0.36, 0.048], True, 0.018)


def cotyledon(t, node, sign, *, pitch=SEED_PITCH):
    """A folded reserve lobe unfolds into the same leaf, then senesces."""
    centre, axis, across, size, strain = seed_frame(t, node, pitch=pitch)
    unfold = ramp(t, 6.65 + 0.18 * sign, 10.35 + 0.18 * sign)
    expand = ramp(t, 6.2, 10.95)
    dry = ramp(t, 17.2 + 0.55 * sign, 22.6 + 0.55 * sign)
    fall = ramp(t, 22.6 + 0.55 * sign, 23.8 + 0.55 * sign)
    u = np.linspace(0.001, 0.999, 41)[:, None]
    v = np.arange(32) * pi / 16
    # Cluster samples at both rounded poles of the opening lobes.
    u = 0.5 - 0.5 * np.cos(pi * u)
    span = np.sin(pi * u) ** (0.50 - 0.045 * expand)
    turn = 0.94 + (pi if sign < 0 else 0)
    x, z, y = _reserve_profile(sign)
    flatten = ramp(t, 6.35, 7.6)
    packed = (
        centre
        + (0.603 * size * x)[..., None] * axis
        + (0.36 * size * z * (1 - 0.018 * np.maximum(0, -z)))[..., None] * across
    )
    packed[:, :, 1] += sign * (
        0.006
        + size
        * 0.434
        * y
        * (1 + (0.13 + 0.03 * ramp(t, 3.9, 4.25)) * strain)
        * (1 - 0.66 * flatten)
        + strain * 0.016 * span
    )
    radial = np.array([cos(turn), sin(turn), 0])
    # Match the packed cross-section orientation through the unfolding arc.
    side = -sign * np.cross(UP, radial)
    length = (1.12 + 1.35 * expand) * (1 - 0.32 * dry)
    angle = 1.36 - (1.45 - 0.07 * sign) * unfold - 0.98 * dry + 1.06 * fall
    curl = 0.13 * expand * np.sin(pi * u) + dry * (
        0.14 * np.sin(6 * u + sign) + 0.042 * np.cos(v * 2) * span
    )
    radius = (0.29 + 0.39 * expand) * (1 - 0.44 * dry)
    base = (
        node
        + radial * (0.074 + 1.8 * fall)
        + UP * (0.28 * sin(pi * fall) - 2.80 * fall)
    )
    leaf = (
        base
        + (length * u * cos(angle))[:, :, None] * radial
        + (radius * span * np.cos(v))[:, :, None] * side
    )
    outward = sin(angle) * radial - cos(angle) * UP
    leaf += (length * u * sin(angle) + curl + 0.09 * span * np.cos(v) ** 2)[
        :, :, None
    ] * UP
    leaf += ((0.138 - 0.070 * expand) * span * np.sin(v))[:, :, None] * outward
    blend = ramp(t, 6.95, 8.35)
    points = (1 - blend) * packed + blend * leaf
    green = ramp(t, 2.8, 6.25)
    color = (1 - green) * np.array([0.45, 0.50, 0.14]) + green * np.array(
        [0.073, 0.236, 0.019]
    )
    color = (1 - dry) * color + dry * np.array([0.22, 0.098, 0.021])
    rib = np.exp(-75 * np.cos(v) ** 2)
    return surface(
        "cotyledon" + str(sign),
        points,
        color * (1 + 0.21 * rib + 0.065 * np.sin(13 * u + sign))[:, :, None],
        True,
        0.018,
    )


def pose(t, *, corner_attributes=None, pitch=SEED_PITCH):
    """Sample persistent organs at arbitrary shutter times in seconds."""
    mesh, node, second, apex = plant_axis(t, pitch=pitch)
    organs = axis_and_coat(mesh, t, corner_attributes, pitch=pitch)
    radii = sample_guide_curve(t, pitch=pitch)[1]
    organs.append(growing_tip("apex", apex, radii[-1]))
    for sign in [-1, 1]:
        turn = pi if sign < 0 else 0
        organs.append(cotyledon(t, node, sign, pitch=pitch))
        expand = ramp(t, 9.28 + 0.21 * sign, 14.08 + 0.15 * sign)
        organs.append(
            blade(
                "true" + str(sign),
                second
                + 0.91
                * radii[82]
                * np.array([cos(0.94 + pi / 2 + turn), sin(0.94 + pi / 2 + turn), 0]),
                0.94 + pi / 2 + turn,
                0.022 + 2.92 * expand,
                0.008 + 1.02 * expand,
                1.01 - 0.815 * expand + 0.075 * sign,
                expand,
                False,
            )
        )
        bud = ramp(t, 12, 14.88)
        organs.append(
            blade(
                "tip" + str(sign),
                apex
                + 0.91 * radii[-1] * np.array([cos(0.95 + turn), sin(0.95 + turn), 0]),
                0.95 + turn,
                0.009 + 0.85 * bud,
                0.003 + 0.27 * bud,
                1.09 - 0.20 * bud,
                bud * 0.53,
                False,
            )
        )
    return organs


def axis_and_coat(mesh, t, corner_attributes, *, pitch=SEED_PITCH):
    # Fourth channel controls the leaf-lighting contribution independently
    # of the actual pigment. Expand only at the ray buffer boundary.
    material_attributes = mesh.blend(
        {"root": [0.82, 0.73, 0.52, 0], "shoot": [0.26, 0.43, 0.046, 1]}
    )[mesh.faces]
    if corner_attributes is not None:
        corner_attributes.append(material_attributes.astype("<f4"))
    normals = np.rint(mesh.vertex_normals()[mesh.faces] * 127).astype("i1")
    return [
        (
            "root-to-tip",
            mesh.vertices[mesh.faces],
            material_attributes[:, :, :3].mean(axis=1),
            normals,
            0.052,
        ),
        coat(t, -1, pitch=pitch),
        coat(t, 1, pitch=pitch),
    ]
