"""Reed Bed 4K draft, 24 fps. The watcher owns remote device access."""

import argparse
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("build/productions/reed-bed/quality")
SIZE = (3840, 2160)


def weather(frames, consume):
    from storm_cuda import StormCuda
    from storm_study import StormApproach, run

    from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector

    graph = build_injector().inject(ProjectConfigs).injector("reed-bed")
    device = StormCuda(graph, graph.inject(TimelineRenderer).spark_host, mist=True)
    device.uhd = True

    def schedule(render, rate):
        for start in range(0, len(frames), 2):
            batch = frames[start : start + 2]
            for f in batch:
                render(f * rate / 24, samples=432, seek=True, capture=device.capture)
            device.submit()
            for f in batch:
                pic = render(f * rate / 24, samples=432, seek=True, device=device)
                print(f, device.stats, flush=True)
                consume(f, np.asarray(pic))

    approach = StormApproach()
    run(
        True,
        True,
        approach.initial,
        "cluster-opening-initial",
        approach=approach,
        cluster="opening",
        charged=True,
        schedule=schedule,
        uhd=True,
    )


def still(f, rgb):
    assert rgb.shape == (2160, 3840, 3)
    Image.fromarray(rgb).save(ROOT / f"{f:06}.png", compress_level=2)
    print(f, "saved", time.monotonic(), flush=True)


def proof():
    from bench_bee_patch import Patch
    from bench_take import Take

    plate = np.asarray(Image.open(ROOT / "000911.png"))
    take = Take(plate_factory=lambda: [plate], size=SIZE, ss=2)
    for f in [912, 1120, 2352, 2990]:
        still(f, take.frame(f / 24))
    del take
    bees = Patch(size=(7680, 4320), density=1.0)
    for f in [3180, 4104, 4751]:
        still(f, bees.render((f - 3072) / 24))


def segment(second):
    return ROOT / f"take-{second:03d}.mp4"


def encode(second, images, *, path=None):
    import subprocess

    import imageio_ffmpeg as ff

    path = path or segment(second)
    tmp = path.with_suffix(".part.mp4")
    cmd = [
        ff.get_ffmpeg_exe(),
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "3840x2160",
        "-framerate",
        "24",
        "-i",
        "-",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-threads",
        "5",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    start = time.monotonic()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        count = 0
        for img in images:
            if img.shape != (2160, 3840, 3) or img.dtype != np.uint8:
                raise ValueError("Bad UHD frame")
            proc.stdin.write(np.ascontiguousarray(img).data)
            count += 1
        proc.stdin.close()
        if proc.wait() or count != 24:
            raise RuntimeError(f"Incomplete second {second}")
    if ff.count_frames_and_secs(str(tmp))[0] != 24:
        raise RuntimeError("Segment failed readback")
    tmp.replace(path)
    print("Finished", path, round(time.monotonic() - start, 2), flush=True)


def plate():
    return [np.asarray(Image.open(ROOT / "000911.png"))]


def local():
    from bench_bee_patch import Patch
    from bench_take import Take

    # Prioritise representative seconds for early review.
    for start, stop, priority in [(128, 198, [171, 132]), (38, 128, [46, 124, 38])]:
        order = [*priority, *(s for s in range(start, stop) if s not in priority)]
        missing = [s for s in order if not segment(s).exists()]
        if not missing:
            continue
        scene = (
            Patch(size=(7680, 4320), density=1.0)
            if start == 128
            else Take(plate_factory=plate, size=SIZE, ss=2)
        )
        for s in missing:
            if start == 128:
                encode(
                    s, (scene.render(f / 24 - 128) for f in range(s * 24, (s + 1) * 24))
                )
            else:
                encode(s, (scene.frame(f / 24) for f in range(s * 24, (s + 1) * 24)))
        del scene


def skies():
    from bench_take import Take

    order = [16, 30, *(s for s in range(38) if s not in (16, 30))]
    frames = [s * 24 + i for s in order if not segment(s).exists() for i in range(24)]
    if not frames:
        return
    take = Take(plate_factory=plate, size=SIZE, ss=2)
    pending = []

    def collect(f, img):
        pending.append(take.composite_wide(img) if f >= 696 else img)
        if len(pending) == 24:
            encode(f // 24, pending)
            pending.clear()

    weather(frames, collect)


def join(seconds, name):
    import subprocess

    import imageio_ffmpeg as ff

    listing = ROOT / (name + ".txt")
    listing.write_text("".join(f"file '{segment(i).name}'\n" for i in seconds))
    tmp = ROOT / (name + ".part.mp4")
    subprocess.run(
        [
            ff.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            str(listing),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(tmp),
        ],
        check=True,
    )
    if ff.count_frames_and_secs(str(tmp))[0] != len(seconds) * 24:
        raise RuntimeError("Final frame count mismatch")
    tmp.replace(ROOT / (name + ".mp4"))


def film():
    import subprocess
    import sys

    if not (ROOT / "000911.png").exists():
        weather([911], still)
    with subprocess.Popen([sys.executable, __file__, "--mode", "local"]) as worker:
        for attempt in range(4):
            try:
                skies()
                break
            except Exception:
                import traceback

                traceback.print_exc()
                if attempt == 3:
                    raise
                time.sleep(30 * (attempt + 1))
        if worker.wait():
            raise RuntimeError("Local rendering failed")
    join(range(198), "reed-bed-4k")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True)
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    if args.mode == "cycle":
        from reed_return import closing

        if not all(segment(i).exists() for i in range(198)):
            film()
        closing()
    if args.mode == "film":
        film()
    if args.mode == "local":
        local()
    if args.mode == "proof":
        proof()
    if args.mode == "sky":
        weather([397, 730, 911], still)
