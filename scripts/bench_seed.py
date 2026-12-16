"""Render the germination close-up from the existing moving contact cages (mm)."""

import numpy as np

from waxworks.environment.pimpernel import coat_profile, grid, ramp, seed_frame, shoot
from waxworks.models.detail import (
    AdaptableDetailObject,
    DetailContext,
    DetailLevel,
    DetailProfile,
)


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _refine(a, axis, wrap):
    """One cubic midpoint per edge, periodic around each leaf."""
    a = a.swapaxes(0, axis)
    prev, nxt = np.roll(a, 1, 0), np.roll(a, -1, 0)
    if not wrap:
        prev[0], nxt[-1] = 2 * a[0] - a[1], 2 * a[-1] - a[-2]
    smooth = (prev + 4 * a + nxt) / 6
    mid = (a + nxt) / 2
    out = np.stack((smooth, mid), axis=1).reshape(-1, *a.shape[1:])
    return (out if wrap else out[:-1]).swapaxes(0, axis)


def _patch(tri, rgb, cols, closed, levels):
    rows = len(tri) // (2 * (cols - int(not closed))) + 1
    faces = grid(rows, cols, closed)
    pts = np.empty((rows * cols, 3))
    pts[faces] = tri
    colors = np.stack(
        [np.bincount(faces.ravel(), weights=np.repeat(c, 3)) for c in rgb.T], axis=1
    )
    colors /= np.bincount(faces.ravel())[:, None]
    data = np.column_stack((pts, colors)).reshape(rows, cols, 6)
    for _ in range(levels):
        data = _refine(_refine(data, 0, False), 1, closed)
    return data[..., :3], data[..., 3:]


def _normals(p, closed):
    du = np.gradient(p, axis=0)
    dv = np.roll(p, -1, 1) - np.roll(p, 1, 1) if closed else np.gradient(p, axis=1)
    n = _unit(np.cross(du, dv))
    if np.sum(n * (p - p.mean((0, 1)))) < 0:
        n = -n
    return n


def _mesh(p, pigment, n, sun, closed, transmission=0):
    light = n @ sun
    shade = (
        0.49
        + 0.64 * np.maximum(light, 0)
        + 0.12 * n[..., 2]
        + transmission * np.maximum(-light, 0)
    )
    data = np.concatenate((p, pigment * shade[..., None]), axis=-1)
    return data.reshape(-1, 6)[grid(*p.shape[:2], closed)]


def shell_layers(tri, rgb, sun, levels):
    """Keep the collision exterior and build the lining and fracture rim inward."""
    p, color = _patch(tri, rgb, coat_profile(1)[1].shape[1], False, levels)
    n = _normals(p, False)
    u, v = np.meshgrid(
        np.linspace(0, 1, len(p)), np.linspace(0, 1, p.shape[1]), indexing="ij"
    )
    # Fine mottling follows the coat even after the halves tumble.
    # A fixed, fine cellular relief breaks up the broad raised scales.
    # Use a shared rest grid for both refinement levels.
    rng = np.random.default_rng(857)
    step = 2 ** (2 - levels)
    size = tuple((dim - 1) * step + 1 for dim in u.shape)
    grain = rng.uniform(-1, 1, size)[::step, ::step]
    pattern = 0.6 * grain + 0.4 * np.sin(173 * u + 4 * np.sin(51 * v)) * np.sin(
        164 * v + 3 * np.sin(75 * u)
    )
    pattern *= np.sin(np.pi * u)
    n = _unit(n + 0.075 * pattern[..., None] * _unit(np.gradient(p, axis=0)))
    color = (color * [1.28, 1.32, 1.04] + [0.009, 0.005, 0.001]) * (
        1 + 0.28 * pattern[..., None]
    )
    thickness = 0.031 * (0.8 + 0.2 * np.sin(np.pi * u)) * (1 + 0.06 * pattern)
    inside = p - n * thickness[..., None]
    lining = color * 0.72 + [0.048, 0.025, 0.009]
    yield _mesh(p, color, n, sun, False)
    yield _mesh(inside, lining, -n, sun, False)

    def perimeter(a):
        return np.concatenate([a[:-1, 0], a[-1, :-1], a[:0:-1, -1], a[0, :0:-1]])

    edge = perimeter(p)
    back = perimeter(inside)
    rim = np.stack([edge, back])
    rim_n = _normals(rim, True)
    lip = np.stack([perimeter(color), perimeter(lining)]) + [0.054, 0.029, 0.011]
    yield _mesh(rim, lip, rim_n, sun, True)


def lined_lobe(points, t, rotation, shift):
    """Inset only the rendered reserves when using the thick shell variant."""
    if t >= 8.35:
        return points
    center = seed_frame(t, shoot(t)[1])[0] @ rotation + shift
    return points + (center - points) * (0.055 * (1 - ramp(t, 6.95, 8.35)))


def seed_surfaces(organs, points, sun, t, distance, rotation, shift=0):
    """Use the final rigid-body transforms, including both detached halves."""
    start = 0
    levels = 2 if distance < 14 else 1
    for name, triangles, rgb, normals, _ in organs:
        tri = points[start : start + len(triangles)]
        start += len(triangles)
        if name.startswith("coat"):
            yield from shell_layers(tri, rgb, sun, levels)
        elif name.startswith("cotyledon"):
            tri = lined_lobe(tri, t, rotation, shift)
            p, color = _patch(tri, rgb, 32, True, levels)
            n = _normals(p, True)
            u = np.linspace(0, 1, len(p))[:, None]
            v = np.arange(p.shape[1]) * 2 * np.pi / p.shape[1]
            # The inward-facing fold sees less sky until the lobes open.
            shade = 1 - (1 - ramp(t, 6.6, 8.5)) * 0.35 * np.maximum(-np.sin(v), 0)
            width = abs(np.cos(v))
            # Small asymmetries and curved secondary veins fading towards the margin.
            path = 4.6 * u - 0.97 * width**1.6 + 0.19 * np.sin(7 * u + np.cos(v))
            branch = np.sin(np.pi * path)
            veins = np.exp(-34 * branch**2) * (1 - width**2) * np.sin(np.pi * u)
            veins += 0.75 * np.exp(-140 * width**2)
            shade = shade * (
                1 + 0.055 * np.cos(29 * u + 2 * np.cos(5 * v)) * np.sin(13 * v + 9 * u)
            )
            color = (
                color
                * (
                    shade
                    * (0.93 + 0.09 * np.sin(8 * u + v) + 0.04 * np.cos(24 * u - 3 * v))
                )[..., None]
            )
            color += veins[..., None] * [0.026, 0.038, 0.008]
            yield _mesh(p, color, n, sun, True, 0.22)
            # Close the two finite end rings with a rounded pole.
            for i, j in ((0, 1), (-1, -2)):
                axis = _unit(p[i].mean(0) - p[j].mean(0))
                pole = p[i].mean(0) + 0.003 * axis
                tip = np.broadcast_to(pole, p[i].shape)
                yield _mesh(
                    np.stack([p[i], tip]),
                    color[i],
                    np.stack([n[i], np.broadcast_to(axis, tip.shape)]),
                    sun,
                    True,
                    0.22,
                )[::2]
        else:
            # Preserve the other organs' deformation and shared corner normals.
            light = (normals @ rotation @ sun) / 127
            lit = rgb[:, None, :] * (0.54 + 0.56 * abs(light))[..., None]
            yield np.concatenate((tri, lit), axis=-1)


def whole_seed(tri, rgb, sun):
    """Shade the intact fruit seed on its periodic 40-column coat grid."""
    p, color = _patch(tri, rgb, 40, True, 1)
    n = _normals(p, True)
    u, v = np.indices(p.shape[:2])
    grain = np.sin(2.17 * u + 3.14 * np.sin(v * np.pi / 8)) * np.cos(
        v * np.pi / 2 + 0.8 * u
    )
    color *= (1 + 0.12 * grain)[..., None]
    return np.ascontiguousarray(_mesh(p, color, n, sun, True), "f")


class _Stamen(AdaptableDetailObject):
    # Project the half-length of an open anther in raster pixels.
    detail_profile = DetailProfile(((0, DetailLevel.FULL), (14, DetailLevel.MACRO)))


def _powder(p, n, sun, rng):
    # Embed the lower cap in the anther. Sample fixed surface indices so grains
    # travel with the flower, including when the loaded stalk bends.
    i = rng.integers(3, len(p) - 3, 440)
    j = rng.integers(0, p.shape[1], len(i))
    normal = n[i, j]
    tangent = _unit(p[i + 1, j] - p[i - 1, j])
    basis = np.stack((tangent, np.cross(normal, tangent), normal), axis=1)
    radius = rng.uniform(0.0105, 0.0125, (len(i), 1, 1))
    axes = np.vstack((np.eye(3), -np.eye(3)))
    vectors = axes @ basis
    xyz = p[i, j, None] + radius * (vectors + 0.45 * normal[:, None])
    shade = rng.uniform(0.72, 1.14, (len(i), 1)) * (
        0.52 + 0.63 * np.maximum(vectors @ sun, 0)
    )
    data = np.concatenate((xyz, shade[..., None] * [1, 0.68, 0.087]), axis=-1)
    faces = np.array([[a, b, c] for a in (0, 3) for b in (1, 4) for c in (2, 5)])
    return data[:, faces].reshape(-1, 3, 6)


def _filament_hairs(p, sun, rng):
    centre = p.mean(1)
    i = rng.integers(2, len(p) - 4, 64)
    j = rng.integers(0, p.shape[1], len(i))
    axis = _unit(centre[i + 1] - centre[i - 1])
    out = _unit(p[i, j] - centre[i])
    across = np.cross(axis, out)
    u = np.linspace(0, 1, 6)[None, :, None]
    length = rng.uniform(0.072, 0.18, (len(i), 1, 1))
    path = p[i, j, None] + length * (
        (u - 0.08) * out[:, None] + 0.52 * u**2 * axis[:, None]
    )
    angle = np.arange(5) * 2 * np.pi / 5
    ring = (
        np.cos(angle[:, None]) * axis[:, None]
        + np.sin(angle[:, None]) * across[:, None]
    )
    xyz = path[:, :, None] + 0.009 * (1 - 0.94 * u[:, :, None]) * ring[:, None]
    shade = (0.64 + 0.44 * np.maximum(ring @ sun, 0))[:, None, :, None]
    rgb = shade * ([0.39, 0.046, 0.21] + u[:, :, None] * [0.36, 0.19, 0.27])
    vertices = np.concatenate((xyz, rgb), axis=-1).reshape(len(i), -1, 6)
    return vertices[:, grid(6, 5, True)].reshape(-1, 3, 6)


def _macro_visible(triangles, eye, view, samples):
    """Test a local organ against the film gate and lens in delivery pixels."""
    points = triangles.reshape(-1, 3) - eye
    front = np.asarray(view.front)
    z = points @ front
    if z.max() <= 0:
        return False
    for axis, extent in ((view.right, view.w), (view.up, view.h)):
        offset = points @ np.asarray(axis) * view.f
        edge = 0.5 * extent * z
        if np.all(offset > edge) or np.all(offset < -edge):
            return False
    depth = float(z.mean())
    if depth <= 0:
        return False
    # Use the centre of each organ, not the whole bloom's bounding sphere.
    projection = view.f / samples
    blur = (
        0.5 * projection * view.pupil * abs(1 / view.focus - 1 / depth)
        if view.focus > 0
        else 0
    )
    context = DetailContext(0.249 * projection / depth, blur)
    return _Stamen().detail_for(context) == DetailLevel.MACRO


def bloom_surface(name, triangles, pigment, eye, sun, *, view=None, samples=1):
    """Return shaded triangle corners in mm and linear RGB, or None for other organs."""
    petal = "-lobe" in name
    if not petal and not any(
        tag in name for tag in ("-anther", "-filament", "-hair", "-style", "-stigma")
    ):
        return None

    macro = (
        not petal
        and name.startswith("bud1-")
        and view is not None
        and _macro_visible(triangles, eye, view, samples)
    )
    closed = not petal
    anther = "-anther" in name
    p, color = _patch(
        triangles, pigment, 19 if petal else 16, closed, 2 if macro and anther else 1
    )
    if "-hair" in name:
        centre = p.mean(1, keepdims=True)
        p = centre + 0.36 * (p - centre)
    n = _normals(p, closed)
    if not macro:
        n[(n * (eye - p)).sum(axis=-1) < 0] *= -1
        return _mesh(p, color, n, sun, closed, 0.28)
    rng = np.random.default_rng(713 + sum(map(ord, name)))
    extra = None
    if anther:
        # Two pollen sacs with a longitudinal furrow and granular relief.
        v = np.arange(p.shape[1]) * 2 * np.pi / p.shape[1]
        grain = rng.uniform(-1, 1, p.shape[:2])
        relief = 0.004 * grain - 0.04 * np.exp(-32 * np.cos(v) ** 2)
        p += (
            n * relief[..., None] * np.sin(np.linspace(0, np.pi, len(p)))[:, None, None]
        )
        color *= (1 + 0.18 * grain)[..., None]
        n = _normals(p, True)
        extra = _powder(p, n, sun, rng)
    elif "-stigma" in name:
        grain = rng.uniform(-1, 1, p.shape[:2])
        p += n * (0.003 * grain[..., None])
        color *= 1 + 0.12 * grain[..., None]
        n = _normals(p, True)
    elif "-filament" in name:
        extra = _filament_hairs(p, sun, rng)
        p += 0.0018 * n * np.cos(np.arange(p.shape[1]) * np.pi / 2)[:, None]
        n = _normals(p, True)
    # Wrapped diffuse and broad backscatter approximate thin tissue.
    view = _unit(eye - p)
    cosine = n @ sun
    diffuse = (
        0.35
        + 0.73 * np.maximum(0, (cosine + 0.25) / 1.25)
        + 0.24 * np.maximum(-cosine, 0)
    )
    half = _unit(view + sun)
    gloss = (0.035 if anther else 0.11) * np.maximum(0, (half * n).sum(-1)) ** 24
    data = np.concatenate((p, color * diffuse[..., None] + gloss[..., None]), axis=-1)
    mesh = data.reshape(-1, 6)[grid(*p.shape[:2], True)]
    return mesh if extra is None else np.concatenate((mesh, extra))
