"""Stable rest coordinates for procedural textures on the study's plant meshes."""

from functools import lru_cache

import numpy as np

from waxworks.environment import (
    pimpernel,
    pimpernel_fruit,
    pimpernel_growth,
    plant_patch,
    spring_draba,
)


@lru_cache(maxsize=1)
def _reference():
    # Bind each organ at a well-resolved pose, independent of seek order.
    # Use persistent names because the triangle offsets change as buds appear.
    reference = {}

    def bind(organs, select):
        for name, triangles, *_ in organs:
            if select(name):
                reference[name] = (triangles * 0.001).astype("<f4").tobytes()

    bind(pimpernel_growth.pose(24 - 1 / 24), lambda name: True)
    bind(pimpernel.pose(0), lambda name: name.startswith("coat"))
    bind(
        pimpernel_fruit.pose(7),
        lambda name: (
            name.startswith("bud")
            and not ("-corolla" in name or "-sepal" in name or "-pedicel" in name)
        ),
    )
    bind(
        pimpernel_fruit.pose(18.5),
        lambda name: name.startswith("seed-") or name.endswith(("-bowl", "-lid")),
    )
    bind(plant_patch.neighbours(16), lambda name: True)
    # The original apical pair becomes the first new node.
    for sign in ("1", "-1"):
        reference["tip" + sign] = reference["main0/" + sign]
    return reference


def rest_positions(organs):
    """Pack per-corner reference positions in the current draw order."""
    reference = _reference()
    positions = []
    for name, triangles, *_ in organs:
        data = reference[name]
        size = len(triangles) * 36
        # The seedling uses a prefix of the same indexed root and stem.
        if size != len(data) and not (name == "root-to-tip" and size < len(data)):
            raise ValueError(f"Inconsistent rest topology for {name}")
        positions.append(data[:size])
    return b"".join(positions)


@lru_cache(maxsize=16)
def blade_coordinates(topology):
    """Pack blade cell origin and signed row count in unused bound material XYZ.

    Positive rows indicate the first triangle of a quad, negative the second.
    A Z tag of 1 marks the thin septum, with lateral position and cell
    step in XY. Other organs retain ordinary rest-space shading.
    """
    result = np.zeros((sum(n for _, n in topology), 3), dtype="<f4")
    offset = 0
    for name, n in topology:
        if name.startswith("draba-"):
            count = spring_draba.ROSETTE_LEAVES * spring_draba.BLADE_FACES
            rows, cols = spring_draba.BLADE_ROWS, spring_draba.BLADE_COLS
            start = offset + count
            membranes = spring_draba.FLOWERS * spring_draba.SEPTUM_FACES
            if count + membranes > n:
                raise ValueError(f"Missing draba material ranges for {name}")
            sheet = result[start : start + membranes]
            step = 2 / (spring_draba.V.size - 1)
            sheet[:, 0] = np.tile(
                spring_draba.V[0, :-1].repeat(2),
                membranes // (2 * (spring_draba.V.size - 1)),
            )
            sheet[::2, 1] = step
            sheet[1::2, 1] = -step
            sheet[:, 2] = 1
        elif (
            name.startswith(("true", "tip", "main", "lateral"))
            and name.endswith(("1", "-1"))
            and n in (1536, 6144)
        ):
            rows = 32 if n == 1536 else 64
            cols = rows * 3 // 4
            count = n
        else:
            count = 0
        if count:
            cells = np.arange(count) // 2 % (rows * cols)
            block = result[offset : offset + count]
            block[:, 0] = (cells // cols) / rows
            block[:, 1] = 2 * (cells % cols) / cols - 1
            block[::2, 2] = rows
            block[1::2, 2] = -rows
        offset += n
    return result
