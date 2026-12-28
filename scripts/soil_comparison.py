"""Render synchronized, fixed-view treatments of the same settled soil bed."""

from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from soil_macro import FPS, N, render_frames, simulate

from waxworks.production.checkpoints import atomic_json
from waxworks.rendering.metal_motion import MetalMotionProbe

SIZE = (640, 840)
VIEW = dict(
    target_x=-0.00012,
    target_z=0.002,
    distance=0.016,
    tilt=0.92,
    aperture=0.00020,
    span=0.00565,
)
TITLES = {
    "dry": "Dry  /  loose",
    "damp": "Damp  /  cohesive",
    "crust": "Breakable crust",
}


def measures(track, r):
    distance = np.linalg.norm(track[0, :, :2], axis=1)
    peak = np.linalg.norm(track - track[0], axis=2).max(0)
    a, b = np.triu_indices(len(r), 1)
    overlap = max(
        (r[a] + r[b] - np.linalg.norm(x[a] - x[b], axis=-1)).max() for x in track
    )
    return dict(
        median_peak_outer_mm=float(np.median(peak[distance >= 2])),
        median_peak_inner_mm=float(np.median(peak[distance < 1])),
        peak_displacement_mm=float(peak.max()),
        max_proxy_overlap_mm=float(overlap),
    )


def header():
    bar = Image.new("RGB", (SIZE[0] * 3, 64), "#191e1c")
    draw = ImageDraw.Draw(bar)
    font = ImageFont.load_default(size=27)
    for i, label in enumerate(TITLES.values()):
        draw.text(
            ((i + 0.5) * SIZE[0], 32), label, font=font, anchor="mm", fill="#f8efdb"
        )
    return bar.tobytes()


def run(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    gpu = MetalMotionProbe()
    results = {}
    tracks = []
    radii = None
    for mode in TITLES:
        stats = {}
        track, r = simulate(mode, stats)
        if tracks and (
            not np.array_equal(track[0], tracks[0][0]) or not np.array_equal(r, radii)
        ):
            raise RuntimeError("Starting beds differ")
        radii = r
        tracks.append(track)
        results[mode] = {**stats, **measures(track, r)}
    bar = header()
    path = out / "comparison.partial.mp4"
    writer = imageio_ffmpeg.write_frames(
        str(path),
        (SIZE[0] * 3, SIZE[1] + 64),
        fps=FPS,
        quality=9,
        codec="libx264",
        macro_block_size=1,
    )
    writer.send(None)
    row = []
    count = 0
    try:
        for i, rgb in render_frames(
            gpu, tracks, radii, SIZE, lambda t: VIEW,
            wetness=lambda frame, panel: float(panel != 0),
        ):
            row.append(np.frombuffer(rgb, np.uint8).reshape(SIZE[1], SIZE[0], 3))
            if len(row) == 3:
                if i == 0 and np.array_equal(row[0], row[1]):
                    raise RuntimeError("Dry and damp materials are indistinguishable")
                if i == 0 and not np.array_equal(row[1], row[2]):
                    raise RuntimeError("Damp and crust starting frames differ")
                triptych = np.concatenate(row, axis=1)
                triptych[:, [639, 640, 1279, 1280]] = [25, 30, 28]
                writer.send(bar + triptych.tobytes())
                row.clear()
                count += 1
                if i % 24 == 0:
                    print(i, flush=True)
    finally:
        writer.close()
    if count != N or imageio_ffmpeg.count_frames_and_secs(str(path))[0] != N:
        raise RuntimeError("Incomplete comparison")
    path.replace(out / "comparison.mp4")
    atomic_json(
        out / "report.json",
        dict(device=str(gpu.device.name()), frames=N, view=VIEW, results=results),
    )
