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
    relative = np.asarray(np.maximum(depth, 0.001, dtype=np.float32))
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


def defocus(native, rgb, depth, focus, projection, *, pupil=None, view=None):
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
    if high - low > 0.5:
        rows = np.empty((2, w, 3), "f")
        native.lens_edges(w, h, sigma.ctypes.data, result.ctypes.data, rows.ctypes.data)
    # A partial silhouette has two valid focal distances. Resolve both
    # locally, preserving nearer objects drawn after this patch. Align
    # crops to the pyramid and feather their outer margin.
    patches = []
    for region, low_z, high_z, owner, weight in getattr(view, "lens_layers", ()):
        seen = depth[region]
        if seen.shape != low_z.shape:
            raise ValueError("Detail and lens sample rates disagree")
        active = (seen == owner) & (low_z != high_z)
        if not active.any():
            continue
        box = tuple(
            slice(
                max(0, r.start // 64 * 64 - 128), min(n, (r.stop + 63) // 64 * 64 + 128)
            )
            for r, n in zip(region, depth.shape)
        )
        local = tuple(
            slice(r.start - b.start, r.stop - b.start) for r, b in zip(region, box)
        )

        def exposure(z):
            if np.array_equal(z[active], seen[active]):
                return result[box]
            field = depth[box].copy()
            field[local][active] = z[active]
            return defocus(native, rgb[box], field, focus, projection, pupil=pupil)

        a, b = exposure(low_z), exposure(high_z)
        axes = [np.arange(r.start, r.stop) for r in box]
        ramps = [
            np.clip(1 - np.maximum(r.start - x, x - r.stop) / 64, 0, 1)
            for r, x in zip(region, axes)
        ]
        alpha = np.outer(*ramps).astype("f")[..., None]
        patches.append((box, alpha * (a + weight * (b - a) - result[box])))
    for box, change in patches:
        result[box] += change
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


def pimpernel_lens(distance, seconds):
    """Focus and pupil radius in mm for the continuous Reed Bed camera.

    Use absolute film seconds on both sides of the handoff. Pull focus
    from the branch aim point to the near face of the five anthers. The
    offsets are inferred from the posed mesh, not physical measurements.
    """

    def ease(a, b):
        x = min(1.0, max(0.0, (seconds - a) / (b - a)))
        return x * x * (3 - 2 * x)

    seed = ease(45, 46.8) * (1 - ease(49, 53))
    blossom = ease(125.4, 126.45) * (1 - ease(126.85, 127.8))
    petal = ease(124, 125.45) * (1 - ease(126.85, 127.85))
    capsule = ease(207, 210) * (1 - ease(212, 213))
    focus = distance - 0.24 * seed - 0.87 * blossom - 1.45 * capsule
    pupil = pupil_radius(focus) * (1 - 0.72 * seed - 0.76 * petal - 0.67 * capsule)
    return focus, pupil


def field_flowers(native, view, pairs, scarlet, dry, *, samples):
    """Carry a visit flower's two depths through coverage and lens filtering."""
    import ctypes as ct

    if samples not in (1, 2):
        raise ValueError("Expected one or two samples per axis")
    pairs = np.ascontiguousarray(pairs, dtype="f").reshape(-1, 2, 3)
    callback = ct.CFUNCTYPE(None, *([ct.c_int] * 4), ct.c_void_p, ct.c_float)
    depth = np.ctypeslib.as_array(
        (ct.c_float * (view.w * view.h)).from_address(view.depth)
    ).reshape(view.h, view.w)
    errors = []

    @callback
    def capture(left, top, right, bottom, address, weight):
        try:
            # Native Sample is four floats, RGB followed by camera depth.
            h, w = bottom - top, right - left
            data = np.ctypeslib.as_array(
                (ct.c_float * (4 * h * w)).from_address(address)
            )
            y, x = top // samples, left // samples
            region = np.s_[
                y : (bottom + samples - 1) // samples,
                x : (right + samples - 1) // samples,
            ]
            fine = depth[
                y * samples : region[0].stop * samples,
                x * samples : region[1].stop * samples,
            ]
            coarse = fine.copy()
            i, j = top - y * samples, left - x * samples
            coarse[i : i + h, j : j + w] = data.reshape(h, w, 4)[..., 3]

            def resolve(values):
                if samples == 1:
                    return values.copy()
                return resolve_depth(
                    values, (values.shape[1] // 2, values.shape[0] // 2)
                )

            a, b = resolve(coarse), resolve(fine)
            if not hasattr(view, "lens_layers"):
                view.lens_layers = []
            view.lens_layers.append((region, a, b, a if weight < 0.5 else b, weight))
        except Exception as error:
            errors.append(error)

    native.wildflowers_lens(
        ct.byref(view),
        len(pairs),
        ct.c_void_p(pairs.ctypes.data),
        int(scarlet),
        ct.c_float(dry),
        capture,
    )
    if errors:
        raise errors[0]
