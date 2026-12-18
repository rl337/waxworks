"""Physical feature widths for the Reed Bed lens, in millimetres."""

from dataclasses import dataclass

import numpy as np

from waxworks.models.detail import AdaptableDetailObject, DetailLevel, DetailProfile
from waxworks.models.exhibition import Exhibit
from waxworks.rendering.macro_surface import SurfaceFootprint


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Feature(AdaptableDetailObject):
    """Use a one-pixel ramp unless the feature needs a longer transition."""

    pitch: float
    start: float = 1
    end: float = 2

    @property
    def detail_profile(self):
        return DetailProfile(((0, DetailLevel.FULL), (self.start, DetailLevel.MACRO)))

    def weight(self, footprint):
        return footprint.weight(self.pitch, start=self.start, end=self.end)


COAT = Feature(0.036)
SEED_GRID = Feature(0.006)
COTYLEDON = Feature(0.032)
BLADE = Feature(0.035)
PETAL = Feature(0.038)
GLAND = Feature(0.022)
STAMEN = Feature(0.249, 14, 21)
POLLEN = Feature(0.022, 1.25, 4.0)
WALL = Feature(0.052)
EYE = Feature(0.040)
LOAD = Feature(0.022)
BARK = Feature(0.045)
ROOT = Feature(0.018)
LITTER = Feature(0.032)


def footprint_for(points, eye, view, samples):
    """A camera-local density override holds detail fixed for paired reviews."""
    fixed = getattr(view, "detail_density", None)
    if fixed is not None:
        return SurfaceFootprint(fixed)
    return SurfaceFootprint.project(points, eye, view, samples)


def split_grid(mesh, columns):
    """Split each grid triangle into four coplanar children in fine-grid order.

    Midpoints carry both position and linear colour on the original diagonal.
    A zero-strength refinement therefore draws exactly the parent surface.
    """
    quads = mesh.reshape(-1, columns, 2, 3, 6)
    a, b, c = quads[:, :, 0].transpose(2, 0, 1, 3)
    d = quads[:, :, 1, 2]
    ab, bc, cd, da, ac = (a + b) / 2, (b + c) / 2, (c + d) / 2, (d + a) / 2, (a + c) / 2
    cells = np.stack(
        [
            a,
            ab,
            ac,
            a,
            ac,
            da,
            ab,
            b,
            bc,
            ab,
            bc,
            ac,
            da,
            ac,
            cd,
            da,
            cd,
            d,
            ac,
            bc,
            c,
            ac,
            c,
            cd,
        ],
        axis=2,
    )
    return cells.reshape(-1, columns, 2, 2, 6, 6).swapaxes(1, 2).reshape(-1, 3, 6)


def litter_tint(spans, visible, points, colors, view, samples):
    """Keep bark fissures, fine roots and leaf mottling tied to posed facets."""
    features = {"twig": BARK, "root": ROOT, "leaf": LITTER, "membrane": LITTER}
    result = colors[visible]
    eye = np.asarray(view.eye)
    base = offset = 0
    for kind, count in spans:
        # Each fragment has one anchor and moves as a unit.
        selected = visible[base]
        base += count
        if not selected:
            continue
        section = slice(offset, offset + count)
        offset += count
        weight = features[kind].weight(
            footprint_for(points[section], eye, view, samples)
        )
        if weight:
            rng = np.random.default_rng(base)
            # Paired faces share a patch, independent of camera and wetness.
            patch = np.repeat(rng.random((count + 1) // 2), 2)[:count]
            if kind == "twig":
                variation = 0.06 - 0.36 * patch**5
            elif kind == "root":
                variation = 0.14 * (patch - 0.5)
            else:
                variation = 0.08 - 0.24 * patch**2
            result[section] *= 1 + weight * variation[:, None]
            if kind == "membrane":
                # Match the native two-sided diffuse term. Add transmitted
                # light only to remaining tissue. Ribs keep their own shade.
                a, b, c = points[section].transpose(1, 0, 2)
                normals = np.cross(b - a, c - a)
                normals /= np.maximum(
                    np.linalg.norm(normals, axis=1, keepdims=True), 1e-12
                )
                normals[(normals * (eye - a)).sum(1) < 0] *= -1
                cosine = normals @ np.asarray(view.sun)
                diffuse = 0.45 + 0.68 * np.maximum(0, cosine) + 0.13 * normals[:, 2]
                attenuation = (0.22 + 0.11 * view.wet) * (0.65 + 0.35 * patch)
                through = weight * 0.68 * np.maximum(0, -cosine) * attenuation / diffuse
                result[section] *= 1 + through[:, None] * np.array([1, 0.72, 0.38])
    return result


def tissue_light(points, pigment, view, weight):
    """Blend prelit corners within one fragment, preserving holes and rib borders."""
    a, b, c = points.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    look = np.asarray(view.eye) - a
    normal[(normal * look).sum(1) < 0] *= -1
    sun = np.asarray(view.sun)
    half = sun + look / np.maximum(np.linalg.norm(look, axis=1, keepdims=True), 1e-12)
    half /= np.maximum(np.linalg.norm(half, axis=1, keepdims=True), 1e-12)
    gloss = np.clip((normal * half).sum(1), 0, 1) ** 28
    diffuse = 0.45 + 0.68 * np.clip(normal @ sun, 0, 1) + 0.13 * normal[:, 2]
    flat = pigment * diffuse[:, None]
    flat += (0.023 + 0.055 * view.wet) * gloss[:, None] * [0.78, 0.89, 1]
    _, index, count = np.unique(
        points.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True
    )
    index = index.reshape(-1)
    mean = np.zeros((len(count), 3))
    np.add.at(mean, index, np.repeat(flat, 3, axis=0))
    smooth = (mean / count[:, None])[index].reshape(points.shape)
    return (1 - weight) * flat[:, None] + weight * smooth


def refine_fragment(points, light, kind, weight):
    """Split lit faces, retaining the coarse diagonal as weight approaches zero.

    The first ten six-sided bands of each stem span form the main shaft.
    Keep both terminal seams linear so the cut caps still meet them.
    Tissue loses area only on exposed edges, never across an internal seam.
    """
    corners = np.concatenate((points, light), axis=2)
    mid = (corners + np.roll(corners, -1, axis=1)) * 0.5
    if kind == "membrane":
        _, ids = np.unique(points.reshape(-1, 3), axis=0, return_inverse=True)
        ids = ids.reshape(-1, 3)
        edges = np.sort(np.stack((ids, np.roll(ids, -1, axis=1)), axis=2), axis=2)
        _, index, counts = np.unique(
            edges.reshape(-1, 2), axis=0, return_inverse=True, return_counts=True
        )
        boundary = counts[index.reshape(-1, 3)] == 1
        rng = np.random.default_rng(328)
        loss = boundary * weight * rng.uniform(0.03, 0.29, boundary.shape)
        mid += loss[:, :, None] * (np.roll(corners, 1, axis=1) - mid)
    else:
        # Each band uses (a,b,c), (c,b,d). Interpolate the centreline
        # through the existing knots and round the six chords per ring.
        bands = points.reshape(10, 6, 2, 3, 3)
        rings = np.concatenate((bands[:, :, 0, 0], bands[-1:, :, 1, 0]))
        centers = rings.mean(1)
        padded = np.pad(centers, ((1, 1), (0, 0)), mode="edge")
        bend = -np.diff(padded, n=2, axis=0)
        bend[[0, -1]] = 0
        rise = (bend[1:] + bend[:-1]) / 16
        radial = rings - centers[:, None]
        arc = (radial + np.roll(radial, -1, axis=1)) * (1 / np.sqrt(3) - 0.5)
        arc[[0, -1]] = 0
        m = mid.reshape(10, 6, 2, 3, 6)
        m[:, :, 0, 0, :3] += weight * arc[:-1]
        m[:, :, 1, 2, :3] += weight * arc[1:]
        offset = weight * rise[:, None]
        m[:, :, 0, 2, :3] += offset
        m[:, :, 1, 1, :3] += offset
        diagonal = offset + weight * (arc[:-1] + arc[1:]) / 2
        m[:, :, 0, 1, :3] += diagonal
        m[:, :, 1, 0, :3] += diagonal
    a, b, c = corners.transpose(1, 0, 2)
    ab, bc, ca = mid.transpose(1, 0, 2)
    return np.stack((a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca), axis=1).reshape(
        -1, 3, 6
    )
