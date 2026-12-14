"""Compare two assumed worker masses on a single low pimpernel blossom."""

import imageio_ffmpeg as ff
import numpy as np
from bumblebee_study import render
from PIL import Image, ImageDraw, ImageFont
from soil_macro import soil
from soil_rounding import rounded

from waxworks.environment.bumblebee import Part, tube
from waxworks.environment.flower_load import DURATION, FlowerLoad
from waxworks.environment.pimpernel import surface
from waxworks.environment.pimpernel_growth import pose as plant
from waxworks.production.checkpoints import atomic_json


def bed():
    """Damp soil with a level contact zone under the moving blossom."""
    rng = np.random.default_rng(955)
    _, offsets, colors = soil(np.zeros(0))
    ids = rng.integers(0, 4000, 3800)
    clods, n = rounded(offsets[ids, :20], 1)
    xy = rng.uniform([-27, -14], [27, 99], (len(ids), 2))
    clods *= rng.uniform(1.1, 3.4, (len(ids), 1, 1, 1))
    xy[:1800, 1] = rng.uniform(-10, 16, 1800)
    xy[1800:, 0] = (
        rng.uniform(-1, 1, len(ids) - 1800) * (27 + 0.38 * np.maximum(xy[1800:, 1], 0))
        - 0.18 * xy[1800:, 1]
    )
    clods *= 1 + np.clip(xy[:, 1] / 41, 0, 1)[:, None, None, None] * 1.33
    dist = np.linalg.norm(xy / np.array([14, 6]), axis=1)
    top = np.clip((dist - 1) * 2, 0, 1) * rng.uniform(0.2, 1.75, len(ids))
    top += np.clip((xy[:, 1] - 22) / 25, 0, 1) * rng.uniform(0, 5, len(ids))
    clods += np.column_stack((xy, top - clods[:, :, :, 2].max((1, 2))))[
        :, None, None, :
    ]
    yield Part(
        "clods",
        clods.reshape(-1, 3, 3) * 0.001,
        np.repeat(colors.reshape(-1, 44, 3)[ids, 0] * 0.76, clods.shape[1], axis=0),
        n.reshape(-1, 3, 3),
        "ground",
    )
    x, y = np.meshgrid(np.linspace(-126, 126, 271), np.linspace(-30, 220, 270))
    z = -0.28 * rng.random(x.shape)
    tone = rng.uniform(0.46, 1.39, (*x.shape, 1)) * [0.079, 0.037, 0.017]
    _, faces, rgb, n, _ = surface("soil", 0.001 * np.stack([x, y, z], axis=2), tone)
    yield Part("soil", faces, rgb, n, "ground")
    # A low flowering node on the same spreading pimpernel.
    yield tube(
        "runner",
        np.array([[-28, 1, 0.44], [-19, 0.5, 0.47], [-13, 0, 0.41], [-9.7, 0, 0.22]])
        * 0.001,
        [0.00049, 0.00048, 0.00039, 0.00026],
        [0.08, 0.14, 0.017],
    )
    for name, points, rgb, n, _ in plant(23.9):
        if name in ("true-1", "true1"):
            anchor = points[0, 0]
            xyz = (points - anchor) * [1.43, 1.43, 0.95] + [-10.1, 0, 0.35]
            yield Part(name, xyz * 0.001, rgb, n, "flower")


def landing(out, gpu, assets, proof=False):
    cases = [
        (
            FlowerLoad(mass * 0.000001),
            assets.bumblebee(
                length_m=length * 0.001, density=0.73, pollen=0.48, seed=41
            ),
        )
        for mass, length in ((105, 12), (260, 16))
    ]
    terrain = list(bed())
    frames = round(24 * DURATION)
    width, height = 720, 620
    title = ImageFont.load_default(size=23)
    text = ImageFont.load_default(size=18)
    chosen = (20, 22, 25, 30, 34, 39, 54, 63, 85, 91, 99, 114)
    stages = {22: "Braking", 30: "Petal grip", 63: "Anther contact", 99: "Departure"}
    strip = Image.new("RGB", (1440, 896), "#142c29")
    captions = ImageDraw.Draw(strip)
    path = out / "landing.partial.mp4"
    if not proof:
        writer = ff.write_frames(
            str(path), (2 * width, height + 84), fps=24, quality=9, macro_block_size=1
        )
        writer.send(None)
    metrics = []
    try:
        for i in chosen if proof else range(frames):
            t = i / 24
            pair = Image.new("RGB", (width * 2, height + 84), "#142c29")
            draw = ImageDraw.Draw(pair)
            for j, (load, bee) in enumerate(cases):
                bloom = list(load.flower(t))
                count = (
                    8
                    if load.transfer(t) < 0.99 and 0.60 < t < 4.55 and not proof
                    else 1
                )
                images = []
                low = float("inf")
                for sample in range(count):
                    # Stratify across the shutter, holding the slow stem mode fixed.
                    phase = (t + (sample + 0.5) / (48 * count)) * 169
                    visitor = list(load.visitor(t, bee, phase))
                    low = min(low, min(p.triangles[:, :, 2].min() for p in visitor))
                    if low < 0:
                        raise ValueError(f"Visitor below soil at {t}")
                    view = render(
                        gpu,
                        visitor + bloom + terrain,
                        (width, height),
                        0.038,
                        0.40,
                        (-0.003, 0.011),
                        20 if count == 1 else 4,
                        aperture=0.00125,
                    )
                    images.append(np.asarray(view))
                panel = Image.fromarray(np.mean(images, axis=0).astype("u1"))
                pair.paste(panel, (j * width, 84))
                if i in stages and j == 0:
                    k = list(stages).index(i)
                    x, y = 720 * (k % 2), 448 * (k // 2)
                    # The approach and departure are higher in the fixed view.
                    top = 0 if i in (22, 99) else 62 if i == 30 else 199
                    strip.paste(panel.crop((0, top, width, top + 402)), (x, y + 46))
                    captions.text(
                        (x + 20, y + 10), stages[i], font=title, fill="#fff1ca"
                    )
                    if k == 3:
                        strip.save(out / "visit.jpg", quality=96)
                drop = load.displacement(t)
                ground = abs(drop - load.stop) < 1.0e-8
                pose, _, _ = load.placement(t, bee)
                metrics.append(
                    dict(
                        frame=i,
                        curl_rad=pose.curl,
                        nod_rad=pose.nod,
                        mass_mg=round(load.mass_kg * 1.0e6),
                        drop_mm=drop * 1000,
                        ground=ground,
                        bee_clearance_mm=float(low * 1000),
                    )
                )
                draw.text(
                    (j * width + 24, 13),
                    f"{bee.instance.parameters['length_m'] * 1000:.0f} mm worker    /    {load.mass_kg * 1.0e6:.0f} mg",
                    font=title,
                    fill="#fef8e9",
                )
                label = "Flower touching soil" if ground else "Flower clear of soil"
                draw.text(
                    (j * width + 24, 47),
                    f"{drop * 1000:.1f} mm dip      {label}",
                    font=text,
                    fill="#ffca5d" if ground else "#b1cfc2",
                )
            if i in chosen:
                pair.save(out / f"contact-{i:03}.png")
            if not proof:
                writer.send(pair.tobytes())
    finally:
        if not proof:
            writer.close()
    if not proof:
        if ff.count_frames_and_secs(str(path))[0] != frames:
            raise RuntimeError("Incomplete contact study")
        path.replace(out / "landing.mp4")
    atomic_json(
        out / "contact.json",
        dict(stiffness_n_m=cases[0][0].stiffness_n_m, frames=metrics),
    )
