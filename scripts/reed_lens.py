"""Linear-light depth of field for the Reed Bed perspective cameras.

Distances are in mm. Projection is in final image pixels, never raster samples.
"""

import math

import cv2
import numpy as np


def pupil_radius(focus):
    return min(1.8, 0.016 * focus)


def lens_sigma(depth, focus, projection, *, pupil=None):
    """Signed Gaussian sigma matching the second moment of a uniform aperture disk.

    Projecting a ray from the edge of the pupil gives f*r*(1/focus - 1/z).
    Use a constant angular aperture in macro views and limit the physical
    radius on the pullback. Positive values are behind the focus plane.
    """
    if not (
        math.isfinite(focus)
        and focus > 0
        and math.isfinite(projection)
        and projection > 0
    ):
        raise ValueError("Expected positive finite focus and projection")
    if pupil is None:
        pupil = pupil_radius(focus)
    if not math.isfinite(pupil) or pupil < 0:
        raise ValueError("Invalid pupil radius")
    relative = np.maximum(depth, 0.001, dtype=np.float32)
    np.divide(-focus, relative, out=relative)
    relative += 1
    relative *= 0.5 * projection * pupil / focus
    # Limit extreme near-field footprints in frame units.
    return np.clip(relative, -0.024 * projection, 0.024 * projection, out=relative)


def resolve_depth(depth, size):
    """Keep foreground coverage at silhouettes when resolving the bee raster."""
    w, h = size
    if depth.shape == (2 * h, 2 * w):
        return cv2.min(
            cv2.min(depth[::2, ::2], depth[1::2, ::2]),
            cv2.min(depth[::2, 1::2], depth[1::2, 1::2]),
        )
    return cv2.resize(depth, size, interpolation=cv2.INTER_NEAREST_EXACT)


def defocus(native, rgb, depth, focus, projection, *, pupil=None):
    """Resolve a continuous blur pyramid before tone mapping and shutter integration.

    Each side of focus has its own normalised colour pyramid. Suppressing
    sharp samples in the far layer prevents orange petals bleeding into the
    distant field. The depth map and the input colour buffer are read-only.
    """
    h, w = depth.shape
    if not w or not h or w * h > 2**31 - 1:
        raise ValueError("Invalid depth dimensions")
    if rgb.shape != (h, w, 3) or rgb.dtype != np.float32:
        raise ValueError("Expected linear float32 RGB and matching axial depth")
    sigma = np.ascontiguousarray(lens_sigma(depth, focus, projection, pupil=pupil))
    rgb = np.ascontiguousarray(rgb)
    low, high, _, _ = cv2.minMaxLoc(sigma)
    if max(-low, high) < 0.01:
        return rgb
    result = rgb.copy()
    for sign, limit in ((1, high), (-1, -low)):
        if limit < 0.01:
            continue
        layer = np.empty((h, w, 4), "f")
        native.lens_layer(
            h * w,
            rgb.ctypes.data,
            sigma.ctypes.data,
            sign / (projection * 0.006),
            layer.ctypes.data,
        )
        last = 0.0
        step = 1
        while last < limit:
            # pyrDown adds (step²-1)/3 variance. Reconstruction adds
            # (step²-1)/6. Account for both before filtering this level.
            if step > 1:
                layer = cv2.pyrDown(layer)
            height, width = layer.shape[:2]
            target = 1.2 * step
            soft = cv2.GaussianBlur(
                layer, (0, 0), math.sqrt(1.2**2 - 0.5 * (1 - 1 / step**2))
            )
            native.lens_level(
                w,
                h,
                sigma.ctypes.data,
                result.ctypes.data,
                width,
                height,
                soft.ctypes.data,
                step,
                target,
                sign,
            )
            del soft
            last = target
            step *= 2
    return result


def shadow_filter(mask, sigma_uhd):
    """Preserve penumbra size in frame units, including odd raster widths."""
    sigma = sigma_uhd * mask.shape[1] / 3840
    if sigma < 0.25:
        return mask
    k = 2 * max(1, round(2.1 * sigma)) + 1
    return cv2.GaussianBlur(mask, (k, k), sigma)


def tone_map(rgb, noise=None):
    """Use the growth shot's highlight shoulder on petals and wings too."""
    light = rgb * 1.32
    excess = np.maximum(light - 0.54, 0)
    light -= excess**2 / (excess + 0.52)
    frame = np.clip(light, 0, 1) ** 0.455
    if noise is not None:
        frame += noise[:, :, None]
    return np.uint8(255 * np.clip(frame, 0, 1))
