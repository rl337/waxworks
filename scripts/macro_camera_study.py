"""Render a bounded, silent calibration clip using a study-only analytic CPU scene."""

import ctypes as ct
import hashlib
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace
from waxworks.rendering.macro_lens import exposure

WIDTH, HEIGHT, FPS = 640, 360, 24


def ease(t):
    u = min(1.0, max(0.0, t))
    return u * u * (3 - 2 * u)


def pose(t):
    """Return camera x/y/z, axial focus and target height in millimetres."""
    x = 4 * (1 - ease((t - 0.3) / 2.5))
    distance = 40 + 13 * ease(t / 3)
    focus = distance - 7 + 16 * ease((t - 0.6) / 1.3) - 9 * ease((t - 2.15) / 1.15)
    remaining = max(0.0, 40 - 4905 * (max(0.0, t - 4) / 12) ** 2)
    aim = remaining + 0.65 if remaining >= 6 else 3.65 + remaining**2 / 12
    return x, -distance, aim, focus, remaining + 0.65


def pixels(kernel, index, radius=0.0019, angle=60, count=192):
    """Trace a complete exposure. Scene and moving camera share each sample time."""
    values = []
    for k, (t, u, v) in enumerate(exposure(index / FPS, FPS, angle, radius, count)):
        x, y, z, focus, h = pose(t)
        values.extend(
            (
                x,
                y,
                z,
                15 / (-y * WIDTH),
                1000 * u,
                1000 * v,
                focus,
                (k * 0.754877666 + 0.5) % 1,
                (k * 0.569840296 + 0.5) % 1,
                h,
                2.2 - 4 * ease((t - 0.1) / 1.9),
            )
        )
    buf = ct.create_string_buffer(WIDTH * HEIGHT * 3)
    kernel(WIDTH, HEIGHT, count, (ct.c_float * len(values))(*values), buf)
    return buf.raw


def run(output):
    """Compile with clang and encode six seconds at 24 fps, with a 180 s budget."""
    output.mkdir(parents=True, exist_ok=True)
    lib = output / "probe.so"
    subprocess.run(
        [
            "clang",
            "-O3",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("macro_probe.c")),
            "-o",
            str(lib),
        ],
        check=True,
        timeout=30,
    )
    kernel = ct.CDLL(str(lib.resolve())).frame
    kernel.restype = None
    start = time.monotonic()
    hashes = []

    def draw(i):
        if time.monotonic() - start > 180:
            raise TimeoutError("Macro study exceeded 180 seconds")
        return pixels(kernel, i)

    encoder = imageio_ffmpeg.write_frames(
        str(output / "macro.mp4"),
        (WIDTH, HEIGHT),
        fps=FPS,
        codec="libx264",
        quality=9,
        macro_block_size=1,
    )
    encoder.send(None)
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            for frame in pool.map(draw, range(144)):
                hashes.append(hashlib.sha256(frame).hexdigest())
                encoder.send(frame)
    finally:
        encoder.close()
    for i in [123, 111, 74, 36, 0]:
        if hashlib.sha256(draw(i)).hexdigest() != hashes[i]:
            raise RuntimeError("Seek mismatch")
    if imageio_ffmpeg.count_frames_and_secs(str(output / "macro.mp4"))[0] != 144:
        raise RuntimeError("Incomplete movie")
    # The scale is moving fastest just before the camera slows for landing.
    comparison = [pixels(kernel, 119, angle=a) for a in (0, 60, 180)]
    if len(set(comparison)) != 3:
        raise RuntimeError("Shutter samples had no visible effect")
    strip = b"".join(
        frame[j * WIDTH * 3 : (j + 1) * WIDTH * 3]
        for j in range(HEIGHT)
        for frame in comparison
    )
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{3 * WIDTH}x{HEIGHT}",
            "-i",
            "-",
            "-frames:v",
            "1",
            str(output / "shutters.png"),
        ],
        input=strip,
        check=True,
        timeout=15,
    )
    (output / "macro.json").write_text(
        json.dumps(
            dict(
                seconds=time.monotonic() - start,
                fps=FPS,
                aperture_radius_mm=1.9,
                angle_degrees=60,
                samples=192,
                repeated=[123, 111, 74, 36, 0],
                sha256=hashes,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    run(ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/macro"))
