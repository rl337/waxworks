"""LIVE-08. Storm lighting and motion over the existing foothill colour key."""

import ctypes as ct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg as ff
import numpy as np
from foothill_study import OUT, H, draw_key, fissures, noise, ridge_profile
from PIL import Image

OUTPUT = OUT / "storm-volume"


def landscape(width):
    field = noise(19, 21, 1.8)
    land = draw_key(0, fissures(), noise(70, 4, 1.6), field)
    ridge = ridge_profile(0)
    land.putalpha(
        Image.fromarray(((np.arange(H)[:, None] / H > ridge) * 255).astype("uint8"))
    )
    return land.resize((width, width * 9 // 16), Image.Resampling.LANCZOS)


def run(movie, timelapse=False):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    lib = OUTPUT / "volume.so"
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
    sky = ct.CDLL(str(lib.resolve())).sky
    sky.argtypes = [
        ct.c_void_p,
        ct.c_void_p,
        ct.c_int,
        ct.c_int,
        ct.c_int,
        ct.c_float,
        ct.c_int,
    ]
    sky.restype = None
    lut = np.random.default_rng(19).uniform(-1, 1, 128**3).astype("f")
    width = 1280 if movie else 1600
    land = landscape(width)
    height = land.height
    data = np.empty((height, width, 3), "uint8")
    with ThreadPoolExecutor(12) as pool:

        def render(t):
            jobs = [
                pool.submit(
                    sky,
                    lut.ctypes.data,
                    data.ctypes.data,
                    width,
                    j,
                    min(j + 5, height),
                    t,
                    144 if movie else 180,
                )
                for j in range(0, height, 5)
            ]
            for job in jobs:
                job.result()
            frame = Image.fromarray(data)
            frame.paste(land, (0, round(0.22 * height)), land)
            return frame

        if not movie:
            first = render(0)
            last = render(10)
            assert first.tobytes() == render(0).tobytes()
            assert first.tobytes() != last.tobytes()
            first.save(OUTPUT / "sky.jpg", quality=96)
            last.save(OUTPUT / "later.jpg", quality=96)
            return
        path = OUTPUT / ("timelapse.mp4" if timelapse else "storm.mp4")
        frames = 360 if timelapse else 240
        rate = 12 if timelapse else 1
        writer = ff.write_frames(
            str(path), (width, height), fps=24, quality=9, macro_block_size=1
        )
        writer.send(None)
        try:
            for i in range(frames):
                frame = render(rate * i / 24)
                if timelapse and i in (0, 72, 144, 216, 288, 359):
                    frame.save(OUTPUT / f"timelapse-{i:03}.jpg", quality=95)
                if i % 48 == 0:
                    print(i, flush=True)
                writer.send(frame.tobytes())
        finally:
            writer.close()
        assert ff.count_frames_and_secs(str(path))[0] == frames


if __name__ == "__main__":
    accelerated = "--timelapse" in sys.argv
    run(accelerated or "--movie" in sys.argv, accelerated)
