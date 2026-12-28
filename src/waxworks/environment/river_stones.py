"""Smooth deterministic river stones; metres, Z-up, shared welded topology."""

import math
import random
from functools import lru_cache

from waxworks.mesh_preview.container_mesh import Mesh


@lru_cache(maxsize=3)
def topology(level):
    """Return welded unit-sphere vertices and faces, shared read-only."""
    t = (1 + math.sqrt(5)) / 2
    vertices = [
        (-1, t, 0),
        (1, t, 0),
        (-1, -t, 0),
        (1, -t, 0),
        (0, -1, t),
        (0, 1, t),
        (0, -1, -t),
        (0, 1, -t),
        (t, 0, -1),
        (t, 0, 1),
        (-t, 0, -1),
        (-t, 0, 1),
    ]

    def unit(p):
        return tuple(x / math.sqrt(sum(y * y for y in p)) for x in p)

    vertices = list(map(unit, vertices))
    faces = [
        (0, 11, 5),
        (0, 5, 1),
        (0, 1, 7),
        (0, 7, 10),
        (0, 10, 11),
        (1, 5, 9),
        (5, 11, 4),
        (11, 10, 2),
        (10, 7, 6),
        (7, 1, 8),
        (3, 9, 4),
        (3, 4, 2),
        (3, 2, 6),
        (3, 6, 8),
        (3, 8, 9),
        (4, 9, 5),
        (2, 4, 11),
        (6, 2, 10),
        (8, 6, 7),
        (9, 8, 1),
    ]
    for _ in range(level):
        cache = {}

        def midpoint(a, b):
            key = tuple(sorted((a, b)))
            if key not in cache:
                cache[key] = len(vertices)
                vertices.append(
                    unit(tuple((x + y) / 2 for x, y in zip(vertices[a], vertices[b])))
                )
            return cache[key]

        refined = []
        for a, b, c in faces:
            ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
            refined.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
        faces = refined
    return vertices, faces


def pebble(index, radius, level=2):
    """Return the seeded mesh in metres and its original shape family."""
    rng = random.Random(71000 + index)
    family = rng.choices(["rounded", "chunky", "elongated", "flat"], [35, 30, 25, 10])[
        0
    ]
    ratios = {
        "rounded": (1.0, rng.uniform(0.8, 1.05), rng.uniform(0.7, 0.95)),
        "chunky": (1.0, rng.uniform(0.75, 1.0), rng.uniform(0.8, 1.15)),
        "elongated": (1.35, rng.uniform(0.5, 0.7), rng.uniform(0.5, 0.8)),
        "flat": (1.0, rng.uniform(0.7, 1.0), rng.uniform(0.3, 0.45)),
    }[family]
    phase = rng.uniform(0, math.tau)
    vertices, faces = topology(level)
    result = []
    for x, y, z in vertices:
        # Low-frequency continuous deformation; no faceted noise or pole seams.
        warp = (
            1
            + 0.09 * math.sin(2.3 * x + phase) * math.cos(2.7 * y - phase)
            + 0.05 * x * z
        )
        p = [x, y, z]
        if family == "chunky":
            p = [math.copysign(abs(v) ** 0.88, v) for v in p]
        result.append(tuple(radius * ratio * v * warp for ratio, v in zip(ratios, p)))
    floor = min(v[2] for v in result)
    result = [(x, y, z - floor - 0.003) for x, y, z in result]
    return Mesh(f"pebble_{index:04}", "stone", result, list(faces)), family
