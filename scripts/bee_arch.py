"""A fixed view of the whole swing beside a close camera following the grip."""

import imageio_ffmpeg as ff
import numpy as np
from bee_landing import bed
from bumblebee_study import render
from PIL import Image

from waxworks.environment.bumblebee import Part
from waxworks.environment.flower_load import ArchedVisit
from waxworks.environment.pimpernel import ramp
from waxworks.environment.pimpernel_growth import pose as plant
from waxworks.environment.plant_patch import grass
from waxworks.production.checkpoints import atomic_json

FPS = 24
KEYS = (22, 46, 65, 78, 84, 87, 91, 94, 104, 128, 162, 171, 178, 192, 215)


def setting(visit):
    # Continue the bed over the full wide field and break the horizon
    # with distant grass. Keep the foreground clear for the flight.
    for part in bed():
        if part.name in ("clods", "soil"):
            part = part._replace(triangles=part.triangles * [3.8, 3.8, 1.65])
        yield part
    rng = np.random.default_rng(908)
    for j in range(32):
        x, y = rng.uniform(-215, 125), rng.uniform(80, 255)
        height = rng.uniform(2.6, 6.8)
        for name, tri, rgb, n, _ in grass(rng, True, 12):
            yield Part(
                name, (tri * height + [x, y, 0]) * 0.001, rgb * 0.48, n, "flower"
            )
    node = visit.frame(0)[0][1] * 1000
    for name, points, rgb, n, _ in plant(23.9):
        if name in ("true-1", "true1"):
            xyz = (points - points[0, 0]) * [1.65, 1.65, 1.3] + node
            yield Part(name, xyz * 0.001, rgb, n, "flower")


def run_arch(out, gpu, assets, proof):
    visit = ArchedVisit()
    bee = assets.bumblebee(length_m=0.016, density=0.72, pollen=0.28, seed=41)
    terrain = list(setting(visit))
    size = (784, 864)
    frames = round(FPS * visit.duration)
    path = out / "arch.partial.mp4"
    if not proof:
        writer = ff.write_frames(
            str(path), (2 * size[0], size[1]), fps=FPS, quality=9, macro_block_size=1
        )
        writer.send(None)
    log = []
    try:
        for i in KEYS if proof else range(frames):
            t = i / FPS
            stem, rotation = visit.frame(t)
            flower = list(visit.flower(t))
            pose, body, origin = visit.placement(t, bee)
            thorax = origin + 0.0055 * body[2]
            # Keep the flower centre and thorax in frame while she circles.
            track = (stem[-1] + thorax) / 2
            follow = ramp(t, 0.25, 0.98) * (
                1 - ramp(t, visit.lift + 0.37, visit.lift + 1.34)
            )
            target = stem[-1] + (track - stem[-1]) * follow
            target[2] += 0.005 * (1 - follow)
            target[0] += 0.22 * target[1]
            target[2] += 0.21 * target[1]
            span = (
                0.032
                + 0.015 * (1 - ramp(t, 2.5, 3.25))
                + 0.074 * ramp(t, 6.80, 7.52)
                - 0.058 * ramp(t, 7.80, 8.94)
            )
            samples = 4 if pose.spread > 0.22 and 0.42 < t < 7.7 else 1
            views = []
            low = np.inf
            for sample in range(samples):
                phase = 169 * t + (sample + 0.5) / samples
                parts = list(visit.visitor(t, bee, phase))
                low = min(low, min(p.triangles[..., 2].min() for p in parts))
                scene = parts + flower + terrain
                wide = render(
                    gpu,
                    scene,
                    size,
                    0.106,
                    0.17,
                    (0.005, 0.046),
                    16 if samples == 1 else 4,
                    aperture=0.005,
                )
                close = render(
                    gpu,
                    scene,
                    size,
                    span,
                    0.21,
                    (target[0], target[2]),
                    28 if samples == 1 else 7,
                    aperture=0.00145,
                )
                views.append(np.hstack((np.asarray(wide), np.asarray(close))))
            if low < 0:
                raise ValueError(f"Visitor below ground at {t}")
            pixels = np.mean(views, axis=0).astype("u1")
            if i in KEYS:
                Image.fromarray(pixels).save(out / f"arch-{i:03}.jpg", quality=96)
            if not proof:
                writer.send(pixels.tobytes())
            log.append(
                dict(
                    frame=i,
                    turn_deg=np.degrees(visit.bend(t)),
                    bloom_mm=(stem[-1] * 1000).tolist(),
                    clearance_mm=float(low * 1000),
                )
            )
    finally:
        if not proof:
            writer.close()
    if not proof:
        if ff.count_frames_and_secs(str(path))[0] != frames:
            raise RuntimeError("Incomplete arch study")
        path.replace(out / "arch.mp4")
    atomic_json(out / "arch.json", dict(fps=FPS, frames=log))
