"""Seeded detritus in millimetres, carried by the underlying soil aggregates."""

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


def litter(centres, offsets, *, with_normals=False):
    rng = np.random.default_rng(314)
    groups = []
    counts = {}
    corner_normals = []

    def add(kind, ids, verts, colors, normals=None):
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
    minerals = np.array(
        [
            [0.46, 0.34, 0.19],
            [0.16, 0.09, 0.033],
            [0.063, 0.033, 0.018],
            [0.32, 0.29, 0.24],
            [0.09, 0.052, 0.031],
        ]
    )
    add(
        "sand",
        ids,
        grit[:, [[0, 1, 2], [0, 1, 3], [1, 2, 3], [0, 2, 3]]],
        minerals[rng.choice(5, len(ids), p=[0.09, 0.28, 0.33, 0.05, 0.25]), None, :],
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
        tris = []
        pigment = []

        def face(a, b, c, color):
            tris.append([a, b, c])
            pigment.append(color)

        def strip(rows, color):
            for a, b in zip(rows, rows[1:]):
                for j in range(len(a) - 1):
                    shade = color * rng.uniform(0.78, 1.13)
                    face(a[j], a[j + 1], b[j], shade)
                    face(b[j], a[j + 1], b[j + 1], shade)

        def fibre(path, r, color):
            rings = []
            for j, p in enumerate(path):
                rings.append(
                    [
                        p
                        + (across * np.cos(a) + up * np.sin(a))
                        * r
                        * (1 - 0.38 * j / len(path))
                        for a in np.linspace(0, 2 * np.pi, 7)
                    ]
                )
            strip(rings, color)
            for ring in (rings[0], rings[-1]):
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
                    f = q * (1 - 1.9 * s * s) * rng.uniform(0.67, 1.08)
                    row.append(
                        mid
                        + across * f * width
                        + up * width * (0.26 * f * f + 0.48 * f * s)
                    )
                rows.append(row)
            strip(rows, color)
            fibre([r[2] + up * 0.006 for r in rows], 0.012, color * 1.58)
            for k in (2, 5, 7):
                for j in (0, 4):
                    a, b = rows[k][2] + up * 0.006, rows[k + 2][j] + up * 0.006
                    face(a, b, a + direction * 0.022, color * 1.45)
        elif kind == "pebble":
            number = counts.get("pebble", 0)
            index = 16 + number
            stone, normals = river_pebble(index, length, origin, direction, across, up)
            color = np.array(
                rng.choice(
                    [[0.17, 0.15, 0.126], [0.067, 0.061, 0.053], [0.31, 0.245, 0.158]]
                )
            )
            # Preserve the seeded scatter after replacing the 7 x 13 quad grid.
            rng.random(7 * 13)
            add(kind, [anchor], stone[None], color, normals)
            return
        else:
            wood = kind == "twig"
            color = np.array(
                [0.237, 0.102, 0.034] if wood else [0.35, 0.206, 0.087]
            ) * rng.uniform(0.55, 1.4)
            path = [
                origin
                + direction * s * length
                + across * np.sin(s * 8) * length * (0.05 if wood else 0.105)
                + up * (width * 0.57 + 0.06 * np.sin(7 * s))
                for s in np.linspace(-0.5, 0.5, 11)
            ]
            fibre(path, width, color)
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
                    color * 1.9,
                )
        add(kind, [anchor], np.array([tris]), np.array([pigment]))

    for item in [
        ("twig", -1.48, 0.14, 0.43, 1.95, 0.09),
        ("leaf", 1.64, -0.38, -0.56, 1.41, 0.37),
        ("pebble", -0.82, -0.52, 0.1, 0.61, 0.23),
        ("root", 0.76, 0.08, -0.26, 1.26, 0.021),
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
            place(kind, x, y, rng.uniform(0, 6.28), length, length * ratio)
    result = (*[np.concatenate(v) for v in zip(*groups)], counts)
    return (*result, b"".join(corner_normals)) if with_normals else result
