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

    def __post_init__(self):
        if self.feet is not None and (
            np.shape(self.feet) != (6, 3) or not np.isfinite(self.feet).all()
        ):
            raise ValueError("Expected six finite foot positions")
        if (
            not all(0 <= v <= 1 for v in (self.spread, self.gather, self.probe))
            or not -1.0 <= self.antenna_sweep <= 1.0
            or not -1.3 <= self.stroke <= 1.3
        ):
            raise ValueError("Invalid bee pose")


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
    mid = roots + lengths * (axis * 0.34 + normals * 0.18)
    end = roots + lengths * axis
    verts = np.stack(
        (
            roots - side * widths,
            roots + side * widths,
            mid - side * widths * 0.59,
            mid + side * widths * 0.59,
            end,
        ),
        axis=1,
    )
    tri = verts[:, [[0, 1, 2], [1, 3, 2], [2, 3, 4]]].reshape(-1, 3, 3)
    rgb = (
        np.broadcast_to(color, (count, 3))[:, None]
        * np.array([0.61, 0.85, 1.08])[None, :, None]
    ).reshape(-1, 3)
    n = unit(normals + 0.28 * side)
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
    x, y, z = normal.T
    if host.name == "head":
        keep = ~((abs(y) > 0.54) & (x > 0.04) & (z < 0.83) & (z > -0.65))
        roots, normal = roots[keep], normal[keep]
    count = len(roots)
    colors = pigment(p["species"], p["caste"] == "queen", host.name, normal, rng)
    mean = {"head": 0.43, "thorax": 1.03, "abdomen": 0.78}[host.name]
    lengths = mean * p["pile"] * rng.lognormal(-0.02, 0.21, count).clip(0.45, 1.6)
    if p["species"] == "pascuorum":
        lengths *= 1.18
    flow = -X if host.name != "head" else -Z
    comb = flow - (normal @ flow)[:, None] * normal
    direction = normal + 0.81 * comb + 0.36 * rng.normal(size=normal.shape)
    lengths *= np.clip(1.12 + normal[:, 2] * 0.58, 0.43, 1)
    return bristles(
        host.name + "/pile",
        roots,
        normal,
        direction,
        lengths,
        rng.uniform(0.010, 0.023, count),
        colors,
        rng,
    )


def face(center, p, sweep):
    g = p["girth"]
    for sign in (-1, 1):
        name = f"head/{sign}/"
        normal = unit(0.61 * X + sign * 0.82 * Y)
        side = np.cross(Z, normal)
        yield oval(
            name + "eye",
            center + 1.01 * X + sign * 1.63 * g * Y + 0.19 * Z,
            [0.79, 0.62, 1.41],
            [0.009, 0.006, 0.006],
            (side, -normal, Z),
            "eye",
            23,
        )
        # Scape, pedicel and ten flagellomeres.
        base = center + 1.62 * X + 0.61 * sign * Y + 0.52 * Z
        a = sign * 0.57 + 0.4 * sweep
        elbow = base + 1.143 * (cos(a) * X + sin(a) * Y) + 1.46 * Z
        yield tube(name + "scape", [base, elbow], [0.128, 0.096])
        hinge = elbow + 0.21 * X + 0.12 * sign * Y
        yield tube(name + "pedicel", [elbow, hinge], 0.127)
        u = np.linspace(0, 1, 11)[:, None]
        b = sign * 0.97 + 0.55 * sweep
        arc = (
            hinge + 2.266 * u * (cos(b) * X + sin(b) * Y) + (0.42 * u - 1.5 * u**2) * Z
        )
        for j, (a, b) in enumerate(zip(arc, arc[1:])):
            yield tube(
                name + f"flagellomere{j}",
                [a, (a + b) / 2, b],
                np.array([0.086, 0.11, 0.086]) * (1 - 0.023 * j),
            )
        jaw = center + 1.45 * X + 0.55 * sign * Y - 1.17 * Z
        yield tube(
            name + "mandible",
            [
                jaw,
                jaw + 0.32 * X - 0.42 * Z,
                jaw + 0.39 * X - 0.48 * sign * Y - 0.7 * Z,
            ],
            [0.16, 0.25, 0.062],
        )
    for j in (-1, 0, 1):
        yield oval(
            f"head/ocellus{j}",
            center + (0.69 if not j else 0.35) * X + j * 0.52 * Y + 1.99 * Z,
            [0.176] * 3,
            BLACK,
            material="eye",
            detail=7,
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
                (0.039 if j == 0 else 0.025) * (1 - 0.48 * t),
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
    ankle = toe + (-1.34, 0.0, -0.43)[pair] * X + 0.46 * out + 1.22 * Z
    joint = hip + 0.53 * out - 0.37 * Z
    yield tube(name + "coxa", [hip, joint], [0.36, 0.28])
    yield oval(name + "trochanter", joint, [0.31] * 3, LEG, detail=6)
    yield tube(name + "femur", [joint, (joint + knee) / 2, knee], [0.27, 0.39, 0.22])
    yield oval(name + "knee", knee, [0.242] * 3, CUTICLE, detail=6)
    if pair < 2:
        yield tube(name + "tibia", [knee, ankle], [0.148, 0.226])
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
        yield sheet(name + "tibia", contour, CUTICLE)
        for k in (-1, 1):
            if not p["density"]:
                continue
            rng = np.random.default_rng([p["seed"], sign + 1, k + 1])
            t = rng.uniform(0.24, 0.9, (53, 1))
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
                n + 0.54 * tangent - 0.26 * k * cross,
                rng.uniform(0.39, 0.79, len(t)),
                0.015,
                [0.19, 0.083, 0.022],
                rng,
            )
        if p["pollen"] > 0:
            fill = p["pollen"] ** 0.42
            yield oval(
                name + "pollen",
                knee + 0.595 * (ankle - knee) + (0.145 + 0.25 * fill) * lateral,
                [0.83 * fill, 0.65 * fill, 1.09 * fill],
                [0.98, 0.35, 0.018],
                (cross, lateral, tangent),
                "pollen",
                16,
                0.18,
            )
    # Sparse tibial and femoral setae break the silhouette of the cuticle.
    for index, (start, end, radius) in enumerate(
        ((joint, knee, 0.32), (knee, ankle, 0.18))
    ):
        if not p["density"] or (index and pair == 2):
            continue
        rng = np.random.default_rng([p["seed"], pair, sign + 1, index])
        direction = unit(end - start)
        across = unit(np.cross(direction, Z if abs(direction[2]) < 0.9 else X))
        a = rng.uniform(0, 2 * pi, (160, 1))
        n = np.cos(a) * across + np.sin(a) * np.cross(across, direction)
        roots = start + rng.uniform(0.05, 0.95, (160, 1)) * (end - start) + radius * n
        yield bristles(
            name + "setae" + str(index),
            roots,
            n,
            n + direction,
            rng.uniform(0.12, 0.39, len(n)),
            0.012,
            [0.12, 0.064, 0.027],
            rng,
        )
    # One large basitarsus and four smaller tarsomeres.
    t = np.array([0, 0.49, 0.64, 0.77, 0.89, 1])[:, None]
    path = ankle + (toe - ankle) * t - 0.29 * np.sin(pi * t) * Z
    for i, (a, b) in enumerate(zip(path, path[1:])):
        yield tube(
            name + f"tarsus{i}", [a, b], [0.19, 0.15] if not i else [0.10, 0.076]
        )
    for k in (-1, 1):
        yield tube(
            name + f"claw{k}",
            [
                toe,
                toe + 0.14 * X + k * 0.1 * Y - 0.035 * Z,
                toe + 0.12 * X + k * 0.12 * Y - 0.086 * Z,
            ],
            [0.054, 0.04, 0.012],
        )


@dataclass(frozen=True)
class Bumblebee:
    """A bound female bee. Reuse an instance to pose without resampling the coat."""

    instance: AssetInstance

    def __post_init__(self):
        if self.instance.asset_id != "waxworks.bumblebee" or any(
            not isfinite(v)
            for v in self.instance.parameters.values()
            if isinstance(v, float)
        ):
            raise ValueError("Expected finite bumblebee parameters")

    @cached_property
    def body(self):
        p = self.instance.parameters
        g = p["girth"]
        head = np.array([3.8, 0, 4.6])
        long = p["face"] * (1.14 if p["species"] == "hortorum" else 1.0)
        regions = [
            (
                oval("head", head, [1.85, 2.4 * g, 2.225 * long], CUTICLE, detail=32),
                head,
                6500,
            ),
            (
                oval("thorax", 5.25 * Z, [3.175, 3.1 * g, 3.125], CUTICLE, detail=36),
                5.25 * Z,
                19000,
            ),
            (
                oval(
                    "abdomen",
                    -5.85 * X + 4.97 * Z,
                    [3.18 * g, 3.025, 4.5],
                    CUTICLE,
                    (Y, Z, X),
                    detail=40,
                    taper=0.13,
                ),
                -5.85 * X + 4.97 * Z,
                21000,
            ),
        ]
        parts = []
        for host, center, budget in regions:
            parts.append(host)
            count = round(p["density"] * budget)
            if count:
                parts.append(groom(host, center, p, count))

        return tuple(parts)

    def mesh(self, pose=BeePose()):
        """Yield named triangle batches in metres, with signed byte normals."""
        p = self.instance.parameters
        scale = p["length_m"] / 16

        def parts():
            yield from self.body
            yield from face(np.array([3.8, 0, 4.6]), p, pose.antenna_sweep)
            jaw = 5.26 * X + 2.97 * Z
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
                yield from wings(sign, pose, p)
                for pair in range(3):
                    yield from leg(pair, sign, pose, p)

        for part in parts():
            yield part._replace(triangles=part.triangles * scale)
