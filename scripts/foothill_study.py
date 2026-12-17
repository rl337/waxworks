"""LIVE-08. Matched perspective colour keys for the Reed Bed landscape."""


import numpy as np
from PIL import Image, ImageDraw

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

W, H = 1600, 900
OUT = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/foothills")
Y, X = np.mgrid[:H, :W].astype("f")
X /= W
Y /= H


def noise(seed, scale, stretch=1):
    rng = np.random.default_rng(seed)
    result = np.zeros_like(X)
    for i in range(7):
        a = rng.normal(size=(int(scale * stretch) + 2, int(scale) + 2)).astype("f")
        result += (
            np.asarray(Image.fromarray(a).resize((W, H), Image.Resampling.BICUBIC))
            * 0.61**i
        )
        scale *= 2
    return result


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def fissures():
    # Distorted Voronoi boundaries on a horizontal plane in perspective.
    rng = np.random.default_rng(42)
    d = np.maximum(Y - 0.43, 0.08)
    x = (X - 0.5) * 6 / d + 0.055 * noise(21, 15)
    z = 3 / d + 0.048 * noise(28, 19)
    u, v = np.floor(x).astype(int), np.floor(z).astype(int)
    sites = rng.uniform(0.08, 0.92, (128, 128, 2))
    first = second = np.full_like(d, 100)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b = sites[(u + i) % 128, (v + j) % 128].transpose(2, 0, 1)
            dist = np.hypot(x - u - i - a, z - v - j - b)
            second = np.minimum(second, np.maximum(first, dist))
            first = np.minimum(first, dist)
    return (second - first) * np.clip(d * 4, 0, 1)


def ridge_profile(i):
    x = X[0]
    ridge = np.interp(
        x,
        [0, 0.13, 0.24, 0.36, 0.49, 0.66, 0.78, 0.86, 1],
        [
            [0.33, 0.31, 0.35, 0.39, 0.41, 0.37, 0.32, 0.30, 0.27],
            [0.36, 0.37, 0.40, 0.425, 0.445, 0.40, 0.39, 0.35, 0.33],
            [0.39, 0.42, 0.444, 0.455, 0.48, 0.45, 0.41, 0.407, 0.378],
        ][i],
    )
    ridge += noise(50 + i, 12, 0)[0] * 0.005
    return ridge


def draw_key(stage, cracks, clouds, field):
    storm = stage == 0
    green = stage == 1
    rng = np.random.default_rng(98)
    sky = mix(
        [37, 50, 65] if storm else [63, 123, 162] if green else [101, 138, 158],
        [252, 208, 150] if storm else [255, 239, 197],
        Y * 2.15,
    )
    density = clouds * 0.21 + (0.39 - Y) * 2.5 + (0.65 if storm else -0.35)
    light = np.clip(0.45 - clouds * 0.15 + Y * 0.6, 0, 1)
    cloud = mix(
        [25, 34, 49] if storm else [152, 169, 174],
        [151, 147, 138] if storm else [255, 249, 231],
        light,
    )
    rgb = mix(sky, cloud, density * 2)
    grains = rng.normal(size=X.shape)
    for i in range(3):
        ridge = ridge_profile(i)
        slope = Y - ridge
        shade = field * 5 + noise(i, 11, 1.8) * 6 + 3 * grains
        base = ([122, 129, 130], [94, 106, 111], [72, 84, 79])[i]
        hill = (
            np.array(base)
            + shade[..., None]
            + np.array([6, 21, -9] if green else [17, 4, -6]) * i
        )
        rgb = np.where((slope > 0)[..., None], hill, rgb)
    edge = 0.498 + 0.016 * np.sin(X * 5) + field * 0.002
    dist = np.clip((Y - edge) * 2, 0, 1)
    ground = mix(
        [133, 124, 97] if not green else [126, 141, 75],
        [150, 103, 71] if not green else [83, 82, 42],
        dist,
    )
    grit = rng.normal(size=X.shape) * 9
    ground += (field * 10 + grit * (0.23 + dist) + noise(8, 7, 2) * 6)[..., None]
    ground *= 1 - (0.68 * np.exp(-cracks * 55) * np.minimum(1, dist * 2.6))[..., None]
    ground += (18 * np.exp(-(((cracks - 0.045) / 0.025) ** 2)) * dist)[..., None]
    rgb = np.where((Y > edge)[..., None], ground, rgb)
    im = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
    pen = ImageDraw.Draw(im)
    # Distant oak groups leave a central opening into the creek drainage.
    for _ in range(190):
        x = rng.integers(W)
        y = int((0.494 + 0.014 * np.sin(x / W * 5)) * H + rng.normal() * 6)
        size = (0.4 + abs(x / W - 0.43) * 3) * rng.random() ** 3 * 17 + 1
        if 0.27 < x / W < 0.58:
            size *= 0.34
        pen.line((x, y, x, y - size), fill=(56, 50, 39), width=max(1, int(size / 7)))
        for _ in range(18):
            a = x + rng.normal() * size * 0.46
            b = y - size + rng.normal() * size * 0.18
            r = size * rng.uniform(0.16, 0.44)
            pen.ellipse(
                (a - r, b - r * 0.8, a + r, b + r * 0.8),
                fill=(56, 65, 43) if green else (66, 63, 48),
            )
    for i in range(1300):
        x = rng.integers(W)
        f = rng.random() ** 2
        y = int((0.522 + f * 0.48) * H)
        r = (0.4 + f**2 * 6) * rng.uniform(0.4, 1.5)
        if i == 1299:
            x, y, r = 985, 718, 29
        pen.ellipse((x - r, y - r * 0.45, x + 1.4 * r, y + 0.22 * r), fill=(65, 46, 34))
        pen.ellipse((x - r, y - 0.93 * r, x + r, y), fill=(92, 78, 64))
        pen.ellipse(
            (x - 0.88 * r, y - 0.94 * r, x + 0.58 * r, y - 0.44 * r),
            fill=(151, 130, 103),
        )
    if stage:
        for y in range(455, H + 30):
            f = max(0, (y - 450) / 450)
            for x in rng.integers(W, size=int(330 / (1 + f * 8))):
                if y < edge[0, x] * H:
                    continue
                m = field[min(y, H - 1), x]
                gap = ((x - 985) / 105) ** 2 + ((y - 743) / 65) ** 2 < 1 + 0.38 * m
                if (
                    gap
                    or m < -0.98 + 0.46 * np.sin(x * 0.017 + y * 0.04)
                    or rng.random() < 0.24
                ):
                    continue
                h = (2 + f**1.6 * 71) * rng.uniform(0.35, 1.25)
                c = rng.uniform(0.49, 1.02) * np.clip(1 + 0.13 * m, 0.75, 1.22)
                base = np.array([105, 133, 48] if green else [205, 155, 79])
                for j in range(4):
                    tip = x + rng.normal() * 0.31 * h
                    top = y - h * rng.uniform(0.38, 1)
                    pen.line(
                        (x, y, tip, top),
                        tuple((base * c * rng.uniform(0.67, 1.2)).astype(int)),
                        1 + int(f * 1.2),
                    )
                    if j == 0 and rng.random() < 0.30 + 0.14 * np.sin(
                        x * 0.022 + y * 0.007
                    ):
                        red = rng.random() < 0.47
                        color = (
                            ((243, 67, 28) if red else (250, 249, 218))
                            if green
                            else (155, 108, 48)
                        )
                        r = h * (0.105 if red else 0.055)
                        pen.ellipse(
                            (tip - r, top - r * 0.6, tip + r, top + r * 0.6), fill=color
                        )
                        if r > 2:
                            pen.point((tip, top), (252, 193, 57))
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cracks = fissures()
    clouds = noise(70, 4, 1.6)
    field = noise(19, 21, 1.8)
    strip = Image.new("RGB", (800, 1350))
    for i, name in enumerate(("storm", "bloom", "dry")):
        im = draw_key(i, cracks, clouds, field)
        im.save(OUT / f"{name}.jpg", quality=95)
        strip.paste(im.resize((800, 450)), (0, i * 450))
    strip.save(OUT / "seasons.jpg", quality=94)


if __name__ == "__main__":
    main()
