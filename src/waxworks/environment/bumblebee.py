"""Seeded female Bombus surface model. Z up, facing +X, bilateral about Y=0.

Geometry helpers work at a 16 mm reference length. The public mesh is in
metres, ordered as named sheets with per-face linear colour and corner normals.
"""

from dataclasses import dataclass
from functools import cached_property
from math import cos, isfinite, pi, sin
from typing import NamedTuple

import numpy as np

from waxworks.assets.asset_instance import AssetInstance
from waxworks.environment.pimpernel import surface
from waxworks.environment.pollen import DRY_RGB, basket_fraction
from waxworks.models.detail import AdaptableDetailObject, DetailLevel, DetailProfile

X, Y, Z = np.eye(3)
BLACK = np.array([0.013, 0.009, 0.008])
GOLD = np.array([0.98, 0.49, 0.032])
CREAM = np.array([0.91, 0.845, 0.69])
GINGER = np.array([0.55, 0.157, 0.025])
CUTICLE = np.array([0.018, 0.011, 0.008])
LEG = np.array([0.048, 0.023, 0.012])


class Part(NamedTuple):
    name: str
    triangles: np.ndarray
    colors: np.ndarray
    normals: np.ndarray
    material: str


@dataclass(frozen=True)
class BeePose:
    """Continuous wing spread, flap angle (radians), leg gathering and tongue reach."""

    spread: float = 0.22
    stroke: float = 0.0
    gather: float = 0.0
    probe: float = 0.18
    antenna_sweep: float = 0.0
    # Optional six distal tarsus targets in metres, negative Y side first.
    feet: tuple[tuple[float, float, float], ...] | None = None

    # Relative rotations in radians, positive values lower the tail and face.
    curl: float = 0.0
    nod: float = 0.0
    flex: float = 0.0

    # Body-local offsets from the toe, in metres, negative fork first.
    claw_offsets: tuple | None = None
    grip: float = 0.0

    def __post_init__(self):
        if self.claw_offsets is not None and (
            np.shape(self.claw_offsets) != (6, 2, 3)
            or not np.isfinite(self.claw_offsets).all()
        ):
            raise ValueError("Expected six finite pairs of claw offsets")
        if self.feet is not None and (
            np.shape(self.feet) != (6, 3) or not np.isfinite(self.feet).all()
        ):
            raise ValueError("Expected six finite foot positions")
        if (
            not all(
                0 <= v <= 1
                for v in (self.spread, self.gather, self.probe, self.flex, self.grip)
            )
            or not -1.0 <= self.antenna_sweep <= 1.0
            or not -1.3 <= self.stroke <= 1.3
            or not -0.38 <= self.curl <= 1.25
            or not -0.35 <= self.nod <= 0.85
        ):
            raise ValueError("Invalid bee pose")


def pitch(angle):
    """Row-vector rotation about the transverse axis."""
    return np.array(
        [[cos(angle), 0, -sin(angle)], [0, 1, 0], [sin(angle), 0, cos(angle)]]
    )


def articulate(part, pivot, angle):
    if not angle:
        return part
    rotation = pitch(angle)
    return part._replace(
        triangles=(part.triangles - pivot) @ rotation + pivot,
        normals=np.rint(part.normals @ rotation).clip(-127, 127).astype("i1"),
    )


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-15)


def sheet(name, points, rgb, material="cuticle", closed=True):
    _, triangles, colors, normals, _ = surface(name, points, rgb, closed)
    return Part(name, triangles, colors, normals, material)


def oval(
    name,
    center,
    radii,
    color=BLACK,
    axes=(X, Y, Z),
    material="cuticle",
    detail=12,
    taper=0.0,
):
    polar = np.linspace(0.003, pi - 0.003, detail + 1)[:, None]
    angle = np.arange(detail * 2) * pi / detail
    z = np.cos(polar)
    width = np.sin(polar) * (1 + taper * z)
    local = np.stack(
        np.broadcast_arrays(width * np.cos(angle), width * np.sin(angle), z), axis=2
    )
    return sheet(name, center + (local * radii) @ np.array(axes), color, material)


def basket_load(
    name, knee, ankle, cross, lateral, tangent, fill, sign, moisture=0.45, packing=0.55
):
    """Pack a load against the outer tibia, wider towards the ankle (mm)."""
    polar = np.linspace(0.003, pi - 0.003, 17)[:, None]
    angle = np.arange(32) * pi / 16
    z = np.cos(polar)
    x = np.sin(polar) * np.cos(angle)
    y = np.sin(polar) * np.sin(angle)
    # The inner face rests just inside the 0.18 mm basket rim. The outer
    # face bulges between the fringes. Preserve topology through filling.
    width = 0.72 * x * (1 + 0.23 * z + 0.055 * sign * x * z)
    depth = 0.08 + np.where(y < 0, 0.10 * y, 0.78 * y) * (1 + 0.10 * z)
    length = 1.09 * z + 0.08 * sign * x
    # Keep the seated face and polar seams pinned. Flatten only the exposed
    # side, retaining discrete irregularities as the leg flexes.
    variation = np.sin(7 * angle + 3 * polar + sign) * np.sin(11 * polar - 4 * angle)
    rough = variation * np.sin(polar) * (1 - 0.65 * packing)
    depth += np.maximum(y, 0) * (0.16 * rough - 0.21 * packing)
    width *= 1 + 0.12 * rough
    local = np.stack([width, depth, length], axis=-1)
    anchor = knee + 0.595 * (ankle - knee) + 0.17 * lateral
    points = anchor + fill * local @ np.array([cross, lateral, tangent])
    shade = (1 + 0.27 * rough)[..., None]
    pigment = np.asarray(DRY_RGB) * (1 - moisture * np.array([0.14, 0.46, 0.55]))
    return sheet(name + "pollen", points, shade * pigment, "pollen")


def tube(name, path, radius, color=LEG, sides=8):
    path = np.asarray(path)
    tangents = unit(np.gradient(path, axis=0))
    ref = np.eye(3)[np.argmin(np.abs(tangents).max(axis=0))]
    u = unit(np.cross(tangents, ref))
    v = np.cross(tangents, u)
    theta = np.arange(sides)[:, None] * 2 * pi / sides
    rings = u[:, None] * np.cos(theta) + v[:, None] * np.sin(theta)
    return sheet(
        name, path[:, None] + rings * np.asarray(radius).reshape(-1, 1, 1), color
    )


def bristles(name, roots, normals, directions, lengths, widths, color, random):
    """Tapered, bent fibre ribbons. The normals follow the coat envelope."""
    count = len(roots)
    axis = unit(directions)
    side = unit(np.cross(axis, random.normal(size=(count, 3))))
    widths = np.broadcast_to(widths, (count,))[:, None]
    lengths = np.broadcast_to(lengths, (count,))[:, None]
    mid = roots + lengths * (axis * 0.39 + normals * 0.21)
    end = roots + lengths * axis
    verts = np.stack(
        (
            roots - side * widths,
            roots + side * widths,
            mid - side * widths * 0.36,
            mid + side * widths * 0.36,
            end,
        ),
        axis=1,
    )
    tri = verts[:, [[0, 1, 2], [1, 3, 2], [2, 3, 4]]].reshape(-1, 3, 3)
    rgb = (
        np.broadcast_to(color, (count, 3))[:, None]
        * np.array([0.74, 0.87, 1.0])[None, :, None]
    ).reshape(-1, 3)
    n = unit(normals + 0.13 * side)
    return Part(
        name,
        tri,
        rgb,
        np.broadcast_to(
            np.repeat(np.rint(n * 127).astype("i1"), 3, axis=0)[:, None], tri.shape
        ),
        "pile",
    )


def pigment(species, queen, region, normal, rng):
    """Assign colours in local body coordinates, before bending the hairs."""
    count = len(normal)
    x, y, z = normal.T
    x = x + rng.normal(0, 0.042, count) + 0.027 * np.sin(9 * y)
    coat = np.tile(BLACK, (count, 1))
    if region == "thorax":
        if species in ("hypnorum", "pascuorum"):
            coat[z > -0.49] = GINGER
            if species == "pascuorum":
                coat[z < 0.36] = [0.67, 0.46, 0.28]
        elif species != "lapidarius":
            coat[(x > 0.29) & (z > -0.55)] = GOLD
            if species == "hortorum":
                coat[(x < -0.51) & (z > -0.15)] = GOLD
    elif region == "abdomen":
        if species == "terrestris":
            coat[(x > -0.10) & (x < 0.55) & (z > -0.63)] = GOLD
            coat[x < -0.47] = [0.73, 0.46, 0.20] if queen else CREAM
        elif species == "lapidarius":
            coat[x < -0.28] = [0.86, 0.065, 0.006]
        elif species == "hypnorum":
            coat[x < -0.49] = CREAM
        elif species == "hortorum":
            coat[x > 0.50] = GOLD
            coat[x < -0.44] = CREAM
        elif species == "pratorum":
            coat[(x > 0.04) & (x < 0.53)] = [0.98, 0.64, 0.044]
            coat[x < -0.60] = [0.91, 0.17, 0.012]
        else:
            coat[rng.random(count) < 0.45 + 0.28 * np.abs(y)] = [0.47, 0.238, 0.09]
            coat[z < -0.29] = [0.72, 0.48, 0.28]
    return coat * rng.uniform(0.62, 1.16, (count, 1))


# Cubic Bezier stations in mm, neck to tail. Each row controls the
# longitudinal position, upper and lower contours, and lateral radius.
THORAX = (
    (3.30, 5.20, 5.16, 0.02),
    (3.04, 7.88, 3.28, 2.61),
    (2.26, 8.79, 2.40, 3.04),
    (0.42, 8.79, 2.36, 3.13),
    (-1.42, 8.79, 2.32, 3.22),
    (-3.18, 8.13, 2.51, 2.38),
    (-3.37, 5.22, 5.18, 0.02),
)
ABDOMEN = (
    (-1.95, 5.12, 5.08, 0.02),
    (-2.79, 7.20, 3.26, 2.40),
    (-3.55, 7.56, 2.86, 3.12),
    (-5.16, 7.38, 2.54, 3.13),
    (-6.77, 7.20, 2.22, 3.14),
    (-9.48, 5.66, 2.34, 1.52),
    (-10.35, 1.09, 1.05, 0.02),
)


def body_shell(name, stations, girth):
    """Loft elliptical cross sections along two tangent-matched cubics."""
    t = np.linspace(0, 1, 25)[:, None]
    basis = np.hstack(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3))
    x, top, bottom, width = np.vstack(
        (basis[:-1] @ stations[:4], basis @ stations[3:])
    ).T
    angle = -np.arange(80) * pi / 40
    y = width[:, None] * girth * np.cos(angle)
    z = ((top + bottom)[:, None] + (top - bottom)[:, None] * np.sin(angle)) * 0.5
    # Tilt the terminal rings down along the curve so the leading edge
    # of the belly rolls underneath the overhanging dorsal surface.
    tilt = np.clip((-x - 4.4) / 5.95, 0, 1) ** 2
    axial = x[:, None] - (0.27 * tilt * (top - bottom))[:, None] * np.sin(angle)
    return sheet(name, np.stack((axial, y, z), axis=2), CUTICLE)


def groom(host, center, p, count):
    """Area-weighted triangle samples and barycentric roots on the actual host."""
    rng = np.random.default_rng(
        [p["seed"], ("head", "thorax", "abdomen").index(host.name)]
    )
    a, b, c = host.triangles.transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    idx = rng.choice(len(area), count, p=area / area.sum())
    weights = rng.dirichlet((1, 1, 1), count)
    roots = np.einsum("ij,ijk->ik", weights, host.triangles[idx])
    normal = unit(np.einsum("ij,ijk->ik", weights, host.normals[idx]))
    normal *= np.where(((roots - center) * normal).sum(1, keepdims=True) > 0, 1, -1)
    if host.name == "head":
        # Clip the brow against each eye in its own tilted coordinate frame.
        for sign, origin, axes, radii in eye_frames(p):
            local = (roots - origin) @ np.linalg.inv(np.array(axes))
            keep = np.linalg.norm(local / (np.array(radii) + 0.075), axis=1) > 1
            roots, normal = roots[keep], normal[keep]
    count = len(roots)
    # Pattern bands follow longitudinal position even when the tail bends.
    markings = normal.copy()
    if host.name == "abdomen":
        markings[:, 0] = (roots[:, 0] + 5.85) / 4.5
    elif host.name == "thorax":
        markings[:, 0] = roots[:, 0] / 3.175
    colors = pigment(p["species"], p["caste"] == "queen", host.name, markings, rng)
    x, y, z = normal.T
    # A continuous flow field combs the dorsal guard hairs back. The
    # undercoat is shorter and less aligned. Vary lean locally in tufts.
    back = np.clip(0.52 + 0.82 * z, 0, 1)
    if host.name == "head":
        brow = np.clip(0.58 + z, 0, 1)
        flow = (2 * brow - 1)[:, None] * Z + 0.65 * y[:, None] * Y - 0.35 * X
        mean = 0.21 + 0.40 * brow
        colors *= rng.uniform(1.1, 2.3, (count, 1))
        scatter = 0.20
    else:
        tail = np.clip((-roots[:, 0] - 5.8) / 4.55, 0, 1)
        flow = -X - (0.28 * (1 - back) + 2.35 * tail**2)[:, None] * Z
        # Neighbouring hairs share a tuft. Preserve shorter underfur
        # between the longer guard hairs, and expose the pointed tip.
        phase = rng.uniform(0, 2 * pi, 3)
        locks = np.sin(
            3.4 * roots + phase + 0.6 * np.sin(6 * roots[:, [2, 0, 1]])
        ).mean(1)
        mean = (0.97 if host.name == "thorax" else 0.76) * (0.61 + 0.58 * back)
        mean *= (
            (1 + 0.34 * back + 0.25 * y * y) * (1 + 0.32 * locks) * (1 - 0.68 * tail**3)
        )
        mean *= np.where(rng.random(count) < 0.24, 0.68, 1.07)
        scatter = (0.34 - 0.23 * back)[:, None]
    comb = flow - (normal * flow).sum(1, keepdims=True) * normal
    tuft = 0.10 * np.sin(5 * roots + np.roll(roots, 1, axis=1))
    direction = (
        normal
        + (0.65 + 0.84 * back[:, None]) * comb
        + tuft
        + scatter * rng.normal(size=normal.shape)
    )
    lengths = (
        mean
        * p["pile"]
        * p[host.name + "_pile"]
        * rng.lognormal(-0.01, 0.145, count).clip(0.57, 1.48)
    )
    if p["species"] == "pascuorum":
        lengths *= 1.18
    return bristles(
        host.name + "/pile",
        roots,
        normal,
        direction,
        lengths,
        rng.uniform(0.0058, 0.012, count)
        if host.name != "head"
        else rng.uniform(0.0045, 0.0105, count),
        colors,
        rng,
    )


HEAD = 3.9 * X + 4.6 * Z


def face_length(p):
    return p["face"] * (1.14 if p["species"] == "hortorum" else 1.0)


def skull(p):
    # Broad crown, narrow cheeks and a forward sloping lower face.
    angle = np.arange(80) * pi / 40
    polar = np.linspace(0.002, pi - 0.002, 41)[:, None]
    z = np.cos(polar)
    width = np.sin(polar) * (1 + 0.32 * z)
    points = np.stack(
        np.broadcast_arrays(
            1.63 * width * np.cos(angle) - 0.53 * z,
            1.97 * p["girth"] * width * np.sin(angle),
            2.05 * face_length(p) * z,
        ),
        axis=2,
    )
    return sheet("head", HEAD + points, CUTICLE)


def eye_frames(p):
    for sign in (-1, 1):
        normal = unit(0.60 * X + sign * 0.80 * Y)
        side = np.cross(Z, normal)
        up = unit(Z - 0.15 * X + 0.10 * sign * Y)
        yield (
            sign,
            HEAD + 0.91 * X + sign * 1.51 * p["girth"] * Y + 0.08 * face_length(p) * Z,
            (side, -normal, up),
            (0.68, 0.56, 1.19 * face_length(p)),
        )


def face(center, p, sweep):
    g = p["girth"]
    down = face_length(p) * Z
    yield oval(
        "head/clypeus",
        center + 1.53 * X - 0.93 * down,
        [0.36, 0.73 * g, 0.55],
        CUTICLE,
        detail=18,
        taper=0.12,
    )
    yield oval(
        "head/labrum",
        center + 1.54 * X - 1.37 * down,
        [0.24, 0.53 * g, 0.21],
        LEG,
        detail=14,
    )
    for sign, origin, axes, radii in eye_frames(p):
        name = f"head/{sign}/"
        yield oval(name + "eye", origin, radii, [0.009, 0.005, 0.005], axes, "eye", 32)
        base = center + 1.57 * X + 0.39 * sign * Y + 0.17 * down
        a = sign * 0.89 + 0.34 * sweep
        elbow = base + 1.27 * (cos(a) * X + sin(a) * Y) + 1.16 * Z
        bow = (base + elbow) / 2 + 0.15 * Z
        yield tube(name + "scape", [base, bow, elbow], [0.10, 0.12, 0.09], sides=14)
        hinge = elbow + 0.12 * X + 0.18 * sign * Y - 0.07 * Z
        yield tube(name + "pedicel", [elbow, hinge], 0.126, sides=12)
        u = np.linspace(0, 1, 11)[:, None]
        b = sign * 1.17 + 0.45 * sweep
        arc = (
            hinge + 2.15 * u * (cos(b) * X + sin(b) * Y) - (1.45 * u + 0.54 * u**2) * Z
        )
        for j, (a, b) in enumerate(zip(arc, arc[1:])):
            yield tube(
                name + f"flagellomere{j}",
                [a, (a + b) / 2, b],
                np.array([0.098, 0.113, 0.101]) * (1 - 0.018 * j),
                sides=12,
            )
        yield oval(name + "antennal-tip", arc[-1], [0.085] * 3, LEG, detail=9)
        yield oval(name + "elbow", elbow, [0.134] * 3, CUTICLE, detail=9)
        jaw = center + 1.13 * X + 0.72 * g * sign * Y - 1.34 * down
        yield tube(
            name + "mandible",
            [
                jaw,
                jaw + 0.29 * X - 0.29 * Z,
                jaw + 0.44 * X - 0.39 * g * sign * Y - 0.55 * Z,
                jaw + 0.49 * X - 0.79 * g * sign * Y - (0.75 + 0.055 * sign) * Z,
            ],
            [0.16, 0.22, 0.155, 0.033],
            CUTICLE,
            sides=16,
        )
    for j in (-1, 0, 1):
        yield oval(
            f"head/ocellus{j}",
            center
            + (0.56 if not j else 0.19) * X
            + j * 0.47 * Y
            + (1.79 if not j else 1.89) * down,
            [0.126] * 3,
            BLACK,
            material="eye",
            detail=9,
        )


def wing_point(u, v, sign, fore, pose, p):
    """Cambered fore- and hindwing sheets sharing one stroke."""
    u, v = np.broadcast_arrays(u, v)
    a = 0.23 + 0.98 * pose.spread - (0 if fore else 0.24)
    along = (
        -X * cos(a)
        + sign * Y * sin(a) * cos(pose.stroke)
        + Z * sin(a) * sin(pose.stroke)
    )
    side = (
        X * sin(a)
        + sign * Y * cos(a) * cos(pose.stroke)
        + Z * cos(a) * sin(pose.stroke)
    )
    up = Z * cos(pose.stroke) - sign * Y * sin(pose.stroke)
    hinge = (0.68 if fore else -0.54) * X + sign * 2.35 * p["girth"] * Y + 7.18 * Z
    span = (10.8 if fore else 7.45) * u
    half = (1.53 if fore else 1.02) * np.sin(pi * u**1.4).clip(0) ** 0.55 + 0.028
    chord = half * (v - 0.15)
    arch = 1.72 * u + 0.21 * half * (1 - v * v) + 0.23 * chord + 0.61 * np.sin(pi * u)
    return hinge + p["wing_scale"] * (
        span[..., None] * along + chord[..., None] * side + arch[..., None] * up
    )


def wings(sign, pose, p):
    for fore in (True, False):
        name = ("forewing" if fore else "hindwing") + str(sign)

        def point(u, v):
            return wing_point(u, v, sign, fore, pose, p)

        u = np.linspace(0, 1, 35)[:, None]
        v = np.linspace(-1, 1, 11)[None, :]
        yield sheet(name, point(u, v), [0.47, 0.35, 0.24], "wing", False)
        # Costa, longitudinal veins, marginal and closed submarginal cells.
        lines = [
            [(0, 1), (1, 1)],
            [(0, -1), (1, -1)],
            [(0, 0.24), (0.43, 0.44), (0.69, 0.53), (0.88, 0.95)],
            [(0, -0.18), (0.38, -0.11), (0.61, -0.17), (0.79, 0.04), (0.92, 0.6)],
            [(0.12, -0.92), (0.35, -0.57), (0.55, -0.6), (0.71, -0.54), (0.94, -0.31)],
            [(0.38, -0.11), (0.43, 0.44)],
            [(0.51, -0.14), (0.54, 0.48)],
            [(0.61, -0.17), (0.65, 0.51)],
            [(0.79, 0.04), (0.69, 0.53)],
            [(0.35, -0.57), (0.38, -0.11)],
            [(0.55, -0.6), (0.61, -0.17)],
            [(0.71, -0.54), (0.76, -0.01)],
        ]
        for j, line in enumerate(lines if fore else lines[:5]):
            a, b = np.array(line).T
            t = np.linspace(a[0], a[-1], 28 if j < 5 else 6)
            yield tube(
                name + f"/vein{j}",
                point(t, np.interp(t, a, b)),
                p["vein_radius"] * (0.039 if j == 0 else 0.025) * (1 - 0.48 * t),
                [0.089, 0.052, 0.027],
                5,
            )


def leg(pair, sign, pose, p):
    """Three homologous chains per side. The distal tarsus defines contact."""
    name = ("fore", "middle", "hind")[pair] + f"{sign}/"
    out = sign * Y
    g = p["girth"]
    hip = (1 - pair) * 1.47 * X + 1.27 * g * out + 3.43 * Z
    toe = np.array([[4.6, 2.76, 0.10], [0.2, 4.18, 0.10], [-5.32, 3.75, 0.10]])[
        pair
    ] * [1, sign, 1]
    toe[:2] *= 1 - 0.47 * pose.gather
    toe[2] += pose.gather * (0.68 + 0.21 * pair)
    if pose.feet is not None:
        toe = np.array(pose.feet[pair + (3 if sign == 1 else 0)]) * 16 / p["length_m"]
    knee = hip + np.array(
        [[2.37, 1.88, 0.26], [0.98, 2.44, 0.24], [-1.78, 2.13, 0.16]]
    )[pair] * [1, sign, 1]
    if pose.feet is not None:
        # Fold the hind knees forward as the hind claws catch the rim.
        knee += (0.06, 0.42, 1.43)[pair] * pose.gather * X
    ankle = toe + (-1.34, 0.0, -0.43)[pair] * X + 0.46 * out + 1.22 * Z
    joint = hip + 0.53 * out - 0.37 * Z
    if pose.feet is not None and pose.flex:
        # Swing each femur up about the trochanter while its claw stays put.
        axis = knee - joint
        radial = axis - axis[2] * Z
        angle = (0.51, 0.64, 0.55)[pair] * pose.flex
        angle += (0.25, 0.25, 0.23)[pair] * max(0.0, (pose.flex - 0.25) / 0.75)
        knee = (
            joint
            + axis * cos(angle)
            + (np.linalg.norm(radial) * Z - axis[2] * unit(radial)) * sin(angle)
        )
        ankle += pose.flex * (0.42 * out - 0.39 * Z)
    yield tube(name + "coxa", [hip, joint], [0.36, 0.28])
    yield oval(name + "trochanter", joint, [0.31] * 3, LEG, detail=6)
    femur = tube(
        name + "femur", [joint, (joint + knee) / 2, knee], [0.32, 0.51, 0.26], sides=16
    )
    yield femur
    yield oval(name + "knee", knee, [0.242] * 3, CUTICLE, detail=6)
    if pair < 2:
        tibia = tube(
            name + "tibia",
            [knee, (knee + ankle) / 2, ankle],
            [0.195, 0.277, 0.21],
            sides=16,
        )
        yield tibia
    else:
        # Flattened, flared hind tibia with a polished outer face and bristle fringe.
        tangent = unit(ankle - knee)
        cross = unit(np.cross(out, tangent))
        lateral = unit(np.cross(tangent, cross))
        u = np.linspace(0, 1, 14)[:, None]
        a = np.arange(16)[None, :] * pi / 8
        breadth = 0.17 + 0.535 * np.sin(pi * u**1.65) ** 0.61
        contour = (
            knee
            + (ankle - knee) * u[:, :, None]
            + (breadth * np.cos(a))[:, :, None] * cross
            + 0.18 * np.sin(a)[:, :, None] * lateral
        )
        tibia = sheet(name + "tibia", contour, CUTICLE)
        yield tibia
        for k in (-1, 1):
            if not p["density"]:
                continue
            rng = np.random.default_rng([p["seed"], sign + 1, k + 1])
            t = rng.uniform(0.16, 0.96, (max(1, round(165 * p["density"])), 1))
            roots = (
                knee
                + t * (ankle - knee)
                + k * (0.17 + 0.535 * np.sin(pi * t**1.65) ** 0.61) * cross
            )
            n = np.broadcast_to(lateral, roots.shape)
            yield bristles(
                name + f"fringe{k}",
                roots,
                n,
                0.58 * n + 1.39 * tangent - 0.26 * k * cross,
                p["pile"]
                * p["leg_pile"]
                * rng.uniform(0.48, 0.84, len(t))
                * (1 - 0.72 * t[:, 0]),
                0.008,
                [0.19, 0.083, 0.022],
                rng,
            )
        fraction = basket_fraction(p["pollen"], p["pollen_balance"], sign)
        if fraction * p["pollen_scale"] > 0:
            fill = p["pollen_scale"] * fraction**0.42
            yield basket_load(
                name,
                knee,
                ankle,
                cross,
                lateral,
                tangent,
                fill,
                sign,
                p["pollen_moisture"],
                p["pollen_packing"],
            )
    # Sample the actual posed facets, leaving the pollen basket exposed.
    for index, (host, start, end) in enumerate(
        ((femur, joint, knee), (tibia, knee, ankle))
    ):
        if not p["density"]:
            continue
        rng = np.random.default_rng([p["seed"], pair, sign + 1, index])
        count = max(1, round((940 if not index else 690) * p["density"]))
        # Fix face IDs across poses. A changing tibial length must not
        # resample the coat or change which hairs border the basket.
        idx = rng.integers(len(host.triangles), size=count)
        if index and pair == 2:
            idx = idx[
                (idx // 2 % 16 >= 8) | (idx // 2 % 16 == 0) | (idx // 2 % 16 == 7)
            ]
        count = len(idx)
        roots = np.einsum(
            "ij,ijk->ik", rng.dirichlet((1, 1, 1), count), host.triangles[idx]
        )
        axis = unit(end - start)
        u = ((roots - start) @ axis) / np.linalg.norm(end - start)
        n = unit(roots - start - u[:, None] * (end - start))
        back = np.clip(0.75 - 0.28 * n[:, 0] + 0.20 * abs(n[:, 1]), 0.4, 1)
        length = 0.39 - 0.31 * u if index else 0.56 * back
        length *= 1 + 0.67 * np.maximum(0, -n[:, 0])
        rear = np.maximum(0, -n[:, 0])[:, None]
        lean = (
            n * (0.54 + 0.55 * rear)
            + 1.22 * axis
            - 0.38 * Z
            + 0.085 * rng.normal(size=n.shape)
        )
        if not len(u):
            continue
        yield bristles(
            name + "setae" + str(index),
            roots,
            n,
            lean,
            length * p["pile"] * p["leg_pile"] * rng.uniform(0.72, 1.19, len(u)),
            rng.uniform(0.0046, 0.010, len(u)),
            [0.128, 0.091, 0.054],
            rng,
        )
    # One large basitarsus and four smaller tarsomeres.
    t = np.array([0, 0.49, 0.64, 0.77, 0.89, 1])[:, None]
    # Lift the tarsal chain clear of the petal without moving either joint.
    arch = -0.29 + 0.47 * pose.grip
    path = ankle + (toe - ankle) * t + arch * np.sin(pi * t) * Z
    for i, (a, b) in enumerate(zip(path, path[1:])):
        yield tube(
            name + f"tarsus{i}", [a, b], [0.19, 0.15] if not i else [0.10, 0.076]
        )
    for k in (-1, 1):
        tip = 0.12 * X + k * 0.12 * Y - 0.086 * Z
        if pose.claw_offsets is not None:
            index = pair + (3 if sign == 1 else 0)
            tip = np.asarray(pose.claw_offsets[index][int(k > 0)]) * 16 / p["length_m"]
        yield tube(
            name + f"claw{k}",
            [
                toe,
                toe + 0.14 * X + k * 0.1 * Y - 0.035 * Z,
                toe + tip,
            ],
            [0.054, 0.04, 0.012],
        )


@dataclass(frozen=True)
class Bumblebee(AdaptableDetailObject):
    """A bound female bee. Reuse an instance to pose without resampling the coat."""

    instance: AssetInstance

    def __post_init__(self):
        if self.instance.asset_id != "waxworks.bumblebee" or any(
            not isfinite(v)
            for v in self.instance.parameters.values()
            if isinstance(v, float)
        ):
            raise ValueError("Expected finite bumblebee parameters")

    detail_profile = DetailProfile(
        ((0, DetailLevel.DISTANT), (52, DetailLevel.FULL), (200, DetailLevel.MACRO))
    )

    def distant_body(self):
        """Thorax-centred millimetre proxy for independently exposed wings.

        Use the groom's species markings so the tail and bands survive the
        switch to smooth geometry during a rear tracking shot.
        """
        p = self.instance.parameters
        rng = np.random.default_rng(p["seed"])
        for region, center, radii in (
            ("head", (4.5, 0, -0.5), (2.4, 2.6, 2.6)),
            ("thorax", (0, 0, 0), (3.8, 3.7, 3.8)),
            ("abdomen", (-5.85, 0, -1.25), (4.5, 3.4, 3.2)),
        ):
            radii = np.array(radii) * (1, p["girth"], 1)
            part = oval(region, np.array(center), radii, detail=8)
            local = (part.triangles.mean(axis=1) - center) / radii
            coat = pigment(p["species"], p["caste"] == "queen", region, local, rng)
            yield part._replace(triangles=part.triangles * (p["length_m"] / 0.016), colors=coat)

    @staticmethod
    def distant_mesh(stroke):
        """Flying silhouette centred on the thorax, in meadow millimetres."""
        for x, z, r, c in [
            (-4, -1, 4, [0.019, 0.012, 0.008]),
            (-3, -0.6, 3.7, [0.98, 0.52, 0.028]),
            (0, 0, 3.9, [0.98, 0.62, 0.033]),
            (1, 0, 3.65, [0.03, 0.024, 0.018]),
            (4, -0.6, 2.7, [0.018, 0.012, 0.009]),
        ]:
            yield oval("body", np.array([x, 0, z]), [r * 0.94, r, r], c, detail=4)
        for side in [-1, 1]:
            yield oval(
                "wing",
                np.array([-2, side * 5, 2 + stroke]),
                [2.4, 5.8, 0.22],
                [0.65, 0.59, 0.44],
                detail=4,
            )

    @cached_property
    def body(self):
        p = self.instance.parameters
        g = p["girth"]
        head = HEAD
        regions = [
            (
                skull(p),
                head,
                14000,
            ),
            (
                body_shell("thorax", THORAX, g),
                5.5 * Z,
                42000,
            ),
            (body_shell("abdomen", ABDOMEN, g), -5.16 * X + 4.7 * Z, 47000),
        ]
        parts = []
        for host, center, budget in regions:
            parts.append(host)
            count = round(p["density"] * budget)
            if count:
                parts.append(groom(host, center, p, count))

        return tuple(parts)

    def wing_mesh(self, pose=BeePose()):
        """Sample just the membranes and veins for a local motion modifier."""
        p = self.instance.parameters
        for sign in (-1, 1):
            for part in wings(sign, pose, p):
                yield part._replace(triangles=part.triangles * (p["length_m"] / 16))

    def mesh(self, pose=BeePose(), *, include_wings=True, body_cache=None):
        """Reuse only identical body articulations inside the caller's shutter.

        The cache holds at most one result per body part. Comparing source
        identity avoids aliasing different bees. Keep the original order of
        rotation, scaling and world placement for exact subpixel coverage.
        Dynamic legs, tongue, antennae and wings are always evaluated.
        """
        p = self.instance.parameters
        scale = p["length_m"] / 16

        def parts():
            yield from self.body
            yield from face(HEAD, p, pose.antenna_sweep)
            jaw = HEAD + 1.21 * X - 1.68 * face_length(p) * Z
            reach = (1.38 if p["species"] == "hortorum" else 1.0) * pose.probe
            yield tube(
                "proboscis",
                [
                    jaw,
                    jaw + 0.28 * X - 0.35 * Z,
                    jaw + (0.29 - 0.64 * reach) * X - (0.46 + 1.59 * reach) * Z,
                ],
                [0.124, 0.10, 0.056],
                [0.122, 0.042, 0.012],
            )
            for sign in (-1, 1):
                if include_wings:
                    yield from wings(sign, pose, p)
                for pair in range(3):
                    yield from leg(pair, sign, pose, p)

        for index, part in enumerate(parts()):
            cacheable = body_cache is not None and index < len(self.body)
            if cacheable:
                angle = (
                    pose.curl
                    if part.name.startswith("abdomen")
                    else pose.nod
                    if part.name.startswith("head")
                    else 0
                )
                key = (scale, angle)
                previous = body_cache.get(index)
                if previous and previous[0] is part and previous[1] == key:
                    yield previous[2]
                    continue
                source = part
            if part.name.startswith("abdomen"):
                part = articulate(part, -2.5 * X + 5.1 * Z, -pose.curl)
            elif part.name.startswith("head") or part.name == "proboscis":
                part = articulate(part, 2.48 * X + 4.99 * Z, pose.nod)
            scaled = part._replace(triangles=part.triangles * scale)
            if cacheable:
                body_cache[index] = (source, key, scaled)
            yield scaled
