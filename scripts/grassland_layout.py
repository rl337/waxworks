"""Inspect Reed Bed terrain and population without production lighting."""

import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from waxworks.environment.grassland import Grassland, field

OUT = Path("build/productions/reed-bed/world")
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
    ground = tint([190, 142, 93], 1 + detail * 0.12 - 0.34 * water)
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


def macro(g):
    stone, seed = g.landmarks()
    np.savez_compressed(OUT / "landmarks.npz", stone=stone, seed=seed)
    for span, name in [(0.09, "hollow"), (0.004, "seed")]:
        unit = span / W
        x, y = np.meshgrid((np.arange(W) - W / 2) * unit, (H / 2 - np.arange(H)) * unit)
        h = g.height(x, y)
        grain = field(x, y, 0.0003, 42) * 0.00009 + field(x, y, 0.00007, 95) * 0.00003
        dy, dx = np.gradient(h + grain, unit)
        light = np.clip(
            (1 + 0.8 * dx - 0.66 * dy) / np.sqrt(1 + dx * dx + dy * dy), 0.25, 1.45
        )
        color = np.array([133, 92, 61]) * (light * (1 + grain * 2300))[..., None]
        image = Image.fromarray(np.uint8(np.clip(color, 0, 255)))
        pen = ImageDraw.Draw(image)
        for obj, pigment in [(stone, [164, 151, 133]), (seed, [66, 36, 25])]:
            normal = np.cross(obj[:, 1] - obj[:, 0], obj[:, 2] - obj[:, 0])
            normal /= np.maximum(np.linalg.norm(normal, axis=1)[:, None], 1e-20)
            shade = 0.33 + 0.66 * np.abs(normal @ [-0.52, 0.48, 0.7])
            points = obj[:, :, :2] * [1 / unit, -1 / unit] + [W / 2, H / 2]
            for k in obj[:, :, 2].mean(1).argsort():
                pen.polygon(
                    points[k].flatten().tolist(),
                    fill=tuple(np.uint8(shade[k] * np.array(pigment))),
                )
        image.save(OUT / (name + ".jpg"), quality=96)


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
