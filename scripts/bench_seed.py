"""Render the germination close-up from the existing moving contact cages (mm)."""

import numpy as np

from waxworks.environment import meadow_macro as macro_detail
from waxworks.environment.pimpernel import coat_profile, grid, ramp, seed_frame, shoot
from waxworks.environment.pollen import DRY_RGB, RADIUS_MM
from waxworks.rendering.dielectric import DielectricMaterial
from waxworks.rendering.macro_surface import SurfaceFootprint, ThinSurface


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


def shell_layers(tri, rgb, sun, levels, view=None, samples=1, half=1):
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
    yield _testa(_mesh(p, color, n, sun, False), p, color, n, sun, view, samples, half)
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


def track_organ(view, name, points):
    """Bind a shutter pair to this sample's private view, skipping topology changes."""
    if view is not None:
        view.detail_layers = None
        view.organ_name = name
        view.macro_active = False
        other = getattr(view, "future_organs", {}).get(name)
        view.motion_pair = (
            (points, other)
            if other is not None and points.shape == other.shape
            else None
        )


def _resolved(view, footprint, pitch):
    weight = pitch.weight(footprint)
    if view is not None and weight:
        view.macro_active = True
    return weight


def seed_surfaces(
    organs, points, sun, t, distance, rotation, shift=0, *, view=None, samples=1
):
    """Use the final rigid-body transforms, including both detached halves."""
    start = 0
    for name, triangles, rgb, normals, _ in organs:
        tri = points[start : start + len(triangles)]
        start += len(triangles)
        track_organ(view, name, tri)
        if name.startswith(("coat", "cotyledon")):
            args = (name, tri, rgb, sun, t, rotation, shift, view, samples)
            amount = 0.0
            if view is not None:
                footprint = macro_detail.footprint_for(
                    tri, np.asarray(view.eye), view, samples
                )
                amount = macro_detail.SEED_GRID.weight(footprint)
            if amount in (0, 1):
                yield from _seed_part(*args, 1 + int(amount))
            else:
                # Sample the same posed parent when the lens admits another grid.
                columns = (
                    2 * (coat_profile(1)[1].shape[1] - 1)
                    if name.startswith("coat")
                    else 64
                )
                for a, b in zip(
                    _seed_part(*args, 1), _seed_part(*args, 2), strict=True
                ):
                    if len(b) == 4 * len(a):
                        parent = macro_detail.split_grid(a, columns)
                    else:
                        # Rim strips and the two pole fans refine along one axis.
                        parent = _split_edge(a, name.startswith("coat"))
                    yield parent + amount * (b - parent)
        else:
            # Preserve the other organs' deformation and shared corner normals.
            light = (normals @ rotation @ sun) / 127
            lit = rgb[:, None, :] * (0.54 + 0.56 * abs(light))[..., None]
            surface = (
                _green_surface(
                    name, tri, rgb, np.asarray(view.eye), sun, view, samples, lit
                )
                if view is not None
                else None
            )
            yield np.concatenate((tri, lit), axis=-1) if surface is None else surface


def _split_edge(mesh, rim):
    if rim:
        top, other = mesh[::2], mesh[1::2]
        a, b, c = top.transpose(1, 0, 2)
        d = other[:, 2]
        ab, dc = (a + b) / 2, (d + c) / 2
        points = [a, ab, dc, a, dc, d, ab, b, c, ab, c, dc]
    else:
        a, b, c = mesh.transpose(1, 0, 2)
        points = [a, (a + b) / 2, c, (a + b) / 2, b, c]
    return np.stack(points, axis=1).reshape(-1, 3, 6)


def _seed_part(name, tri, rgb, sun, t, rotation, shift, view, samples, levels):
    if name.startswith("coat"):
        yield from shell_layers(
            tri, rgb, sun, levels, view, samples, -1 if "-" in name else 1
        )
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
        mesh = _mesh(p, color, n, sun, True, 0.22)
        if view is not None:
            eye = np.asarray(view.eye)
            weight = _resolved(
                view,
                macro_detail.footprint_for(p, eye, view, samples),
                macro_detail.COTYLEDON,
            )
            _finish(
                mesh,
                p,
                n,
                color,
                eye,
                sun,
                _LEAF,
                0.006 * veins,
                0.85 + 0.32 * veins,
                True,
                weight,
            )
        yield mesh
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


def whole_seed(tri, rgb, sun, view=None):
    """Shade the intact fruit seed on its periodic 40-column coat grid."""
    p, color = _patch(tri, rgb, 40, True, 1)
    n = _normals(p, True)
    u, v = np.indices(p.shape[:2])
    grain = np.sin(2.17 * u + 3.14 * np.sin(v * np.pi / 8)) * np.cos(
        v * np.pi / 2 + 0.8 * u
    )
    color *= (1 + 0.12 * grain)[..., None]
    return np.ascontiguousarray(
        _testa(_mesh(p, color, n, sun, True), p, color, n, sun, view, 2), "f"
    )


def _grid_sample(field, i, j, a, b):
    """Interpolate on the same diagonal as the periodic surface triangles."""
    k = (j + 1) % field.shape[1]
    common = np.minimum(a, b)
    return (
        field[i, j] * (1 - np.maximum(a, b))[:, None]
        + field[i + 1, j] * (a - common)[:, None]
        + field[i, k] * (b - common)[:, None]
        + field[i + 1, k] * common[:, None]
    )


def _powder(p, n, sun, rng, weight, rounding, *, packed=False):
    # Embed the lower cap in the anther. Sample fixed surface indices so grains
    # travel with the flower, including when the loaded stalk bends.
    i = rng.integers(3, len(p) - 3, 320 if packed else 440)
    j = rng.integers(0, p.shape[1], len(i))
    # Stable barycentric roots avoid stacks of identical grains on grid nodes.
    a, b = rng.dirichlet([1, 1, 1], len(i))[:, :2].T

    if packed:
        # Neighbouring grains share a root cell, with independently
        # sampled barycentrics so the cluster follows the posed tibia.
        copies = rng.integers(2, 8, len(i))
        i, j, a, b = (np.repeat(v, copies) for v in (i, j, a, b))
        da, db = rng.dirichlet([1, 1, 1], len(i))[:, :2].T
        a, b = 0.35 * a + 0.65 * da, 0.35 * b + 0.65 * db
        # A thin, continuous bed beneath the loose clumps. Stratify the
        # extra roots over both triangles of each non-polar patch.
        rows, cols = np.indices((len(p) - 5, p.shape[1]))
        row = rows.ravel() + 2
        col = cols.ravel()
        da, db = rng.random((2, len(row)))
        i = np.r_[i, row]
        j = np.r_[j, col]
        a, b = np.r_[a, da], np.r_[b, db]
    roots = _grid_sample(p, i, j, a, b)
    normal = _unit(_grid_sample(n, i, j, a, b))
    tangent = _unit(p[i + 1, j] - p[i - 1, j])
    basis = np.stack((tangent, np.cross(normal, tangent), normal), axis=1)
    radius = weight * rng.uniform(*RADIUS_MM, (len(i), 1, 1))
    axes = np.vstack((np.eye(3), -np.eye(3)))
    faces = np.array([[a, b, c] for a in (0, 3) for b in (1, 4) for c in (2, 5)])
    for amount in (min(1.0, 2 * rounding), max(0.0, 2 * rounding - 1)):
        if not amount:
            break
        # Round each edge continuously as the projected contour grows.
        a, b, c = axes[faces].transpose(1, 0, 2)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        axes = np.stack([a, b, c, ab, bc, ca], axis=1).reshape(-1, 3)
        axes += amount * (_unit(axes) - axes)
        faces = (
            np.arange(len(faces))[:, None, None] * 6
            + np.array([[0, 3, 5], [3, 1, 4], [5, 4, 2], [3, 4, 5]])
        ).reshape(-1, 3)
    # Orient the long axis independently in the local tangent plane.
    angle = rng.uniform(0, 2 * np.pi, (len(i), 1))
    x, y, z = axes.T
    longitude = np.arctan2(z, y)[None, :] + angle
    groove = np.exp(-12 * np.sin(1.5 * longitude) ** 2) * (1 - x**2)
    local = axes[None, :, :] * np.array([1.09, 0.96, 0.96])
    vectors = (local @ basis) * (1 - 0.105 * groove[..., None])
    seat = 0.45
    if packed:
        seat = rng.uniform(-0.15, 0.38, (len(i), 1, 1))
        seat[-len(row) :] = rng.uniform(-0.72, -0.12, (len(row), 1, 1))
    xyz = roots[:, None] + radius * (vectors + seat * normal[:, None])
    shade = rng.uniform(0.72, 1.14, (len(i), 1)) * (
        0.52 + 0.63 * np.maximum(vectors @ sun, 0)
    )
    # Approximate contact occlusion and dry grain furrows without a world-space texture.
    shade *= (1 - 0.31 * groove) * (0.68 + 0.32 * np.clip(z + 0.3, 0, 1))
    data = np.concatenate((xyz, shade[..., None] * DRY_RGB), axis=-1)
    if 0 < amount < 1:
        cells = data.reshape(len(i), -1, 6, 6)
        corners = cells[:, :, :3]
        parent = (corners + np.roll(corners, -1, axis=2)) / 2
        cells[:, :, 3:] = parent + amount * (cells[:, :, 3:] - parent)
    return data[:, faces].reshape(-1, 3, 6)


def _filament_hairs(p, sun, rng, weight):
    centre = p.mean(1)
    i = rng.integers(2, len(p) - 4, 64)
    j = rng.integers(0, p.shape[1], len(i))
    axis = _unit(centre[i + 1] - centre[i - 1])
    out = _unit(p[i, j] - centre[i])
    across = np.cross(axis, out)
    u = np.linspace(0, 1, 6)[None, :, None]
    length = weight * rng.uniform(0.072, 0.18, (len(i), 1, 1))
    path = p[i, j, None] + length * (
        (u - 0.08) * out[:, None] + 0.52 * u**2 * axis[:, None]
    )
    angle = np.arange(5) * 2 * np.pi / 5
    ring = (
        np.cos(angle[:, None]) * axis[:, None]
        + np.sin(angle[:, None]) * across[:, None]
    )
    xyz = path[:, :, None] + weight * 0.009 * (1 - 0.94 * u[:, :, None]) * ring[:, None]
    shade = (0.64 + 0.44 * np.maximum(ring @ sun, 0))[:, None, :, None]
    rgb = shade * ([0.39, 0.046, 0.21] + u[:, :, None] * [0.36, 0.19, 0.27])
    vertices = np.concatenate((xyz, rgb), axis=-1).reshape(len(i), -1, 6)
    return vertices[:, grid(6, 5, True)].reshape(-1, 3, 6)


# Optical values are estimates. All surface evaluations use millimetres.
_PETAL = ThinSurface(DielectricMaterial(1.39, (5800, 17300, 25000)), 0.064, 0.065, 0.61)
_LEAF = ThinSurface(DielectricMaterial(1.42, (9000, 4200, 13000)), 0.16, 0.08, 0.65)
_WALL = ThinSurface(DielectricMaterial(1.44, (8500, 10500, 13500)), 0.23, 0.04, 0.61)
_COAT = ThinSurface(DielectricMaterial(1.47, (38000, 48000, 53000)), 0.11, 0.01, 0.76)


def _finish(base, p, n, color, eye, sun, material, relief, thickness, closed, weight):
    if weight <= 0:
        return base
    radiance = material.shade(p, n, color, eye, sun, relief, thickness, closed=closed)
    values = radiance.reshape(-1, 3)[grid(*p.shape[:2], closed)]
    base[..., 3:] += weight * (values - base[..., 3:])
    return base


def coat_pattern(rows, columns, half, *, bands=18, around=30):
    """Material coordinates before deformation, with a periodic split edge."""
    if half not in (-1, 0, 1) or bands < 1 or around < 2 or around % 2:
        raise ValueError("Use positive bands and paired repeats around the coat")
    # Stagger stellate tubercles. Both split lips share the same longitude.
    u = np.linspace(0, 1, rows)[:, None]
    v = np.arange(columns) / (columns - bool(half))
    if half:
        v = half * v * 0.5
    x = bands * u + 0.13 * np.sin(12 * np.pi * v)
    y = around * v + 0.45 * np.cos(np.pi * x)
    dx = x - np.round(x)
    dy = y - np.round(y)
    r = np.hypot(dx, dy) * (1 + 0.24 * np.cos(5 * np.arctan2(dy, dx)))
    hill = np.exp(-10 * r * r) * np.sin(np.pi * u)
    hilum = np.exp(-85 * (u - 0.52) ** 2 - 22 * np.sin(np.pi * v) ** 2)
    return hill, hilum


def _testa(mesh, p, color, n, sun, view, samples, half=0):
    if view is None:
        return mesh
    eye = np.asarray(view.eye)
    weight = _resolved(
        view, macro_detail.footprint_for(p, eye, view, samples), macro_detail.COAT
    )
    if not weight:
        return mesh
    hill, hilum = coat_pattern(*p.shape[:2], half)
    # Secondary striae follow the tubercle flank, including the split lips.
    u = np.linspace(0, 1, len(p))[:, None]
    v = np.arange(p.shape[1]) / (p.shape[1] - bool(half))
    if half:
        v = half * v * 0.5
    flank = hill * (1 - hill) * 4
    striae = np.cos(2 * np.pi * (54 * u + 4 * np.sin(12 * np.pi * v)))
    relief = (0.009 * hill + 0.0014 * flank * striae) * (1 - hilum)
    return _finish(
        mesh,
        p,
        n,
        color * (0.83 + 0.90 * (hill * (1 - hilum))[..., None]),
        eye,
        sun,
        _COAT,
        relief,
        1,
        not half,
        weight,
    )


def _green_surface(name, tri, rgb, eye, sun, view, samples, fallback=None):
    leaf = name.startswith(("true", "main", "tip", "lateral")) and len(tri) in (
        1536,
        6144,
    )
    sepal = "-sepal" in name
    stem = name == "root-to-tip" or name.endswith(("/stem", "-pedicel"))
    if not (leaf or sepal or stem):
        return None
    footprint = macro_detail.footprint_for(tri, eye, view, samples)
    weight = _resolved(view, footprint, macro_detail.BLADE)
    if not weight:
        return None
    cols = (49 if len(tri) == 6144 else 25) if leaf else (7 if sepal else 16)
    p, color = _patch(tri, rgb, cols, stem, 0)
    n = _normals(p, stem)
    n[((eye - p) * n).sum(-1) < 0] *= -1
    u = np.linspace(0, 1, len(p))[:, None]
    v = 2 * np.arange(cols) / (cols - int(not stem)) - 1
    if stem:
        rib = 0.5 + 0.5 * np.cos(4 * np.pi * v + u)
    else:
        d = abs(v)
        rib = np.exp(-110 * v * v) + 0 * u
        if leaf:
            branch = (u - 0.36 * d + 0.055 * d * d - 0.025 * v + 0.1) % 0.21 - 0.105
            rib += 0.52 * np.exp(-1900 * branch**2) * (1 - d**3)
    base = _mesh(p, color, n, sun, stem, 0.22)
    if fallback is not None:
        base[..., 3:] = fallback
    return _finish(
        base, p, n, color, eye, sun, _LEAF, 0.009 * rib, 1 + 0.45 * rib, stem, weight
    )


def _glands(p, n, sun, weight):
    """Tiny stalks with pigmented heads confined to the two petal margins."""
    row = np.arange(len(p) // 3, len(p) - 1, 2)
    j = np.tile([0, -1], len(row))
    i = np.repeat(row, 2)
    base = p[i, j]
    outward = _unit(base - p[i, np.where(j == 0, 1, -2)])
    tangent = _unit(p[i + 1, j] - p[i - 1, j])
    theta = 2 * np.pi * np.arange(6) / 6
    ring = tangent[:, None] * np.cos(theta[:, None]) + n[i, j, None] * np.sin(
        theta[:, None]
    )
    length = weight * (0.85 + 0.15 * np.sin(i * 3.1 + j))[:, None, None, None]
    heights = np.array([-0.006, 0.026, 0.034, 0.044, 0.052])
    radii = np.array([0.006, 0.004, 0.011, 0.010, 0])
    xyz = base[:, None, None] + length * (
        heights[:, None, None] * outward[:, None, None]
        + radii[:, None, None] * ring[:, None]
    )
    pigment = np.array(
        [
            [0.69, 0.21, 0.10],
            [0.83, 0.37, 0.18],
            [0.51, 0.018, 0.026],
            [0.65, 0.035, 0.04],
            [0.92, 0.15, 0.08],
        ]
    )
    rgb = (
        pigment[None, :, None, :]
        * (0.48 + 0.53 * np.maximum(0, ring @ sun))[:, None, :, None]
    )
    data = np.concatenate((xyz, rgb), axis=-1).reshape(len(i), -1, 6)
    return data[:, grid(5, 6, True)].reshape(-1, 3, 6)


def _petal_surface(p, n, color, eye, sun, footprint, view=None, samples=1):
    n[((eye - p) * n).sum(-1) < 0] *= -1
    mesh = _mesh(p, color, n, sun, False, 0.28)
    weight = macro_detail.PETAL.weight(footprint)
    if not weight:
        return mesh
    u = np.linspace(0, 1, len(p))[:, None]
    v = np.linspace(-1, 1, p.shape[1])
    # Longitudinal folds follow the fan as it opens. No world-space noise.
    phase = 17 * v + 1.4 * np.sin(5 * u + v) + 1.3 * u * v
    folds = np.sin(phase) + 0.32 * np.sin(2.6 * phase + u)
    veins = np.exp(-14 * np.sin(0.5 * phase) ** 2)
    # Filter the fan in material space as the petal narrows. Arc length
    # keeps the pattern stable when a wide petal folds out of projection.
    width = np.linalg.norm(np.diff(p, axis=1), axis=2).sum(1, keepdims=True)
    fan = np.clip((width - 0.12) / 1.25, 0, 1)
    fan = fan * fan * (3 - 2 * fan)
    relief = fan * (0.008 * folds + 0.005 * veins) * np.sin(np.pi * u)
    mean = color.mean(axis=1, keepdims=True)
    tint = (mean + fan[..., None] * (color - mean)) * (
        1 + fan * (0.035 * folds - 0.085 * veins)
    )[..., None]
    _finish(
        mesh,
        p,
        n,
        tint,
        eye,
        sun,
        _PETAL,
        relief,
        1.12 - 0.42 * u + 0.28 * fan * veins,
        False,
        weight,
    )
    gland = macro_detail.GLAND.weight(footprint)
    gland *= ramp(np.linalg.norm(p[-1].mean(0) - p[0].mean(0)), 1.8, 2.4)
    if gland:
        if gland < 1 and getattr(view, "rgb", None):
            # Fade covered samples at their final positions. Scaling the
            # stalk instead moves its pigmented tip during a focus pull.
            view.detail_samples = samples
            view.detail_layers = (mesh, gland)
            gland = 1
        mesh = np.concatenate((mesh, _glands(p, n, sun, gland)))
    return mesh


def capsule_surface(name, tri, col, normals, view, dry, *, wall_mm=0.23):
    """Shade lid and bowl using a shared equatorial texture and original normals."""
    if not 0.12 <= wall_mm <= 0.36:
        raise ValueError("Capsule wall thickness outside study range")
    eye, sun = np.asarray(view.eye), np.asarray(view.sun)
    diffuse = 0.49 + 0.64 * np.maximum(0, normals @ sun) + 0.12 * normals[..., 2]
    mesh = np.concatenate([tri, col[:, None, :] * diffuse[..., None]], axis=2)
    weight = _resolved(
        view, macro_detail.footprint_for(tri, eye, view, 2), macro_detail.WALL
    )
    if weight:
        p, color = _patch(tri, col, 64, True, 0)
        n = np.empty_like(p)
        n.reshape(-1, 3)[grid(*p.shape[:2], True)] = normals
        u = np.linspace(-1, 0, len(p))[:, None] + int(name.endswith("-bowl"))
        a = 2 * np.pi * np.arange(64) / 64
        seam = np.exp(-550 * u**2)
        field = np.cos(14 * a + 2 * np.sin(6 * u)) * 0.5 + np.sin(19 * a + 17 * u) * 0.5
        field *= 1 - u**2
        relief = 0.009 * field * (0.35 + 0.65 * dry) - 0.014 * seam
        _finish(
            mesh,
            p,
            n,
            color * (1 + 0.09 * field - 0.2 * seam)[..., None],
            eye,
            sun,
            _WALL,
            relief,
            (wall_mm / _WALL.thickness_mm) * (1 + 0.5 * dry - 0.32 * seam),
            True,
            weight,
        )
    return np.ascontiguousarray(mesh, "f")


def bloom_surface(
    name, triangles, pigment, eye, sun, *, view=None, samples=1, fallback=None
):
    """Return shaded triangle corners in mm and linear RGB, or None for other organs."""
    if (
        view is not None
        and "-anther" in name
        and name.startswith("bud1-")
        and getattr(view, "rgb", None)
    ):
        # Hold each grain stationary as its coverage fades. Two adjacent
        # levels suffice, even if several physical features overlap.
        from types import SimpleNamespace

        density = macro_detail.footprint_for(triangles, eye, view, samples).density
        depth = (triangles.mean((0, 1)) - eye) @ np.asarray(view.front)
        projection = (
            getattr(view, "projected_density", view.f / (samples * depth))
            if depth > 0
            else 0
        )
        bounds = (
            macro_detail.STAMEN.start / macro_detail.STAMEN.pitch,
            macro_detail.POLLEN.end / macro_detail.POLLEN.pitch,
        )
        view.detail_layers = None
        view.detail_samples = samples

        def endpoint(value, projected):
            local = SimpleNamespace(f=view.f, front=view.front)
            local.rgb = None
            local.detail_density = value
            local.projected_density = projected
            return bloom_surface(
                name, triangles, pigment, eye, sun, view=local, samples=samples
            )

        if density > bounds[0]:
            view.macro_active = True
            if density < bounds[-1]:
                # Full anther relief and pollen coverage share a transition.
                weight = SurfaceFootprint(density).weight(
                    0.022, start=0.022 * bounds[0], end=macro_detail.POLLEN.end
                )
                low = endpoint(0, 0)
                high = endpoint(bounds[-1] + 0.01, 7 / 0.022)
                view.detail_layers = (low, weight)
                return high
            rounding = SurfaceFootprint(min(projection, density)).weight(
                0.022, start=7, end=12
            )
            if rounding >= 1:
                return endpoint(density, 12 / 0.022)
            medium = endpoint(density, 7 / 0.022)
            if rounding > 0:
                view.detail_layers = (medium, rounding)
                return endpoint(density, 12 / 0.022)
            return medium
    petal = "-lobe" in name
    if not petal and not any(
        tag in name for tag in ("-anther", "-filament", "-hair", "-style", "-stigma")
    ):
        return _green_surface(
            name, triangles, pigment, eye, sun, view, samples, fallback
        )

    footprint = (
        macro_detail.footprint_for(triangles, eye, view, samples)
        if name.startswith("bud1-")
        else SurfaceFootprint(0)
    )
    strength = macro_detail.STAMEN.weight(footprint)
    macro = not petal and strength > 0
    closed = not petal
    anther = "-anther" in name
    p, color = _patch(
        triangles, pigment, 19 if petal else 16, closed, 2 if macro and anther else 1
    )
    if "-hair" in name:
        centre = p.mean(1, keepdims=True)
        p = centre + 0.36 * (p - centre)
    n = _normals(p, closed)
    if view is not None:
        view.macro_active = macro or (
            petal and macro_detail.PETAL.weight(footprint) > 0
        )
    if petal:
        return _petal_surface(p, n, color, eye, sun, footprint, view, samples)
    if not macro:
        n[(n * (eye - p)).sum(axis=-1) < 0] *= -1
        return _mesh(p, color, n, sun, closed, 0.28)
    rng = np.random.default_rng(713 + sum(map(ord, name)))
    normal = n.copy()
    normal[((eye - p) * normal).sum(-1) < 0] *= -1
    previous = None
    if strength < 1:
        if anther:
            parent = bloom_surface(name, triangles, pigment, eye, sun)
            previous = macro_detail.split_grid(parent, 32)
        else:
            previous = _mesh(p, color, normal, sun, True, 0.28)
    extra = None
    if anther:
        # The underlying sacs already carry the cleft. Add only grain relief.
        grain = rng.uniform(-1, 1, p.shape[:2])
        relief = 0.004 * grain
        p += (
            n * relief[..., None] * np.sin(np.linspace(0, np.pi, len(p)))[:, None, None]
        )
        color *= (1 + 0.18 * grain)[..., None]
        n = _normals(p, True)
        powder = macro_detail.POLLEN.weight(footprint)
        if powder:
            # Blur controls whether a grain exists. Once visible, size
            # its silhouette in delivery pixels before defocus.
            depth = (triangles.mean((0, 1)) - eye) @ np.asarray(view.front)
            projected = SurfaceFootprint(
                getattr(view, "projected_density", view.f / (samples * depth))
            )
            extra = _powder(
                p, n, sun, rng, powder, projected.weight(0.022, start=2, end=12)
            )
    elif "-stigma" in name:
        grain = rng.uniform(-1, 1, p.shape[:2])
        p += n * (0.003 * grain[..., None])
        color *= 1 + 0.12 * grain[..., None]
        n = _normals(p, True)
    elif "-filament" in name:
        extra = _filament_hairs(p, sun, rng, strength)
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
    if previous is not None:
        mesh = previous + strength * (mesh - previous)
    return mesh if extra is None else np.concatenate((mesh, extra))


def draw_surface(native, view, mesh):
    """Blend the covered samples on small, high contrast patches in linear light."""
    import ctypes as ct

    def draw(data):
        data = np.ascontiguousarray(data, "f")
        native.seed_mesh(ct.byref(view), len(data), data.ctypes.data)

    layers = getattr(view, "detail_layers", None)
    if layers is None:
        draw(mesh)
        return
    view.detail_layers = None
    base, weight = layers
    # A conservative camera-space box avoids copying the delivery frame.
    points = np.concatenate(
        [layer[..., :3].reshape(-1, 3) for layer in (mesh, base)]
    ) - np.asarray(view.eye)
    z = points @ np.asarray(view.front)
    if z.min() <= 0:
        draw(mesh)
        return

    def extent(axis, size):
        projected = (points @ np.asarray(axis)) * view.f / z
        return slice(
            max(0, int(size / 2 + projected.min()) - 2),
            max(0, min(size, int(size / 2 + projected.max()) + 3)),
        )

    region = extent(-np.asarray(view.up), view.h), extent(view.right, view.w)
    scale = getattr(view, "detail_samples", 1)
    region = tuple(
        slice(r.start // scale * scale, (r.stop + scale - 1) // scale * scale)
        for r in region
    )
    if any(r.start >= r.stop for r in region):
        return

    def buffer(address, channels):
        array = (ct.c_float * (view.h * view.w * channels)).from_address(address)
        return np.ctypeslib.as_array(array).reshape(view.h, view.w, channels)[region]

    rgb = buffer(view.rgb, 3)
    depth = buffer(view.depth, 1)
    background, far = rgb.copy(), depth.copy()
    draw(base)
    low, near = rgb.copy(), depth.copy()
    rgb[:], depth[:] = background, far
    draw(mesh)
    rgb[:] = low + weight * (rgb - low)
    if getattr(view, "pupil", 0) > 0:
        from reed_lens import resolve_depth

        size = depth.shape[1] // scale, depth.shape[0] // scale

        def resolve(a):
            return resolve_depth(a[..., 0], size) if scale == 2 else a[..., 0].copy()

        if not hasattr(view, "lens_layers"):
            view.lens_layers = []
        low_z, high_z = resolve(near), resolve(depth)
        # Distribute shadow coverage over delivery pixels. Keep both depth
        # fields for the lens, which blends the two blurred exposures.
        y, x = np.ogrid[region]
        noise = (
            52.982 * ((0.06711056 * (x // scale) + 0.00583715 * (y // scale)) % 1)
        ) % 1
        depth[:] = np.where(noise[..., None] < weight, depth, near)
        view.lens_layers.append(
            (
                tuple(slice(r.start // scale, r.stop // scale) for r in region),
                low_z,
                high_z,
                resolve(depth),
                weight,
            )
        )
