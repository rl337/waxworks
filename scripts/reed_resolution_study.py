"""Time matched delivery exposures on the native local production path."""

import json
from time import perf_counter

import cv2
import reed_production as production
from reed_exposure import load_plan

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

OUT = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/take/resolution-study")
SIZES = ((854, 480), (1920, 1080), (3840, 2160))
SHOTS = {"growth": 2604, "bee": 3448, "return": 5100}


def benchmark(size):
    levels = load_plan()
    previous = production.SIZE
    production.SIZE = size
    start = perf_counter()

    def measure(cycle):
        print("setup", size, perf_counter() - start, flush=True)
        for name, f in SHOTS.items():
            for index in (f - 1, f):
                before = perf_counter()
                rgb = cycle.frame(index)
                elapsed = perf_counter() - before
                assert rgb.shape == (size[1], size[0], 3)
                row = dict(
                    shot=name,
                    frame=index,
                    height=size[1],
                    samples=1 << levels[index],
                    seconds=elapsed,
                )
                print(json.dumps(row), flush=True)
                if not cv2.imwrite(
                    str(OUT / f"{index}-{size[1]}.jpg"), rgb[:, :, ::-1]
                ):
                    raise IOError(name)

    try:
        production.with_cycle(levels, list(SHOTS.values()), measure)
    finally:
        production.SIZE = previous


def weather_study():
    """Keep quarter-resolution terrain masks integral on the CUDA path."""
    from reed_draft import with_weather
    from reed_exposure import DELIVERY, integrate

    OUT.mkdir(parents=True, exist_ok=True)
    times = list(DELIVERY.times(840, load_plan()[840]))

    def measure(sample):
        frames = []
        start = perf_counter()
        stats = sample(times, lambda t, im: frames.append(im.copy()))
        rgb = integrate(frames, len(times))
        elapsed = perf_counter() - start
        h, w = rgb.shape[:2]
        assert (w, h) == size
        row = dict(
            shot="storm",
            frame=840,
            height=h,
            samples=len(times),
            seconds=elapsed,
            batches=stats,
        )
        print(json.dumps(row), flush=True)
        (OUT / f"storm-{h}.json").write_text(json.dumps(row, indent=2))
        if not cv2.imwrite(str(OUT / f"840-{h}.jpg"), rgb[:, :, ::-1]):
            raise IOError("storm")

    for size in ((856, 480), *SIZES[1:]):
        with_weather(measure, session_size=4, output_size=size)


def preview():
    """Three two-second windows at native playback speed, outside the delivery cache."""
    import imageio_ffmpeg as ff

    frames = [i for f in (3072, 3448, 4752) for i in range(f - 24, f + 24)]
    target = OUT / "Reed-Bed-480p-Review.mp4"
    tmp = target.with_suffix(".part.mp4")

    def render(cycle):
        writer = ff.write_frames(
            str(tmp),
            production.SIZE,
            fps=24,
            macro_block_size=1,
            quality=None,
            output_params=["-crf", "15", "-movflags", "+faststart"],
        )
        writer.send(None)
        try:
            for f in frames:
                image = cycle.frame(f)
                if image.shape != (480, 854, 3):
                    raise ValueError("Bad preview frame")
                writer.send(image.tobytes())
        finally:
            writer.close()
        tmp.replace(target)

    previous = production.SIZE
    try:
        production.SIZE = SIZES[0]
        production.with_cycle(load_plan(), frames, render)
    finally:
        production.SIZE = previous


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    OUT.mkdir(parents=True, exist_ok=True)
    if parser.parse_args().preview:
        preview()
    else:
        for dimensions in SIZES:
            benchmark(dimensions)
