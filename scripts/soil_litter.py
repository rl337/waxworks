"""Seeded detritus in millimetres, carried by the underlying soil aggregates."""

from dataclasses import dataclass

import numpy as np

from waxworks.environment.river_stones import pebble


def river_pebble(index, length, origin, direction, across, up):
    """Scale a Riverbed Resonance stone to a local length in mm."""
    mesh, _ = pebble(index, 0.001, level=4 if index == 16 else 2)
    points = np.asarray(mesh.vertices)
    # Remove the riverbed embed offset and centre the stone in its new bed.
    points -= (points.max(0) + points.min(0)) * 0.5
    points *= length / np.ptp(points[:, 0])
    points = points @ np.stack((direction, across, up))
    faces = np.asarray(mesh.triangles)
    a, b, c = points[faces].transpose(1, 0, 2)
    face_normals = np.cross(b - a, c - a)
    normals = np.zeros_like(points)
    for column in faces.T:
        np.add.at(normals, column, face_normals)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    return points[faces] + origin, np.rint(normals[faces] * 127).astype("i1")


@dataclass(frozen=True)
class LitterDetail:
    """Millimetre offsets and dimensionless fractions for the study bed."""

    sand_scale: float = 1.0
    sand_burial: float = 0.15
    root_burial: float = 0.35
    root_bend: float = 0.105
    root_taper: float = 0.52
    twig_taper: float = 0.31
    break_slope: float = 0.48
    bark_contrast: float = 1.0
    decay: float = 0.28
    wetness: float = 0.0

    def __post_init__(self):
        if not 0.5 <= self.sand_scale <= 2 or not 0 <= self.bark_contrast <= 2:
            raise ValueError("Invalid grit scale or bark contrast")
        fractions = (self.root_burial, self.root_bend, self.root_taper,
                     self.twig_taper, self.break_slope, self.decay, self.sand_burial, self.wetness)
        if not all(0 <= value <= 1 for value in fractions):
            raise ValueError("Expected fractions between zero and one")


def grain_diameter(points):
    """Maximum vertex separation of each four-corner grain, in mm."""
    a, b = np.triu_indices(4, 1)
    return np.linalg.norm(points[:, a] - points[:, b], axis=-1).max(axis=1)


def litter(centres, offsets, *, with_normals=False, organic_only=False, spans=None, detail=LitterDetail()):
    rng = np.random.default_rng(314)
    groups = []
    counts = {}
    corner_normals = []

    def add(kind, ids, verts, colors, normals=None, *, membrane_faces=0):
        if organic_only and kind in ("sand", "pebble"):
            return
        if spans is not None:
            count = len(ids)*verts.shape[1]
            if kind == "leaf":
                spans.append(("membrane", membrane_faces))
                count -= membrane_faces
            spans.append((kind,count))
        if with_normals:
            corner_normals.append(
                bytes(9 * len(ids) * verts.shape[1])
                if normals is None
                else normals.tobytes()
            )
        counts[kind] = counts.get(kind, 0) + len(ids)
        groups.append(
            (
                np.repeat(ids, verts.shape[1]),
                verts.reshape(-1, 3, 3),
                np.broadcast_to(colors, (*verts.shape[:2], 3)).reshape(-1, 3),
            )
        )

    # Cluster fines on upward-facing facets, including mobile clods.
    surface = np.where((centres[:, 2] > -0.38) & (centres[:, 1] < 9))[0]
    ids = rng.choice(surface, 14500)
    facets = offsets[ids, rng.integers(20, size=len(ids))]
    origin = facets.mean(axis=1)
    origin[:, 2] = np.abs(origin[:, 2])
    corners = np.array([[1, 1, 1], [-1, 1, -1], [1, -1, -1], [-1, -1, 1]])
    grit = origin[:, None, :] + corners * rng.uniform(
        0.55, 1.25, (len(ids), 4, 3)
    ) * rng.uniform(0.012, 0.048, (len(ids), 1, 1))
    grit = origin[:, None, :] + detail.sand_scale * (grit - origin[:, None, :])
    grit[:, :, 2] -= detail.sand_burial * np.ptp(grit[:, :, 2], axis=1)[:, None]
    diameter = grain_diameter(grit)
    # Resolve the transition from silt to sand without a material pop.
    fine = np.clip((0.0625 - diameter) / 0.025, 0, 1)
    minerals = np.array(
        [
            [0.46, 0.34, 0.19],
            [0.16, 0.09, 0.033],
            [0.063, 0.033, 0.018],
            [0.32, 0.29, 0.24],
            [0.09, 0.052, 0.031],
        ]
    )
    colors = minerals[rng.choice(5, len(ids), p=[0.09, 0.28, 0.33, 0.05, 0.25])]
    colors += fine[:, None] * (np.array([0.16, 0.09, 0.033]) - colors)
    colors *= 1 - (0.43 + 0.14 * fine[:, None]) * detail.wetness
    add(
        "sand",
        ids,
        grit[:, [[0, 1, 2], [0, 1, 3], [1, 2, 3], [0, 2, 3]]],
        colors[:, None, :],
    )

    tops = centres[:, 2] + offsets[:, :20, :, 2].max(axis=(1, 2))

    def place(kind, x, y, angle, length, width):
        nearby = np.sum((centres[:, :2] - [x, y]) ** 2, axis=1)
        anchor = np.argmin(nearby + 0.12 * np.maximum(0, 0.08 - tops))
        origin = np.array([x, y, tops[anchor] - 0.045]) - centres[anchor]
        direction = np.array([np.cos(angle), np.sin(angle), 0])
        across = np.array([-direction[1], direction[0], 0])
        up = np.array([0, 0, 1])
        if kind == "twig":
            # Bridge adjacent clods so the twig rests on the high points.
            delta = centres[:, :2] - [x, y]
            under = (np.abs(delta @ direction[:2]) < length * 0.5) & (
                np.abs(delta @ across[:2]) < width + 0.13
            )
            if under.any():
                origin[2] = max(
                    origin[2], tops[under].max() - centres[anchor, 2] - 0.015
                )
        membrane_faces = 0
        tris = []
        pigment = []

        def face(a, b, c, color):
            tris.append([a, b, c])
            pigment.append(color)

        def strip(rows, color, noise=rng, *, lamina=False):
            for row, (a, b) in enumerate(zip(rows, rows[1:])):
                for j in range(len(a) - 1):
                    shade = color * noise.uniform(0.78, 1.13)
                    # Consume the same random draws even where lamina is
                    # lost. Preserve the rib and the six secondary veins.
                    if lamina and j in (0, 3) and row not in (3, 4, 6, 7, 8, 9):
                        loss = 0.5 + 0.5 * np.cos(anchor + 3.7 * row + 2.1 * j)
                        if detail.decay > 0.18 + 0.75 * loss:
                            continue
                    face(a[j], a[j + 1], b[j], shade)
                    face(b[j], a[j + 1], b[j + 1], shade)

        def fibre(path, r, color, noise=rng):
            rings = []
            taper = {"twig": detail.twig_taper, "root": detail.root_taper}.get(kind, 0.38)
            for j, p in enumerate(path):
                slope = detail.break_slope if kind == "twig" and j == len(path) - 1 else 0
                rings.append(
                    [
                        p
                        + (across * np.cos(a) + up * np.sin(a) + direction * slope * np.cos(a))
                        * r
                        * (1 - taper * j / (len(path) - 1))
                        for a in np.linspace(0, 2 * np.pi, 7)
                    ]
                )
            strip(rings, color, noise)
            for ring in (rings[0], rings[-1]):
                if ring is rings[-1] and r == width and kind == "twig":
                    # Keep cut wood and eccentric pith on the sloping break.
                    center = path[-1] * 0.9 + ring[1] * 0.1
                    inner = [center + (p - center) * 0.31 for p in ring]
                    for k in range(6):
                        face(center, inner[k], inner[k+1], color * 0.86)
                        face(inner[k], ring[k], ring[k+1], color * 1.6)
                        face(inner[k], ring[k+1], inner[k+1], color * 1.6)
                    continue
                if ring is rings[-1] and r == width and kind == "root":
                    # Ragged strands extend from the cut perimeter.
                    for k in (0, 2, 4):
                        a = ring[k]
                        tip = a + direction * r * (0.8 + 0.37*k) + (a-path[-1]) * 0.72
                        face(a, a + (ring[k+1]-a)*0.35, tip, color * 1.23)

                for k in range(1, 5):
                    face(ring[0], ring[k], ring[k + 1], color * 1.6)

        if kind == "leaf":
            color = np.array(
                rng.choice(
                    [
                        [0.33, 0.103, 0.022],
                        [0.22, 0.071, 0.019],
                        [0.39, 0.186, 0.037],
                        [0.13, 0.081, 0.022],
                    ]
                )
            )
            rows = []
            for s in np.linspace(-0.5, 0.5, 11):
                mid = (
                    origin
                    + direction * s * length
                    + up * (0.055 + width * s * s * 0.65)
                    + across * width * 0.12 * np.sin(6 * s)
                )
                row = []
                for q in [-1, -0.5, 0, 0.5, 1]:
                    f = q * (1 - 2.85 * s * s) * rng.uniform(0.67, 1.08)
                    f *= 1 - detail.decay * abs(q) * (0.5 + 0.32 * np.sin(21 * s + anchor + q))
                    # Torn terminal margins retain a longer central rib.
                    end = abs(2 * s) ** 5
                    cut = 0.035 * np.sin(11 * q + anchor) - 0.090 * abs(q)
                    mid_edge = mid + direction * (2 * s * end * length * cut)
                    row.append(
                        mid_edge
                        + across * f * width
                        + up * width * (0.26 * f * f + 0.48 * f * s)
                    )
                rows.append(row)
            strip(rows, color * (1 - 0.32 * detail.decay), lamina=True)
            membrane_faces = len(tris)
            fibre([r[2] + up * 0.006 for r in rows], 0.012, color * 1.58)
            for k in (2, 5, 7):
                for j in (0, 4):
                    a, b = rows[k][2] + up * 0.006, rows[k + 2][j] + up * 0.006
                    face(a, b, a + direction * 0.022, color * 1.45)
        elif kind == "pebble":
            number = counts.get("pebble", 0)
            index = 16 + number
            color = np.array(
                rng.choice(
                    [[0.17, 0.15, 0.126], [0.067, 0.061, 0.053], [0.31, 0.245, 0.158]]
                )
            )
            # Preserve the seeded scatter after replacing the 7 x 13 quad grid.
            rng.random(7 * 13)
            if not organic_only:
                stone, normals = river_pebble(index, length, origin, direction, across, up)
                add(kind, [anchor], stone[None], color, normals)
            return
        else:
            wood = kind == "twig"
            color = np.array(
                [0.237, 0.102, 0.034] if wood else [0.35, 0.206, 0.087]
            ) * rng.uniform(0.55, 1.4)
            if not wood:
                origin[2] -= width * detail.root_burial
            path = [
                origin
                + direction * s * length
                + across * np.sin(s * 8 + anchor * 0.73) * length * (0.05 if wood else detail.root_bend)
                + up * (width * 0.57 + 0.06 * np.sin(7 * s))
                for s in np.linspace(-0.5, 0.5, 11)
            ]
            fibre(path, width, color)
            if not wood:
                # A broken lateral stays attached to the parent fibre.
                branch = path[6] - path[4]
                side = across * length * (0.13 if anchor % 2 else -0.13)
                fibre(
                    [path[4], path[4] + 0.6 * branch + 0.34 * side,
                     path[6] + side + up * width],
                    width * 0.42,
                    color * 0.87,
                    np.random.default_rng([314, int(anchor)]),
                )
            if wood:
                fibre(
                    [
                        path[5],
                        path[6] + across * 0.13 + up * 0.08,
                        path[8] + across * 0.23 + up * 0.11,
                    ],
                    width * 0.46,
                    color * 0.62,
                )
                fibre(
                    [p + up * width * 0.77 for p in path[1:8]],
                    width * 0.13,
                    color * (1 + 0.9 * detail.bark_contrast),
                )
        add(kind, [anchor], np.array([tris]), np.array([pigment]), membrane_faces=membrane_faces)

    for item in [
        # Leave the germinating coat and its lifting arc unobstructed.
        ("twig", -1.97, 0.14, 0.43, 1.95, 0.09),
        ("leaf", 1.64, -0.38, -0.56, 1.41, 0.37),
        ("pebble", -0.82, -0.52, 0.1, 0.61, 0.23),
        ("root", 0.76, 1.06, -0.26, 1.26, 0.021),
    ]:
        place(*item)
    for kind, count, low, high, ratio in [
        ("twig", 38, 0.52, 2.3, 0.05),
        ("root", 77, 0.55, 2.1, 0.012),
        ("leaf", 53, 0.43, 1.65, 0.27),
        ("pebble", 57, 0.34, 1.06, 0.32),
    ]:
        for _ in range(count):
            x, y = rng.uniform([-6, -3.2], [6, 7])
            if abs(x) < 2.35 and abs(y) < 1.2:
                continue
            length = rng.uniform(low, high)
            # Reserve room for the entire fragment as both coat halves lift.
            # Slide it outwards without changing the seeded draw sequence.
            if organic_only and abs(x) < 1.2 + length * 0.5:
                y = np.copysign(max(abs(y), 1.25 + 0.5 * length), y)
            place(kind, x, y, rng.uniform(0, 6.28), length, length * ratio)
    result = (*[np.concatenate(v) for v in zip(*groups)], counts)
    return (*result, b"".join(corner_normals)) if with_normals else result
