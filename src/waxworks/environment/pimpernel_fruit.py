"""Flowering, circumscissile dehiscence and a slowed seed drop, in mm."""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin, sqrt

import numpy as np

from waxworks.environment.pimpernel import UP, ramp, seed_profile, surface
from waxworks.environment.pimpernel_growth import age_leaf, folded_lobe, tube
from waxworks.environment.pimpernel_growth import pose as juvenile
from waxworks.environment.shell_contact import separate


@dataclass(frozen=True)
class BloomDetail:
    """Flower-local dimensions in mm. Ratios are independent of opening."""

    tip_ratio: float = 0.64
    hair_spacing: float = 1.0
    hair_reach: float = 0.21
    anther_width: float = 0.249
    petal_gain: float = 1.0
    cleft: float = 0.28
    dry_delay: float = 0.0
    mottle: float = 1.0
    release_delay: float = 0.0

    def __post_init__(self):
        bounds = ((self.tip_ratio, 0.3, 1), (self.hair_spacing, 0.5, 1.5),
                  (self.hair_reach, 0.1, 0.35), (self.anther_width, 0.16, 0.3),
                  (self.petal_gain, 0.6, 1.2), (self.cleft, 0, 0.45),
                  (self.dry_delay, -0.5, 0.5), (self.mottle, 0, 2),
                  (self.release_delay, 0, 0.5))
        if any(not lo <= value <= hi for value, lo, hi in bounds):
            raise ValueError("Bloom dimensions outside the study range")


SECONDS = 24
ABSCISSION = 10.8
FRUIT_SET = ABSCISSION + 0.66
RELEASE = 19.6
GRAVITY = 9810 / 12**2


def unit(a):
    return a / np.linalg.norm(a)


def mix(a, b, w):
    return np.asarray(a) * (1 - w) + np.asarray(b) * w


@lru_cache(maxsize=12)
def seed_mesh(index):
    u = np.linspace(0.003, pi - 0.003, 25)[:, None]
    v = np.linspace(0, 2 * pi, 40, endpoint=False)[None, :]
    r, color = seed_profile(u, v, index)
    local = np.stack(
        [
            0.394 * r * np.sin(v),
            0.343 * r * np.cos(v),
            np.broadcast_to(0.555 * np.cos(u), r.shape),
        ],
        axis=-1,
    )
    # Spin around the centre of the sampled mesh to avoid a false wobble.
    local -= local[1:-1].mean((0, 1)) * (len(u) - 2) / (len(u) - 1) + (
        local[0] + local[-1]
    ).mean(0) / (2 * (len(u) - 1))
    return local, color


def ellipsoid(name, centre, axes, radii, color, *, cleft=0):
    u = np.linspace(0.003, pi - 0.003, 11)[:, None]
    v = np.linspace(0, 2 * pi, 16, endpoint=False)[None, :]
    x, y, z = axes
    radial = radii[0] * np.cos(v)[:, :, None] * x + radii[1] * np.sin(v)[:, :, None] * y
    # Paired sacs share the same closed topology at every sampling level.
    # Pin the poles and the broad axis. Only indent the two facing walls.
    if cleft:
        radial = radial * (1 - cleft * np.exp(-15 * np.sin(v)**2))[..., None]
    points = (
        centre
        + (np.sin(u))[:, :, None] * radial
        + (radii[2] * np.cos(u))[:, :, None] * z
    )
    return surface(name, points, color, True, 0.017)


@lru_cache(maxsize=1)
def _handoff():
    attributes, leaves = [], {}
    organs = juvenile(24 - 1 / 24, corner_attributes=attributes, leaf_states=leaves)
    return organs, attributes[0], leaves


def mature():
    return _handoff()[:2]


@lru_cache(maxsize=4)
def mature_bud(i):
    return [o for o in mature()[0] if o[0].startswith(f"bud{i}-")]


def attachment(i):
    # Recover the end rings of the actual pedicel, including delays in bud growth.
    triangles = mature_bud(i)[0][1]
    return triangles[:32:2, 0].mean(0), triangles[-32::2, 2].mean(0)


def flower_frame(i, t):
    base, tip = attachment(i)
    heading = unit((tip - base) * [1, 1, 0])
    opening = ramp(t, 0, 3.7)
    bow = ramp(t, 7.25, ABSCISSION)
    bend = ramp(t, FRUIT_SET + 0.48, 15)
    u = np.linspace(0, 1, 13)[:, None]
    start = (
        base
        + u * (tip - base)
        + UP * 1.6 * u * (1 - u) * np.linalg.norm((tip - base)[:2]) / 8.5
    )
    erect = base + heading * 11 * u + UP * (8 * u - 2 * u * u)
    arch = base + heading * (19 * u - 1.7 * u**5) + UP * (7 * u - 12 * u**3)
    # The terminal part of the pedicel nods before the fruit adds load.
    # Its tangent at the tip is 9 heading - 10 up at abscission.
    nod = erect - 2 * u**5 * (0.2 * heading + 1.4 * UP)
    path = mix(mix(mix(start, erect, opening), nod, bow), arch, bend)
    bloom = unit(
        mix(
            0.73 * heading + 0.684 * UP,
            unit(0.48 * heading + np.array([0.04, -0.62, 0.89])),
            opening,
        )
    )
    # Swing through the outward horizontal, avoiding a twist at vertical.
    lowered = unit(0.9 * heading - UP)
    nod_axis = unit(mix(bloom, lowered, bow) + 2 * bow * (1 - bow) * heading)
    axis = unit(mix(nod_axis, unit(0.17 * heading - UP), bend))
    side = unit(np.cross(UP, heading))
    front = unit(np.cross(side, axis))
    return path, front, np.cross(axis, front), axis


def seeds(t, centre, axes, heights, *, delay=0):
    x, y, axis = axes
    for j in range(12):
        angle = j * pi / 3 + (j // 6) * pi / 6
        radial = x * cos(angle) + y * sin(angle)
        start = centre + 1.22 * radial + (0.62 if j < 6 else -0.62) * axis
        time = max(0, t - RELEASE - delay - 0.023 * j)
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
        local, color = seed_mesh(j)
        basis = np.stack(
            [cos(spin) * x + sin(spin) * axis, y, cos(spin) * axis - sin(spin) * x]
        )
        yield surface("seed-" + str(j), p + local @ basis, color, True, 0.135)


@lru_cache(maxsize=4)
def abscission_pose(i, detail=BloomDetail()):
    """Cache the attached corolla's last pose for random-access free fall."""
    return {
        name: (triangles, color, normals, bump)
        for name, triangles, color, normals, bump in reproductive(
            i, ABSCISSION, np.zeros(12), detail=detail
        )
        if any(part in name for part in ("-lobe", "-filament", "-hair", "-anther"))
    }


def fallen_corolla(i, t, detail=BloomDetail()):
    path, _, _, axis = flower_frame(i, ABSCISSION)
    elapsed = t - ABSCISSION
    # Gravity projected along the style guides the ring out of the calyx.
    # Carry the exit velocity into free fall without a lateral impulse.
    acceleration = -GRAVITY * axis[2]
    clearance = 2.1
    slide_time = sqrt(2 * clearance / acceleration)
    slide = min(elapsed, slide_time)
    # Solve for the ground crossing to stop the off-camera drift.
    exit_z = path[-1, 2] + axis[2] * clearance
    velocity_z = axis[2] * acceleration * slide_time
    impact = (
        velocity_z + sqrt(velocity_z**2 + 2 * GRAVITY * (exit_z - 0.64))
    ) / GRAVITY
    flight = min(impact, max(0, elapsed - slide_time))
    centre = path[-1] + axis * acceleration * slide * (0.5 * slide + flight)
    centre[2] -= 0.5 * GRAVITY * flight**2
    spin = 2.6 * flight * ramp(flight, 0, 0.38)
    c, s = cos(spin), sin(spin)
    rotation = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    for name, (triangles, color, normals, bump) in abscission_pose(i, detail).items():
        points = (triangles - path[-1]) @ rotation.T + centre
        yield name, points, color, np.rint(normals @ rotation.T).astype("i1"), bump


def sheet_area(p):
    """Area of the same two triangles per quad used by surface()."""
    a, b, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]
    return (
        sum(
            np.linalg.norm(np.cross(e - a, f - a), axis=-1).sum()
            for e, f in ((b, c), (c, d))
        )
        / 2
    )


def drying_color(t, onset, duration, green, straw, retention=0.0):
    """Smooth local pigment change, independent of capsule contraction."""
    w = np.clip((t - onset) / duration, 0, 1)
    return mix(green, straw, (w * w * (3 - 2 * w) * (1 - retention))[..., None])


def reproductive(i, t, heights, *, detail=BloomDetail()):
    name = f"bud{i}"
    old = mature_bud(i)
    if t <= 0:
        yield from old
        return
    path, x, y, axis = flower_frame(i, t)
    tip = path[-1]
    opening = ramp(t, 0, 3.7)
    fade = ramp(t, 7, ABSCISSION)
    fruit = ramp(t, FRUIT_SET, 14.5)
    dry = ramp(t, 14, 18.7)
    stalk = mix([0.143, 0.257, 0.029], [0.233, 0.066, 0.048], ramp(t, 16.1, 19.8))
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
    base, bud_tip = attachment(i)
    bud_scale = np.linalg.norm((bud_tip - base)[:2]) / 8.5
    # Clear the folded corolla before it spreads past the calyx.
    peel = ramp(t, 0, 1.65)
    unfold = ramp(t, 0.65, 3.7)
    lobes, sepals, pigments = [], [], []
    for j in range(5):
        phi = 2 * pi * j / 5 + 0.16 * i
        radial = x * cos(phi) + y * sin(phi)
        side = y * cos(phi) - x * sin(phi)
        u = np.linspace(0, 1, 29)[:, None]
        v = np.linspace(-1, 1, 19)[None, :]
        progress = ramp(t, 0.65 + 0.08 * j, 3.4 + 0.14 * j)
        length = 4.835
        half_width = 0.372 * length * (0.026 + np.sin(pi * u**1.55) ** 0.53)
        # Integrate rotations of strip segments. Their arc lengths survive
        # the loss of projected width and the longitudinal curl.
        pleat = (
            fade
            * 1.34
            * np.sin(
                (12 + 2 * sin(phi)) * (v[:, 1:] - 1 / 18)
                + phi
                + 1.8 * u
                + 0.48 * np.sin(13 * u + phi)
            )
        )

        def across(delta):
            arc = np.pad(np.cumsum(delta, axis=1), ((0, 0), (1, 0)))
            return half_width * (arc - arc[:, 9:10]) / 9

        width = across(np.cos(pleat))
        angle = fade * (0.94 - 1.94 * u[1:] + 0.35 * np.sin(11 * u[1:] + phi))

        def along(delta):
            return (
                length * 0.94 * np.pad(np.cumsum(delta, axis=0), ((1, 0), (0, 0))) / 28
            )

        distance = 0.058 + along(np.cos(angle))
        height = length * (
            u * 0.06
            + 0.158 * np.sin(pi * u)
            + 0.076 * v * v * np.sin(pi * u)
            + 0.032 * np.sin(9 * v + phi) * np.sin(pi * u**3)
            + 0.064 * sin(phi * 3) * u
        )
        if fade:
            rest = np.stack(
                np.broadcast_arrays(length * 0.94 * u, half_width * v, height), axis=-1
            )
        height = 0.045 + height * (1 - fade) + along(np.sin(angle))
        tilt = np.vstack([angle[:1], angle])
        folds = across(np.sin(pleat))
        height += folds * np.cos(tilt)
        distance = distance - folds * np.sin(tilt)
        points = (
            tip
            + distance[:, :, None] * radial
            + width[:, :, None] * side
            + height[:, :, None] * axis
        )
        if fade:
            # Project residual discretisation/stretch error onto rest area.
            root = points[0, 9]
            points = root + (points - root) * sqrt(
                sheet_area(rest) / sheet_area(points)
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
        folded = folded_lobe(i, j, tip, x, y, axis, bud_scale)
        # Uncurl at the margins first and retain the length of each fold.
        w = progress + 0.14 * progress * (1 - progress) * (v * v - u)
        mid = mix(folded, points, w[:, :, None])
        arc = 4 * w * (1 - w) * u
        points = mid + arc[:, :, None] * (0.55 * radial + 0.85 * axis)
        lobes.append(points)
        pigments.append(
            mix(old[1 + j][2][0], mix(red * tint, [0.265, 0.072, 0.018], fade), opening)
        )
        # Sepals remain attached outside the maturing fruit.
        s = np.linspace(0, 1, 13)[:, None]
        q = np.linspace(-1, 1, 7)[None, :]
        a = 2 * pi * j / 5 + q * (0.61 - 0.596 * s**1.38) * (1 - 0.35 * fruit)
        ray = np.cos(a)[:, :, None] * x + np.sin(a)[:, :, None] * y
        r = 0.12 + 0.81 * np.sin(0.88 * pi * s) ** 0.74 + 0.08 * q * q
        r = mix(bud_scale * r, 3.09 * s**0.72, peel) + fruit * 0.46 * np.sin(pi * s)
        h = mix(
            bud_scale * (2.91 * s - 0.09),
            s * (0.27 + 1.96 * fruit) - 0.45 * np.sin(pi * s) - 0.09 * (1 - s),
            peel,
        )
        sepals.append(tip + r[:, :, None] * ray + h[:, :, None] * axis)
    radius = 0.245 + 2.025 * ramp(t, FRUIT_SET + 0.54, 15.25) - 0.17 * dry
    depth = 0.32 + 1.95 * ramp(t, FRUIT_SET, 14.4) - 0.17 * dry
    if t >= 0.01 and t < ABSCISSION + 0.44:
        # Support planes enclose the lobed ovary, including its shoulders.
        # Move each whole strip outward so edges cannot cut through the fruit.
        for j, strip in enumerate(lobes):
            phi = 2 * pi * j / 5 + 0.16 * i
            normal = x * cos(phi) + y * sin(phi)
            throat = 1.41 * radius + 0.06 + 0.18 * ramp(t, 10, ABSCISSION)
            clearance = throat - ((strip - tip) @ normal).min()
            strip += normal * max(0, clearance) * ramp(t, 0.65, 2.1)

            # Adjacent sectors share the edges of a short corolla tube.
            angles = phi + pi / 5 * v.T
            rays = np.cos(angles) * x + np.sin(angles) * y
            collar = tip + throat * rays + np.array([0.0, 0.17])[:, None, None] * axis
            strip[:2] = mix(strip[:2], collar, unfold)

    if 1.65 <= t < ABSCISSION + 0.44:
        # Work relative to the flower so the contact grid follows the stalk.
        frame = np.column_stack([x, y, axis])
        petals, calyx = separate(
            np.asarray(lobes) - tip, np.asarray(sepals) - tip, frame
        )
        # Relax the calyx progressively as the corolla loses contact.
        # Share the largest contact displacement at the fused base.
        h = petals[:, :2] @ axis
        petals[:, :2] += (
            ramp(t, 1.65, 2.25)
            * (h.max(axis=(0, 2), keepdims=True) - h)[..., None]
            * axis
        )
        lobes = petals + tip
        sepals = mix(calyx + tip, sepals, ramp(t, ABSCISSION, ABSCISSION + 0.44))
    for j in range(5):
        if t <= ABSCISSION:
            yield surface(name + "-lobe" + str(j), lobes[j], pigments[j] * detail.petal_gain)
            # Stamens are adnate to the corolla. Anchor each filament
            # to the actual centre of its sector after shell contact.
            phi = 2 * pi * j / 5 + 0.16 * i
            radial = x * cos(phi) + y * sin(phi)
            side = y * cos(phi) - x * sin(phi)
            size = 0.005 + opening * (1 - 0.15 * fade)
            filament = lobes[j][1, 9] + size * (
                axis * (1.29 - 0.3 * fade) * s + radial * (0.58 + 0.28 * fade) * s**1.4
            )
            yield tube(
                name + "-filament" + str(j),
                filament,
                np.linspace(0.064, 0.064 * detail.tip_ratio, len(s)) * size,
                [0.37, 0.028, 0.142],
            )
            # Short violet filament hairs catch light around the dark eye.
            for k in range(5):
                position = 5 + (k - 2) * detail.hair_spacing
                lower = int(position)
                root = mix(filament[lower], filament[lower + 1], position - lower)
                tuft = root + size * s * (
                    side * detail.hair_reach * (-1) ** k + axis * 0.11
                )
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
                np.array([0.165, detail.anther_width, 0.138]) * size,
                [0.99, 0.53, 0.027],
                cleft=detail.cleft,
            )
        sep = old[6 + j]
        # The free tips and exposed edges dry first. Leave a wash of
        # chlorophyll around the attachment, even after the lid comes off.
        phase = 2.4 * j + 1.7 * i
        onset = (
            18.35
            - 4.9 * s
            - 0.54 * q * q
            + 0.28 * sin(phase)
            + 0.16 * np.sin(11 * s + 3 * q + phase)
        )
        sepal = surface(
            sep[0],
            sepals[j],
            drying_color(
                t,
                onset,
                3.2,
                [0.064, 0.174, 0.018],
                [0.39, 0.218, 0.14],
                0.68 * (1 - s) ** 2.2,
            ),
            bump=0.04,
        )
        yield sepal
    if t > ABSCISSION:
        yield from fallen_corolla(i, t, detail)
    # Retain the slender bent style on the lid through separation.
    size = 0.005 + opening * (1 - 0.42 * ramp(t, ABSCISSION, FRUIT_SET + 0.45))
    style = (
        tip
        + axis * (2 * depth + s * size * 1.05)
        + x * fruit * (0.15 * s**2 + 0.14 * s**6)
    )
    # One continuous skin across the equator, including shared normals.
    # Grow axial length first, fill out the shoulders and finally dry down.
    centre = tip + axis * depth
    split = ramp(t, 18.6, 19.55) if i == 1 else 0
    a = np.linspace(0, 2 * pi, 64, endpoint=False)[None, :]
    b = np.linspace(0.002, pi - 0.002, 43)[:, None]
    # One continuous drying front from the style end towards the stalk.
    # Longitude-dependent variation vanishes at both poles.
    onset = (
        15.45 + detail.dry_delay
        - 1.15 * np.cos(b)
        + detail.mottle * np.sin(b) * (0.24 * np.sin(5 * a + i) + 0.13 * np.cos(9 * a + 4 * b))
    )
    # The pollinated ovary pales to ivory, with a rosy blush around
    # the attachment and a warm ochre cap as the wall dries.
    pole = np.cos(b)
    blush = (0.5 - 0.5 * pole) ** 1.6
    ivory = mix([0.88, 0.63, 0.43], [0.34, 0.105, 0.134], blush[..., None])
    young = mix([0.104, 0.235, 0.024], ivory, ramp(t, 12.1, 15.4))
    ripe = mix([0.82, 0.42, 0.047], [0.29, 0.104, 0.075], blush[..., None])
    color = drying_color(t, onset, 2.95, young, ripe)
    ribs = np.cos(5 * a + 0.09 * np.sin(3 * b)) * np.sin(b)
    color *= (1 + 0.078 * ribs - 0.17 * np.maximum(0, -ribs) ** 9)[..., None]
    ray = np.cos(a)[:, :, None] * x + np.sin(a)[:, :, None] * y
    shoulders = (
        1
        - 0.3 * (1 - fruit) * pole
        + fruit * (0.085 * pole + 0.12 * pole**2)
        + (0.045 * (1 - fruit) + 0.018) * ribs
    )
    points = (
        centre
        + radius * (np.sin(b) * shoulders)[:, :, None] * ray
        + depth * np.cos(b)[:, :, None] * axis
    )
    _, triangles, rgb, normals, bump = surface(
        name,
        points,
        color,
        True,
        0.044,
    )
    half = len(triangles) // 2
    yield name + "-bowl", triangles[half:], rgb[half:], normals[half:], bump
    lid = triangles[:half]
    lid_normals = normals[:half]
    if split:
        elapsed = min(max(0, t - 19.55), 0.675)
        origin = (
            centre
            + split * (axis * 4.2 - x * 5.3)
            - x * elapsed * 6
            - UP * 0.5 * GRAVITY * elapsed**2
        )
        angle = split * 1.13
        rotation = np.column_stack(
            [x * cos(angle) - axis * sin(angle), y, axis * cos(angle) + x * sin(angle)]
        ) @ np.stack([x, y, axis])
        style = origin + (style - centre) @ rotation.T
        lid = origin + (lid - centre) @ rotation.T
        lid_normals = np.rint(lid_normals @ rotation.T).astype("i1")
    yield tube(
        name + "-style",
        style,
        np.linspace(0.088, 0.054, len(style)) * size,
        [0.19, 0.061, 0.024],
    )
    yield ellipsoid(
        name + "-stigma",
        style[-1],
        (x, y, axis),
        np.full(3, 0.103 * size),
        mix([0.82, 0.42, 0.063], [0.19, 0.067, 0.024], fruit),
    )
    yield name + "-lid", lid, rgb[:half], lid_normals, bump
    if i == 1 and t >= 14.5:
        yield from seeds(t, centre, (x, y, axis), heights, delay=detail.release_delay)


def pose(t, *, corner_attributes=None, heights=None, detail=BloomDetail()):
    if not 0 <= t <= SECONDS:
        raise ValueError("Outside reproductive study")
    organs, attr = mature()
    if corner_attributes is not None:
        corner_attributes.append(attr)
    leaves = _handoff()[2]
    # Slow colour change at bloom, then accelerate during seed maturation.
    elapsed = 0.28 * t + 10 * ramp(t, 12, 21)
    result = []
    for organ in organs:
        if organ[0] in leaves:
            original, age = leaves[organ[0]]
            result.append(age_leaf(original, age + elapsed))
        elif not organ[0].startswith("bud"):
            result.append(organ)
    for i, delay in enumerate((1.65, 0, 0.81, 3.32)):
        result.extend(
            reproductive(i, t - delay, np.zeros(12) if heights is None else heights, detail=detail)
        )
    return result
