"""Lens-filtered detail and thin dielectric surfaces in linear RGB."""

from dataclasses import dataclass
from math import isfinite

import numpy as np

from waxworks.rendering.dielectric import DielectricMaterial


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


@dataclass(frozen=True)
class SurfaceFootprint:
    """Resolved pixels per scene unit. Zero rejects invisible surfaces.

    >>> SurfaceFootprint(100).weight(.025)
    1.0
    """

    density: float

    def weight(self, pitch, *, start=1.0, end=2.0):
        """Smoothly admit one feature over a delivery-pixel interval."""
        if not (0 <= start < end and pitch > 0 and isfinite(pitch)):
            raise ValueError("Expected a positive pitch and ordered thresholds")
        u = min(1.0, max(0.0, (self.density * pitch - start) / (end - start)))
        return u * u * (3 - 2 * u)

    @classmethod
    def project(cls, points, eye, view, samples, motion_px=0.0):
        """Project a local patch using axial depth and RMS lens/motion blur.

        Points and focus share units. Samples is the linear supersampling
        factor. Motion is shutter travel in delivery pixels. No camera
        disables refinement. Reject invalid pixel scales.
        """
        if (
            samples < 1
            or not isfinite(samples)
            or motion_px < 0
            or not isfinite(motion_px)
        ):
            raise ValueError("Invalid sampling or shutter travel")
        if view is None:
            return cls(0.0)
        rel = points.reshape(-1, 3) - eye
        z = rel @ np.asarray(view.front)
        depth = float(z.mean())
        if depth <= 0:
            return cls(0.0)
        for axis, extent in ((view.right, view.w), (view.up, view.h)):
            offset = rel @ np.asarray(axis) * view.f
            edge = 0.5 * extent * z
            if np.all(offset > edge) or np.all(offset < -edge):
                return cls(0.0)
        # Project corresponding material locations, not just the centroid.
        # Camera tracking can cancel translation, while a stationary centre
        # can hide substantial bending at the tips.
        pose = getattr(view, "shutter_pose", None)
        pair = getattr(view, "motion_pair", None)
        if pose is not None or pair is not None:
            if pair is None:
                before = after = points.reshape(-1, 3)[::max(1, (points.size // 3 + 31) // 32)]
            else:
                before, after = pair
                if before.shape != after.shape or before.shape[-1] != 3:
                    raise ValueError("Motion needs corresponding points")
                before, after = before.reshape(-1, 3), after.reshape(-1, 3)
                step = max(1, (len(before) + 31) // 32)
                before, after = before[::step], after[::step]
            axes = np.array([np.asarray(view.right), np.asarray(view.up)])
            front = np.asarray(view.front)
            start = before - eye
            if pose is None:
                end, basis, direction, scale = after - eye, axes, front, view.f
            else:
                origin, target, vertical, focal = pose
                direction = _unit(target - origin)
                right = _unit(np.cross(direction, vertical))
                basis = np.stack([right, np.cross(right, direction)])
                end, scale = after - origin, view.w * focal
            z0, z1 = start @ front, end @ direction
            valid = (z0 > 0) & (z1 > 0)
            if valid.any():
                old = (start[valid] @ axes.T) * (view.f / z0[valid, None])
                new = (end[valid] @ basis.T) * (scale / z1[valid, None])
                motion_px += (
                    np.sqrt(np.mean(np.sum((new - old) ** 2, axis=1))) / samples
                )
        projection = view.f / samples
        sigma = (
            0.5 * projection * view.pupil * abs(1 / view.focus - 1 / depth)
            if view.focus > 0
            else 0.0
        )
        return cls(projection / depth / max(1.0, (sigma**2 + motion_px**2 / 12) ** 0.5))


@dataclass(frozen=True)
class ThinSurface:
    """Two-sided tissue with estimated thickness and scattering length in mm.

    Uses Beer–Lambert attenuation, local diffusion on a regular surface
    grid and a rough dielectric highlight. Does not trace refracted rays.
    """

    medium: DielectricMaterial
    thickness_mm: float
    scatter_mm: float
    roughness: float

    def __post_init__(self):
        if not (
            0 < self.roughness <= 1
            and 0 < self.thickness_mm < float("inf")
            and 0 <= self.scatter_mm < float("inf")
        ):
            raise ValueError("Invalid tissue parameters")

    def shade(self, p, n, color, eye, sun, relief, thickness, *, closed=False):
        """Return linear RGB on a rows × columns grid in mm, without mutation.

        Relief is a height field in mm. Thickness is a relative multiplier.
        The last column wraps only for periodic grids. Sun must be unit length.
        """
        du = np.gradient(p, axis=0)
        dv = (
            (np.roll(p, -1, 1) - np.roll(p, 1, 1)) * 0.5
            if closed
            else np.gradient(p, axis=1)
        )
        hu = np.gradient(relief, axis=0)
        hv = (
            (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * 0.5
            if closed
            else np.gradient(relief, axis=1)
        )
        slope = sum(
            delta[..., None]
            * direction
            / np.maximum((direction**2).sum(-1, keepdims=True), 1e-7)
            for delta, direction in ((hu, du), (hv, dv))
        )
        n = _unit(n - np.clip(slope, -0.32, 0.32))
        v = _unit(eye - p)
        n = np.where((n * v).sum(-1, keepdims=True) < 0, -n, n)
        mu = n @ sun
        path = (
            self.thickness_mm
            * 0.001
            * np.asarray(thickness)
            / np.maximum(0.45, abs(mu))
        )
        attenuation = np.exp(
            -path[..., None] * np.asarray(self.medium.absorption_per_m)
        )
        transmitted = color * attenuation * np.maximum(-mu, 0)[..., None]
        # Integrate neighbouring irradiance without leaking across an open edge.
        scattered = transmitted.copy()
        for axis in (0, 1):
            for step in (-1, 1):
                other = np.roll(transmitted, step, axis)
                dist2 = ((p - np.roll(p, step, axis)) ** 2).sum(-1)
                w = 0.24 * self.scatter_mm**2 / (dist2 + self.scatter_mm**2 + 1e-15)
                if axis == 0 or not closed:
                    if axis == 0:
                        w[0 if step == 1 else -1, :] = 0
                    else:
                        w[:, 0 if step == 1 else -1] = 0
                scattered += w[..., None] * (other - transmitted)
        h = _unit(v + sun)
        f0 = ((self.medium.ior - 1) / (self.medium.ior + 1)) ** 2
        fresnel = f0 + (1 - f0) * (1 - np.clip((h * v).sum(-1), 0, 1)) ** 5
        alpha2 = self.roughness**4
        distribution = (
            alpha2 / (1 + (alpha2 - 1) * np.clip((n * h).sum(-1), 0, 1) ** 2) ** 2
        )
        nv = np.maximum(0.001, (n * v).sum(-1))
        nl = np.maximum(0, mu)
        k = (self.roughness + 1) ** 2 / 8
        spec = (
            fresnel * distribution * nl / (4 * (nv * (1 - k) + k) * (nl * (1 - k) + k))
        )
        return (
            color * (0.49 + 0.12 * n[..., 2] + 0.64 * nl * (1 - fresnel))[..., None]
            + 0.64 * scattered
            + spec[..., None]
        )


def transmitted_irradiance(height_mm, pitch_mm, medium, *, samples=4):
    """Trace vertical parallel light through a clear height field to its base.

    Height is a positive 2D array in mm on a square lattice above a diffuse
    receiver in optical contact. Return relative linear RGB irradiance there.
    Uses a single air-to-medium interface, Fresnel loss and absorption.
    Escaping rays are lost. Supports 1 to 8 strata per axis. Invalid grids
    and sampling budgets raise ValueError. No scene buffers are changed.

    >>> plate = transmitted_irradiance(np.ones((5, 5)), .1, DielectricMaterial(1.5,(0,0,0)))
    >>> round(float(plate[2, 2, 0]), 3)
    0.96
    """
    z = np.asarray(height_mm, dtype=float)
    if (
        z.ndim != 2
        or min(z.shape) < 2
        or not np.isfinite(z).all()
        or np.any(z <= 0)
        or not 0 < pitch_mm < float("inf")
        or not isinstance(samples, int)
        or not 1 <= samples <= 8
        or medium.ior < 1
    ):
        raise ValueError(
            "Expected a finite positive height field, pitch and bounded sample count"
        )
    # Bilinear interpolation of normals and height at subpixel ray origins.
    dy, dx = np.gradient(z, pitch_mm)
    fields = np.stack([z, dx, dy], axis=-1)
    h, w = z.shape
    y, x = np.indices(z.shape)
    result = np.zeros((*z.shape, 3))
    eta = 1 / medium.ior
    for sy in range(samples):
        for sx in range(samples):
            a = x + (sx + 0.5) / samples - 0.5
            b = y + (sy + 0.5) / samples - 0.5

            def neighbours(xx, yy):
                i, j = np.floor(xx).astype(int), np.floor(yy).astype(int)
                u, v = xx - i, yy - j
                for off_x, wx in enumerate((1 - u, u)):
                    for off_y, wy in enumerate((1 - v, v)):
                        yield i + off_x, j + off_y, wx * wy

            depth, gx, gy = sum(
                fields[j.clip(0, h - 1), i.clip(0, w - 1)] * wt[..., None]
                for i, j, wt in neighbours(a, b)
            ).transpose(2, 0, 1)
            ci = 1 / np.sqrt(1 + gx * gx + gy * gy)
            ct = np.sqrt(1 - eta**2 * (1 - ci * ci))
            bend = (ct - eta * ci) * ci
            travel = depth / (eta + bend)
            reflect = 0.5 * (
                ((eta * ci - ct) / (eta * ci + ct)) ** 2
                + ((ci - eta * ct) / (ci + eta * ct)) ** 2
            )
            flux = (
                (1 - reflect[..., None])
                * np.exp(
                    -0.001 * travel[..., None] * np.asarray(medium.absorption_per_m)
                )
                / samples**2
            )
            for i, j, wt in neighbours(
                a + travel * bend * gx / pitch_mm, b + travel * bend * gy / pitch_mm
            ):
                keep = (i >= 0) & (i < w) & (j >= 0) & (j < h)
                np.add.at(result, (j[keep], i[keep]), flux[keep] * wt[keep, None])
    return result
