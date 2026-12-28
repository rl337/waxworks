"""Spring Draba's fixed-topology leaf development, in plant-local millimetres."""

from math import cos, pi, sin

import numpy as np

from waxworks.environment.spring_draba import (
    BLADE_COLS,
    BLADE_ROWS,
    ROSETTE_LEAVES,
    STRAW,
    WINE,
    direction,
    leaf_hairs,
    mix,
    surface,
)
from waxworks.rendering.temporal import LocalClock, TemporalTransform


def _blade(a, p):
    u, v, span, fold, edge, light, dx, dy, sx, sy = a
    x, y, z, grow, reach, c, s, blush, dry, r, g, b = p
    w = span * grow
    h = reach * u * c
    across = w * v
    height = reach * u * s + w * fold
    weight = edge * blush
    rgb = tuple(
        ((base * (1 - weight) + float(wine) * weight) * (1 - dry) + float(straw) * dry)
        * light
        for base, wine, straw in zip((r, g, b), WINE, STRAW, strict=True)
    )
    return x + h * dx + across * sx, y + h * dy + across * sy, z + height, *rgb


class DrabaLeaves:
    """Compile two cotyledons and eleven rosette leaves once per shot.

    Shape and pigment share a single evaluation. Surface normals and hair
    roots are reconstructed from the resulting blade. Seed and flower
    topology stays with the existing procedural generator.
    """

    def __init__(self):
        u = np.linspace(0, 1, BLADE_ROWS + 1)[:, None]
        v = np.linspace(-1, 1, BLADE_COLS + 1)[None, :]
        self.organs = []
        rows = []
        for j in range(-2, ROSETTE_LEAVES):
            first = j < 0
            a = (j * pi + 0.32) if first else j * 2.4
            along, side = direction(a), direction(a + pi / 2)
            clock = LocalClock(0.85 if first else 1.42 + 0.33 * j)
            self.organs.append((j, clock, along, side))
            span = 0.012 + np.sin(pi * u ** (1.2 if first else 1.45)) ** 0.64
            fleck = np.sin(71 * u + 17 * v + j) * np.sin(13 * u - 37 * v + 3 * j)
            crinkle = 0.024 * fleck + 0.036 * np.sin(29 * u - 8 * np.abs(v) + j)
            fold = 0.43 + crinkle + 0.34 * v * v - 0.09 * np.exp(-v * v * 45)
            edge = np.clip(0.86 * v**6 + 0.8 * u**4 + 0.12 * fleck, 0, 1)
            light = 1 + 0.32 * np.exp(-v * v * 95) + 0.13 * fleck
            rows.append(
                np.stack(
                    np.broadcast_arrays(
                        u,
                        v,
                        (0.74 if first else 1.98) * span,
                        fold,
                        edge,
                        light,
                        *along[:2],
                        *side[:2],
                    ),
                    axis=-1,
                ).reshape(-1, 10)
            )
        self.transform = TemporalTransform(rows, 12, _blade)

    def pose(self, t, crown):
        """Return absolute articulation and material inputs and hair parameters."""
        params = []
        attachments = []
        for j, clock, along, side in self.organs:
            first = j < 0
            grow = 0.002 + 0.998 * clock.ramp(t, 0, 1.88 if first else 3.55)
            unfold = clock.ramp(t, 0.35, 2.42)
            dry = clock.ramp(t, 4.8 if first else 12.2, 7.2 if first else 19.2)
            reach = (2.35 if first else 12 - j * 0.61) * grow
            elevation = (
                1.12 * (1 - unfold) + (0.19 if first else 0.08 + 0.076 * j) - 0.19 * dry
            )
            blush = (
                clock.ramp(t, 1.5, 6.8) * (0.48 + 0.42 * cos(j * 2.3))
                if not first
                else 0.0
            )
            green = mix(
                [0.095, 0.218, 0.021], [0.029, 0.113, 0.017], clock.ramp(t, 0.8, 5.2)
            )
            params.append(
                (
                    *crown,
                    grow,
                    reach,
                    cos(elevation),
                    sin(elevation),
                    blush,
                    dry,
                    *green,
                )
            )
            attachments.append((j, grow, along, side, elevation, dry))
        return params, attachments

    def generate(self, evaluate, t, crown):
        """Yield the original ordered meshes, with the same material and hair bindings."""
        params, attachments = self.pose(t, crown)
        result = evaluate(params).astype("d", copy=False)
        for layer, (j, grow, along, side, elevation, dry) in zip(
            result, attachments, strict=True
        ):
            channels = layer.reshape(BLADE_ROWS + 1, BLADE_COLS + 1, 6)
            points = channels[:, :, :3]
            yield surface(
                ("cotyledon" if j < 0 else "rosette") + str(j),
                points,
                channels[:, :, 3:],
                bump=0.044,
            )
            if j >= 0:
                yield leaf_hairs(j, points, grow, along, side, elevation, dry)
