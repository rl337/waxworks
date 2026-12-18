"""Reed Bed foreground transition using the opening storm and seated seed."""

import ctypes as ct
import subprocess
from dataclasses import asdict
from pathlib import Path

import numpy as np
from storm_study import RainHistory

from waxworks.environment.storm import StormOpening
from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

OUT = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/bench")


def foreground_rain():
    """Nearest centre column of the existing painted storm bench."""
    OUT.mkdir(parents=True, exist_ok=True)
    lib = OUT / "rain.so"
    subprocess.run(
        [
            "clang",
            "-O3",
            "-ffast-math",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("storm_volume.c")),
            "-o",
            str(lib),
            "-lm",
        ],
        check=True,
    )
    native = ct.CDLL(str(lib.resolve()))
    native.field_size.restype = ct.c_size_t
    grid = np.empty(native.field_size(), "f")
    opening = StormOpening()
    values = asdict(opening.initial)
    lut = np.random.default_rng(values.pop("seed")).uniform(-1, 1, 128**3).astype("f")
    block = (ct.c_float * len(values))(*values.values())
    history = RainHistory(native, lut, block, opening, 1, 324)
    return np.array([history.sample(i, grid)[-1, 0] for i in range(912)])


def layers():
    from grassland_layout import coat_attributes, raster

    from waxworks.environment.dry_soil import dust, weathered_coat
    from waxworks.environment.grassland import Grassland
    from waxworks.environment.seed_bed import DUST_RGB, GrainBed, mineral_pigment

    g = Grassland()
    patch = g.crevice()
    _, seed = g.landmarks(patch)
    x0, y0, z0 = seed.reshape(-1, 3).T
    k = np.argmin(z0 - patch.sample(x0, y0)[0])
    bed = GrainBed.scatter(patch, anchor=(x0[k], y0[k]))
    print(len(bed.centers), "grains", flush=True)
    np.savez_compressed(OUT / "grains.npz", **asdict(bed))
    pitch = 0.018 / 1920
    x, y = np.meshgrid((np.arange(1920) - 960) * pitch, (540 - np.arange(1080)) * pitch)
    h, clay = patch.sample(x, y)
    material = dust(x, y, pitch, g.seed).with_clay(clay)
    h += material.height
    rgb = material.albedo.copy()
    damp = (rgb / DUST_RGB) ** 2
    damp = np.array(damp) * (1 - clay[..., None]) + rgb * 0.39 * clay[..., None]
    from soil_rounding import rounded

    smooth, _ = rounded(bed.vertices[:, bed.faces], 1)
    triangles = smooth.reshape(-1, 3, 3)
    colors = np.repeat(np.hstack((bed.albedo, bed.damp)), smooth.shape[1], axis=0)
    pair = np.concatenate((rgb, damp), axis=-1)
    grain = raster(
        h,
        triangles,
        pitch,
        np.broadcast_to(colors[:, None, :], (len(colors), 3, 6)),
        pair,
    )
    rgb, damp = pair[:, :, :3], pair[:, :, 3:]
    # Powder softens dry clods and is removed when the original damp colours return.
    variation = material.albedo[grain] / mineral_pigment(np.array(0.0))
    rgb[grain] *= np.clip(0.56 + 0.44 * variation, 0.65, 1.38)
    h[grain] += material.height[grain] * 0.13
    # The underside is the upper envelope after reversing Z.
    underside = np.full_like(h, -np.inf)
    reflected = seed * [1, 1, -1]
    footprint = raster(underside, reflected, pitch)
    gap = -underside - h
    support = np.unravel_index(np.argmin(gap), gap.shape)
    lift = -gap[support]
    seed[:, :, 2] += lift
    print(
        "support",
        grain[support],
        "lift um",
        lift * 1e6,
        "underlying grain pixels",
        np.sum(grain & footprint),
        flush=True,
    )
    if not grain[support]:
        raise RuntimeError("The seed landed on continuous terrain")
    np.savez_compressed(
        OUT / "seat.npz",
        seed=seed,
        footprint=footprint,
        grain=grain,
        support=support,
        clearance=gap[footprint] + lift,
    )
    from PIL import Image, ImageDraw

    dy, dx = np.gradient(h, pitch)
    light = np.clip((0.81 + 0.51 * dx - 0.3 * dy) / np.sqrt(1 + dx**2 + dy**2), 0, 1)
    proof = rgb * (0.22 + light)[..., None]
    boundary = footprint & ~np.logical_and.reduce(
        [np.roll(footprint, k, axis=a) for k in [-1, 1] for a in [0, 1]]
    )
    proof[boundary] = [1, 0.92, 0.63]
    detail = Image.fromarray(
        np.uint8(255 * np.clip(proof[420:660, 720:1200], 0, 1) ** (1 / 2.2))
    ).resize((960, 480))
    row, col = support
    cx, cy = (col - 720) * 2 + 1, (row - 420) * 2 + 1
    ImageDraw.Draw(detail).ellipse(
        (cx - 9, cy - 9, cx + 9, cy + 9), outline="#7cf5ee", width=2
    )
    detail.save(OUT / "under.png")
    attrs = np.empty((*h.shape, 7))
    mask = raster(h, seed, pitch, coat_attributes(seed, patch), attrs)
    v = attrs[mask]
    testa = weathered_coat(v[:, :3], v[:, 3:6], v[:, 6], pitch, g.seed)
    rgb[mask] = testa.albedo
    h[mask] += testa.height
    washed = damp.copy()
    washed[mask] = v[:, 3:6] * [1.48, 1.78, 1.35] * 0.39
    np.savez(
        OUT / "surface.npz",
        surface=np.dstack((h, rgb, washed, clay, grain, mask)).astype("f"),
    )


def preview():
    import imageio_ffmpeg as ff
    from PIL import Image

    from waxworks.environment.seed_bed import grain_finish, mesh_weight, moisture

    rain = foreground_rain()
    data = np.load(OUT / "surface.npz")["surface"]

    # Bake unlit attributes from the same grain surfaces for the distant view.
    def resize(a, width):
        return np.stack(
            [
                np.asarray(
                    Image.fromarray(c).resize(
                        (width, width * 9 // 16), Image.Resampling.BILINEAR
                    )
                )
                for c in a.transpose(2, 0, 1)
            ],
            axis=2,
        )

    # Trace the shadow on the entire patch before cropping for the lens.
    h = data[:, :, 0]
    ridge = h.copy()
    for i in range(1, h.shape[1]):
        offset = round(0.59 * i) - round(0.59 * (i - 1))
        ridge[offset:, i] = np.maximum(
            h[offset:, i], ridge[: len(h) - offset, i - 1] - 1.59 * 0.018 / 1920
        )
    data[:, :, 8] = np.clip((ridge - h) / 0.00004, 0, 1)
    coarse = resize(data, 640)
    j, i = np.mgrid[:360, :640].astype("f")

    def frame(t, span):
        pitch = span / 640

        def sample(atlas):
            w = atlas.shape[1]
            box = np.array([-0.5, -0.28125, 0.5, 0.28125]) * span / 0.018 * w + [
                w / 2,
                w * 9 / 32,
                w / 2,
                w * 9 / 32,
            ]
            box = np.maximum(0, box)
            return np.stack(
                [
                    np.asarray(
                        Image.fromarray(c).resize(
                            (640, 360), Image.Resampling.BILINEAR, box=tuple(box)
                        )
                    )
                    for c in atlas.transpose(2, 0, 1)
                ],
                axis=2,
            )

        weight = mesh_weight(pitch)
        p = sample(coarse) if weight == 0 else sample(data)
        if 0 < weight < 1:
            p = weight * p + (1 - weight) * sample(coarse)
        h = p[:, :, 0]
        dose = rain[min(len(rain) - 1, round(t * 24))]
        wet, wash = moisture(dose, p[:, :, 7], h + 0.013)
        # Fully saturated grains recover the original damp simulation palette.
        blend = np.minimum(1, wet / 0.95) * (1 - p[:, :, 9]) + wash * p[:, :, 9]
        pigment = grain_finish(p[:, :, 1:4], p[:, :, 4:7], blend)
        dy, dx = np.gradient(h, pitch)
        inv = 1 / np.sqrt(1 + dx * dx + dy * dy)
        direct = np.clip((0.81 + 0.51 * dx - 0.3 * dy) * inv, 0, 1)
        shadow = p[:, :, 8]
        shine = np.clip((0.946 + 0.27 * dx - 0.16 * dy) * inv, 0, 1) ** 38
        color = (
            pigment * (0.27 + direct * (1 - shadow))[..., None]
            + (wet * shine * (1 - shadow) * 0.22)[..., None]
        )
        # A receding meniscus restricted to the low channel.
        level = -0.01494 + 0.00145 * (1 - np.exp(-dose * 0.75)) * np.exp(
            -max(t - 33, 0) / 3.4
        )
        depth = np.maximum(0, level - h)
        pool = (1 - np.exp(-depth / 0.000095)) * wet
        x, y = (i - 320) * pitch, (j - 180) * pitch
        rate = np.clip(
            (dose - rain[max(0, min(len(rain) - 1, round(t * 24)) - 1)]) * 30, 0, 1
        )
        wave = np.zeros_like(h)
        # Short-lived ring normals in the low channel while the bench is raining.
        for k in range(int(t * 4) - 2, int(t * 4) + 1):
            if k * 6 >= len(rain) or rain[k * 6] <= rain[k * 6 - 1]:
                continue
            age = t - k / 4
            r = np.hypot(x - 0.00052 * np.sin(k * 3), y - 0.0031 * np.cos(7.7 * k))
            wave += np.sin(13500 * (r - 0.005 * age)) * np.exp(
                -(((r - 0.005 * age) / 0.00066) ** 2) - 4 * age
            )
        meniscus = np.exp(-depth / 0.00022)
        reflect = (
            0.12
            + 0.17 * meniscus
            + 0.11 * wave
            + 0.018 * rate * np.sin(4550 * x + 3160 * y + t * 14)
        )
        sky = np.array([0.25, 0.32, 0.39], dtype="f")
        color += (sky - color) * (pool * reflect * (1 - 0.69 * shadow))[..., None]
        color += (pool * meniscus * shine * 0.55)[..., None]
        return Image.fromarray(np.uint8(255 * np.clip(color, 0, 1) ** (1 / 2.2)))

    for t in [24, 28, 32, 38]:
        frame(t, 0.006).save(OUT / f"contact-{t}.jpg", quality=96)
    path = OUT / "descent.mp4"
    writer = ff.write_frames(
        str(path), (640, 360), fps=24, quality=9, macro_block_size=1
    )
    writer.send(None)
    try:
        for i in range(336):
            u = np.clip((i / 24 - 1) / 10, 0, 1)
            span = 0.018 * (0.005 / 0.018) ** (u * u * (3 - 2 * u))
            writer.send(frame(24 + i / 24, span).tobytes())
    finally:
        writer.close()
    assert ff.count_frames_and_secs(str(path))[0] == 336


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    layers()
    preview()
