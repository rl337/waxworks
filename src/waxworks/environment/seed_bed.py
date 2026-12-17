"""Local, independently addressable mineral aggregates and rain response."""

from dataclasses import dataclass

import numpy as np

from waxworks.environment.river_stones import topology
from waxworks.models.detail import FullDetailObject
from waxworks.models.exhibition import Exhibit, NativeView

# Original physical soil study in linear RGB, including its exposure scale.
SHADES = np.array(
    [
        [0.115, 0.051, 0.021],
        [0.065, 0.027, 0.012],
        [0.21, 0.11, 0.05],
        [0.33, 0.21, 0.105],
        [0.046, 0.022, 0.014],
    ]
)
FREQUENCIES = [0.34, 0.26, 0.19, 0.05, 0.16]
DAMP_SCALE = 0.69


DUST_RGB = np.array([1.48, 1.44, 1.31])


def dry_grains(damp):
    """Mineral dust coats the darker aggregates, preserving their variation."""
    return np.minimum(0.94, np.sqrt(np.maximum(0, damp)) * DUST_RGB)


def grain_finish(dry, damp, wetness):
    """One continuous linear-light transition for meshes and texture samples."""
    w = np.clip(np.asarray(wetness), 0, 1)[..., None]
    return dry * (1 - w) + damp * w


def mineral_pigment(tint):
    """Centre filtered dust on the area-average dry aggregate palette."""
    mean = np.average(dry_grains(SHADES * DAMP_SCALE), axis=0, weights=FREQUENCIES)
    return np.clip(mean * (1 + tint[..., None]), 0.015, 0.92)


@Exhibit(
    productions=("reed-bed",),
    collections=("terrain",),
    incomplete=(
        "Scatter assumes a horizontal clay patch. Revisit for grains on curved "
        "or vertical surfaces such as bark."
    ),
    views=(
        NativeView("above", "Overhead", 78),
        NativeView("macro", "Macro · mineral grains", 65, padding=0.21),
        NativeView("studio", "Three-quarter", 22, 25),
    ),
)
@dataclass(frozen=True)
class GrainBed(FullDetailObject):
    centers: np.ndarray
    vertices: np.ndarray
    faces: np.ndarray
    albedo: np.ndarray
    damp: np.ndarray

    @classmethod
    def scatter(cls, patch, seed=246, *, anchor=None):
        """Metre-scale coordinates. Taper density near the macro patch boundary."""
        rng = np.random.default_rng(seed)
        x, y = rng.uniform(-1, 1, (2, 3400))
        x *= 0.009
        y *= 0.005
        z, clay = patch.sample(x, y)
        radii = 0.000026 + 0.000154 * rng.random(len(x)) ** 3
        fade = np.clip((1 - np.hypot(x / 0.009, y / 0.005)) * 4, 0, 1)
        keep = rng.random(len(x)) < fade * (1 - 0.93 * clay)
        if anchor is not None:
            # Place the first aggregate at the former clay support point.
            x[0], y[0] = anchor
            z[0] = patch.sample(x[0], y[0])[0]
            radii[0] = 0.000147
            keep[0] = True
        # Finer particles collect on the floor and thin out along the lips.
        fine = np.random.default_rng([seed, 42])
        u, v = fine.uniform(-0.0016, 0.0016, (2, 1400))
        floor, hard = patch.sample(u, v)
        density = np.clip(1 - np.hypot(u, v) / 0.0016, 0, 1) * (1 - hard) ** 2
        keep = np.r_[keep, fine.random(len(u)) < density]
        x, y, z = np.r_[x, u], np.r_[y, v], np.r_[z, floor]
        radii = np.r_[radii, fine.uniform(0.000021, 0.000061, len(u))]
        chosen = []
        for k in np.flatnonzero(keep):
            if chosen:
                delta = np.hypot(x[chosen] - x[k], y[chosen] - y[k])
                if np.any(delta < 1.18 * (radii[k] + radii[chosen])):
                    continue
            chosen.append(k)
        centers = np.stack((x, y, z), axis=1)[chosen]
        verts, faces = topology(1)
        n = len(chosen)
        local = np.array(verts)[None, :, :] * rng.uniform(
            0.85, 1.12, (n, len(verts), 1)
        )
        local *= radii[chosen, None, None]
        local[:, :, 1] *= rng.uniform(0.58, 1, (n, 1))
        local[:, :, 2] *= rng.uniform(0.52, 0.95, (n, 1))
        angle = rng.uniform(0, 2 * np.pi, (n, 1))
        a, b = local[:, :, 0].copy(), local[:, :, 1].copy()
        local[:, :, 0] = np.cos(angle) * a - np.sin(angle) * b
        local[:, :, 1] = np.sin(angle) * a + np.cos(angle) * b
        vertices = centers[:, None, :] + local
        damp = SHADES[rng.choice(len(SHADES), n, p=FREQUENCIES)] * DAMP_SCALE
        return cls(centers, vertices, np.asarray(faces), dry_grains(damp), damp)


def moisture(dose, clay, relief):
    """Dimensionless artistic wetting and washing response to local rain mass."""
    retained = np.maximum(0, dose) * np.clip(1 - 175 * relief, 0.55, 1.6)
    return 1 - np.exp(-retained * (1.15 - 0.57 * clay)), 1 - np.exp(-retained * 0.65)


def mesh_weight(pitch):
    """Blend from filtered material to resolved grains over 8–24 microns."""
    u = np.clip((24e-6 - pitch) / 16e-6, 0, 1)
    return u * u * (3 - 2 * u)
