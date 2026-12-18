"""Inspect Reed Bed terrain and population without production lighting."""

import json
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw

from waxworks.environment.dry_soil import dust, weathered_coat
from waxworks.environment.grassland import Grassland, field
from waxworks.environment.pimpernel import coat, coat_profile, grid
from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

OUT = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/world")
W, H = 960, 540
F = 610
CX, CY, CZ = 0, -3, 1.2
HORIZON = 210


def view(g):
    # Sample the height field in perspective, keeping the closest crossing.
    u = (np.arange(W) - W / 2) / F
    d = np.geomspace(1.9, 4200, 1450)[:, None]
    z = g.height(d * u, CY + d)
    v = HORIZON + F * (CZ - z) / d
    silhouette = np.minimum.accumulate(v, axis=0)
    rows = np.arange(H)
    depth = np.array(
        [np.interp(-rows, -s, d[:, 0], left=1.9, right=0) for s in silhouette.T]
    ).T
    x, y = depth * u, CY + depth
    h = g.height(x, y)
    step = np.maximum(0.001, depth / F)
    dx = (g.height(x + step, y) - h) / step
    dy = (g.height(x, y + step) - h) / step
    water, cover = g.habitat(x, y)
    return depth, x, y, dx, dy, water, cover


def inspect(g, samples, sites, stage):
    d, x, y, dx, dy, water, cover = samples
    rng = np.random.default_rng(75)
    fine = rng.normal(size=d.shape)
    detail = field(x, y, 0.055, 33) + 0.45 * fine
    slope = np.clip(
        (0.74 - 0.55 * dx + 0.48 * dy) / np.sqrt(1 + dx * dx + dy * dy), 0.22, 1
    )

    def mix(a, b, w):
        return a + (np.asarray(b) - a) * np.clip(w, 0, 1)[..., None]

    def tint(c, t):
        return np.asarray(c) * t[..., None]

    sky = mix(
        np.array([95, 144, 180]), [255, 226, 183], np.linspace(0.05, 1.22, H)[:, None]
    )
    ground = (
        dust(x, y, np.maximum(0.001, d / F), g.seed).albedo ** (1 / 2.2)
        * 255
        * (1 + 0.06 * detail - 0.27 * water)[..., None]
    )
    density = cover * (0.81 + 0.22 * field(x, y, 0.55, 32) + 0.11 * detail)
    grass = tint(
        [[189, 147, 89], [124, 160, 59], [117, 141, 47], [209, 167, 85]][stage],
        1 + 0.13 * detail + 0.21 * water,
    )
    rgb = mix(ground, grass, density * [0.32, 0.92, 1, 0.94][stage])
    if stage == 2:
        flecks = rng.random(d.shape)
        rgb = mix(rgb, np.array([253, 242, 205]), density * (flecks < 0.052) * 0.81)
        rgb = mix(rgb, np.array([230, 64, 25]), density * (flecks > 0.977) * 0.84)
    rgb = mix(rgb, np.array([113, 99, 83]), np.clip(d / 750, 0, 1) * 0.85)
    rgb *= (0.36 + 0.89 * slope)[..., None]
    rgb = mix(rgb, np.array([227, 209, 194]), 1 - np.exp(-d / 2050))
    rgb = np.where((d == 0)[..., None], sky, rgb)
    image = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))
    pen = ImageDraw.Draw(image)
    for site in sites:
        a, b, c = site.xyz
        depth = b - CY
        if depth <= 0 or rng.random() > (7.9 - depth) / 4.4:
            continue
        k = F / depth
        i, j = round(W / 2 + k * a), round(HORIZON + k * (CZ - c))
        if not (0 <= i < W and 0 <= j < H):
            continue
        if d[j, i] < depth * 0.94:
            continue
        flower = site.species in ("draba", "pimpernel")
        old = stage == 0
        if old and site.heading > 1:
            continue
        height = (0.016 if old else [0.02, 0.023, 0.036, 0.029][stage]) * site.scale * k
        if stage == 1:
            height *= min(1, site.age(7) / 5)
        color = np.array(
            [[142, 100, 58], [94, 130, 35], [92, 111, 27], [192, 147, 64]][stage]
        )
        for n in range(3):
            vx = np.cos(site.heading + n * 2.4)
            col = tuple(np.uint8(color * (0.92 + 0.37 * vx)))
            pen.line(
                (i, j, i + vx * height * 0.52, j - height * (0.84 + 0.23 * vx)),
                fill=col,
            )
        if flower and stage >= 2:
            tip = j - height * 2
            pen.line((i, j, i + 1, tip), fill=col)
            if stage == 2 and site.heading < 4:
                r = max(0.45, k * (0.002 if site.species == "draba" else 0.004))
                pen.ellipse(
                    (i + 1 - r, tip - r, i + 1 + r, tip + r),
                    fill="#fff9dc" if site.species == "draba" else "#e94a1c",
                )
    sx, sy, _, _ = g.stone
    px = W / 2 + sx * F / (sy - CY)
    py = HORIZON + (CZ - g.height(sx, sy)) * F / (sy - CY)
    pen.ellipse((px - 3, py - 1, px + 3, py + 1), fill="#938373")
    return image


def raster(height, triangles, pitch, attributes=None, target=None):
    """Top-down depth test against the actual worn stone and coat."""
    mask = np.zeros(height.shape, bool)
    for index, tri in enumerate(triangles):
        u, v, z = tri.T
        u, v = u / pitch + height.shape[1] / 2, height.shape[0] / 2 - v / pitch
        x0, x1 = max(0, int(u.min())), min(height.shape[1], int(u.max()) + 1)
        y0, y1 = max(0, int(v.min())), min(height.shape[0], int(v.max()) + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        a, b = u[:2] - u[2]
        c, d = v[:2] - v[2]
        det = a * d - b * c
        if abs(det) < 1e-10:
            continue
        j, i = np.ogrid[y0:y1, x0:x1]
        r = (d * (i - u[2]) - b * (j - v[2])) / det
        s = (a * (j - v[2]) - c * (i - u[2])) / det
        depth = r * z[0] + s * z[1] + (1 - r - s) * z[2]
        patch = height[y0:y1, x0:x1]
        visible = (r >= 0) & (s >= 0) & (r + s <= 1) & (depth > patch)
        if attributes is not None and visible.any():
            weights = np.stack(
                (r[visible], s[visible], 1 - r[visible] - s[visible]), axis=1
            )
            target[y0:y1, x0:x1][visible] = weights @ attributes[index]
        patch[visible] = depth[visible]
        mask[y0:y1, x0:x1] |= visible
    return mask


def shade(height, albedo, roughness, pitch, side, margin):
    # Sweep the sunward horizon along sheared scanlines including off-frame relief.
    south, east = np.gradient(height, pitch)
    cosine = np.clip(
        (0.78 - 0.84 * side * east - 0.48 * south)
        / np.sqrt((1 + east**2 + south**2) * 1.5444),
        0,
        1,
    )
    rows, cols = margin.shape
    j, i = np.ogrid[:rows, :cols]
    shift = np.rint(i * 0.57 * side).astype(int)
    axis = (j - shift) % rows
    ray = margin[axis, i] - side * i * pitch * 0.91
    peak = np.maximum.accumulate(ray[:, ::-side], axis=1)[:, ::-side]
    obstruction = (peak - ray)[(j + shift) % rows, i]
    pad = (cols - W) // 2
    shadow = np.clip(obstruction[pad : pad + H, pad : pad + W] / (pitch * 2), 0, 1)
    cavity = np.zeros_like(height)
    for step in (1, 2, 3, 5, 8, 12, 18, 27, 40, 60, 90, 135, 202, 303):
        for sign in (-1, 1):
            dx = sign * side * step
            dy = -sign * round(0.57 * step)
            shifted = margin[pad + dy : pad + dy + H, pad + dx : pad + dx + W]
            cavity += np.clip((shifted - height) / (step * pitch), 0, 1) / 28
    irradiance = 0.32 * np.exp(-3 * cavity) + 1.14 * cosine * (1 - shadow) * (
        1 - 0.15 * roughness
    )
    return Image.fromarray(
        np.uint8(255 * np.clip(albedo * irradiance[..., None], 0, 1) ** (1 / 2.2))
    )


def coat_attributes(seed, patch):
    attrs = []
    for sign in (-1, 1):
        rest = coat(0, sign)[1] * 0.001
        colors = coat_profile(sign)[-1]
        pigment = colors.reshape(-1, 3)[grid(*colors.shape[:2], False)]
        attrs.append(np.concatenate((rest, pigment), axis=-1))
    x0, y0, z0 = seed.transpose(2, 0, 1)
    gap = z0 - patch.sample(x0, y0)[0]
    attrs = np.concatenate((np.concatenate(attrs), gap[..., None]), axis=-1)
    return attrs


def macro(g):
    patch = g.crevice()
    stone, seed = g.landmarks(patch)
    np.savez_compressed(
        OUT / "crevice.npz", vertices=patch.vertices, faces=patch.faces, clay=patch.clay
    )
    attrs = coat_attributes(seed, patch)
    np.savez_compressed(
        OUT / "landmarks.npz", stone=stone, seed=seed, coat_attributes=attrs
    )
    for span, name in [(0.09, "hollow"), (0.018, "grit"), (0.004, "seed")]:
        pitch = span / W
        x, y = np.meshgrid(
            (np.arange(W) - W / 2) * pitch, (H / 2 - np.arange(H)) * pitch
        )
        height, clay = patch.sample(x, y)
        surface = dust(x, y, pitch, g.seed).with_clay(clay)
        if name == "grit":
            Image.fromarray(np.uint8(255 * clay)).save(OUT / "clay.png")
        rock = raster(height, stone, pitch)
        samples = np.empty((*height.shape, 7))
        shell = raster(height, seed, pitch, attrs, samples)
        values = samples[shell]
        testa = weathered_coat(
            values[:, :3], values[:, 3:6], values[:, 6], pitch, g.seed
        )
        pigment = surface.albedo.copy()
        pigment[rock] = [0.31, 0.268, 0.211] * (0.55 + 1.15 * surface.albedo[rock, :1])
        pigment[shell] = testa.albedo
        roughness = surface.roughness.copy()
        roughness[shell] = testa.roughness
        height[shell] += testa.height
        height += surface.height * np.where(rock, 0.14, np.where(shell, 0, 1))
        pad = 560
        margin = np.pad(height, pad, mode="edge")
        if span < 0.09:
            for start in range(0, len(margin), 80):
                j, i = np.ogrid[start : min(start + 80, len(margin)), : margin.shape[1]]
                margin[start : start + 80] = patch.sample(
                    (i - pad - W / 2) * pitch, (pad + H / 2 - j) * pitch
                )[0]
            margin[pad : pad + H, pad : pad + W] = height
        for side in (-1, 1):
            image = shade(height, pigment, roughness, pitch, side, margin)
            image.save(
                OUT / (name + ("" if side < 0 else "-reverse") + ".jpg"), quality=96
            )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    g = Grassland()
    sites = sorted(
        (s for i in range(-5, 5) for j in range(-1, 5) for s in g.plants(i, j)),
        key=lambda s: -s.xyz[1],
    )
    info = dict(
        count=len(sites),
        species=Counter(s.species for s in sites),
        bounds_m=[-5, -1, 5, 5],
        seed=g.seed,
    )
    print(info, flush=True)
    (OUT / "counts.json").write_text(json.dumps(info, indent=2))
    macro(g)
    samples = view(g)
    sheet = Image.new("RGB", (W, H))
    for n, name in enumerate(("dry", "week", "bloom", "straw")):
        image = inspect(g, samples, sites, n)
        image.save(OUT / (name + ".jpg"), quality=95)
        sheet.paste(image.resize((W // 2, H // 2)), (n % 2 * W // 2, n // 2 * H // 2))
    sheet.crop((0, 0, W, H)).save(OUT / "seasons.jpg", quality=95)


if __name__ == "__main__":
    main()
