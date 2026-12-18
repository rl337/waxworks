"""Oriented seed placement and early growth in patch millimetres."""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, sin

import numpy as np

from waxworks.environment.pimpernel import UP, ramp, surface
from waxworks.environment.pimpernel_growth import direction, tube
from waxworks.models.detail import FullDetailObject
from waxworks.models.exhibition import Exhibit


def seating_height(terrain, grain):
    """Vertical translation to first contact, sampled across the grain facets."""
    lo, hi = grain.min((0, 1))[:2], grain.max((0, 1))[:2]
    local = terrain[
        (terrain[:, :, :2].max(1) >= lo).all(1)
        & (terrain[:, :, :2].min(1) <= hi).all(1)
    ]
    weights = np.array([(i, j, 8 - i - j) for i in range(9) for j in range(9 - i)]) / 8
    points = (weights @ grain).reshape(-1, 3)
    a, b, c = local.transpose(1, 0, 2)
    b, c = b - a, c - a
    det = b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0]
    valid = abs(det) > 1e-12
    a, b, c, det = a[valid], b[valid], c[valid], det[valid]
    best = -np.inf
    for start in range(0, len(points), 256):
        x, y, z = (points[start : start + 256, None, :] - a).transpose(2, 0, 1)
        u = (x * c[:, 1] - y * c[:, 0]) / det
        v = (y * b[:, 0] - x * b[:, 1]) / det
        inside = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        best = max(
            best, np.max((u * b[:, 2] + v * c[:, 2] - z)[inside], initial=-np.inf)
        )
    if not np.isfinite(best):
        raise ValueError("No supporting terrain beneath seed")
    return best


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Grain(FullDetailObject):
    """Half dimensions and resting heading and elevation in radians."""

    length: float = 0.27
    width: float = 0.174
    depth: float = 0.088
    heading: float = -0.31
    pitch: float = 0.14

    @property
    def axis(self):
        return cos(self.pitch) * direction(self.heading) + sin(self.pitch) * UP

    @lru_cache(maxsize=64)
    def shell(self):
        u = np.linspace(0.001, np.pi - 0.001, 17)[:, None, None]
        v = (np.arange(24) * np.pi / 12)[None, :, None]
        side = direction(self.heading + np.pi / 2)
        points = self.length * np.cos(u) * self.axis + np.sin(u) * (
            self.width * np.cos(v) * side
            + self.depth * np.sin(v) * np.cross(self.axis, side)
        )
        # Fine relief and mottling live in grain coordinates. The poles
        # taper together so the silhouette survives changes in orientation.
        fleck = np.random.default_rng(284).uniform(-1, 1, points.shape[:2] + (1,))
        ribs = np.cos(9 * v + 1.6 * np.sin(4 * u))
        relief = np.sin(u) * (0.019 * fleck + 0.013 * ribs - 0.08 * np.cos(u))
        points *= 1 + relief
        points[:, :, 2] -= points[:, :, 2].min()
        pigment = np.array([0.34, 0.082, 0.024]) * (
            0.93 + 0.23 * fleck + 0.09 * ribs - 0.24 * np.cos(u) ** 6
        )
        return surface("seed", points, pigment, True, 0.09)

    def growth(self, t, *, grass=False):
        # Begin inside the testa. Trace a fixed curve by length so the root
        # never pivots through the soil when a new segment appears.
        center = UP * self.shell()[1][:, :, 2].max() / 2
        start = center + 0.76 * self.length * self.axis
        organs = []
        for sign, delay, extent in ((-1, 0.09, 4.3), (1, 0.48, 0.55 if grass else 1.4)):
            reach = 0.006 + extent * ramp(t, delay, 2.35)
            s = np.linspace(0, 1, 33)[:, None]
            distance = reach * s
            turn = 0.135 if sign < 0 else 0.22
            forward = turn * (-np.expm1(-distance / turn))
            path = start + forward * self.axis + sign * (distance - forward) * UP
            if sign > 0:
                # Unbend the exposed hypocotyl, retaining its basal anchor.
                upright = ramp(t, 0.9, 2.35)
                target = start + 0.34 * UP if grass else extent * UP
                path += upright * s**2 * (3 - 2 * s) * (target - path[-1])
            radius = (
                0.012
                + 0.011 * ramp(t, delay, 1.75)
                + (0.066 if sign > 0 else 0.029) * ramp(t, 1.7, 4.2)
            )
            profile = 1 - 0.92 * s[:, 0] ** 3 if sign < 0 else 1 - 0.18 * s[:, 0]
            organs.append(
                tube(
                    "root" if sign < 0 else ("coleoptile" if grass else "hypocotyl"),
                    path,
                    radius * profile,
                    [0.63, 0.52, 0.33] if sign < 0 else [0.28, 0.41, 0.063],
                )
            )
        return organs, path[-1]
