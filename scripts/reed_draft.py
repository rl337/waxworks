"""Reed Bed 4K draft, 24 fps. The watcher owns remote device access."""

import argparse
import time
from pathlib import Path

import numpy as np
from PIL import Image

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

ROOT = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/quality")
SIZE = (3840, 2160)
STORM_PLATE = "terrain-recession-000911.png"


def weather(frames, consume):
    weather_seconds(
        [f / 24 for f in frames], lambda t, image: consume(round(t * 24), image)
    )


def weather_seconds(times, consume):
    """Batch absolute presentation times without quantising them to video frames."""
    return with_weather(lambda sample: sample(times, consume))


def with_weather(work, session_size=2, *, local_cuda=False, output_size=SIZE, hdr_sky=False):
    """Keep the CUDA worker interface and storm history live for one schedule."""
    from storm_cuda import StormCuda
    from storm_study import StormApproach, run

    from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector

    graph = build_injector()
    if not local_cuda:
        graph = graph.inject(ProjectConfigs).injector("reed-bed")
    host = None if local_cuda else graph.inject(TimelineRenderer).spark_host
    device = StormCuda(graph, host, mist=True, local_cuda=local_cuda)
    device.uhd = True
    device.hdr_sky = hdr_sky
    device.output_size = output_size
    device.session_size = session_size

    def schedule(render, rate):
        def sample(times, consume):
            batches = []
            for batch in device.session.groups(times, session_size):
                for t in batch:
                    render(t * rate, samples=432, seek=True, capture=device.capture)
                device.submit()
                stats = []
                for t in batch:
                    pic = render(t * rate, samples=432, seek=True, device=device)
                    stats.append(device.stats)
                    consume(t, np.asarray(pic))
                batches.append(
                    dict(stats[0], kernel_ms=[row["kernel_ms"] for row in stats])
                )
            return batches

        if local_cuda and Path("resident-storm").is_file():
            from storm_session import resident

            with resident(device) as stream:
                sample.guard = stream.guard
                return work(sample)
        return work(sample)

    approach = StormApproach()
    return run(
        True,
        True,
        approach.initial,
        "cluster-opening-initial",
        approach=approach,
        cluster="opening",
        charged=True,
        schedule=schedule,
        uhd=True,
        output_size=output_size,
    )


def still(f, rgb):
    assert rgb.shape == (2160, 3840, 3)
    name = STORM_PLATE if f == 911 else f"{f:06}.png"
    Image.fromarray(rgb).save(ROOT / name, compress_level=2)
    print(f, "saved", time.monotonic(), flush=True)


def proof():
    from reed_production import FRAMES, with_cycle

    frames = [912, 1120, 2352, 2990, 3180, 4104, 4751]

    def sample(cycle):
        for f in frames:
            still(f, cycle.frame(f))

    with_cycle([0] * FRAMES, frames, sample)


def segment(second):
    return ROOT / f"take-{second:03d}.mp4"


def encode(second, images, *, path=None, expected=24, size=SIZE):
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
        f"{size[0]}x{size[1]}",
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
            if img.shape != (size[1], size[0], 3) or img.dtype != np.uint8:
                raise ValueError("Bad UHD frame" if size == SIZE else "Bad preview frame")
            proc.stdin.write(np.ascontiguousarray(img).data)
            count += 1
        proc.stdin.close()
        if proc.wait() or count != expected:
            raise RuntimeError(f"Incomplete second {second}")
    if ff.count_frames_and_secs(str(tmp))[0] != expected:
        raise RuntimeError("Segment failed readback")
    tmp.replace(path)
    print("Finished", path, round(time.monotonic() - start, 2), flush=True)


def plate():
    return [np.asarray(Image.open(ROOT / STORM_PLATE))]


def local():
    from reed_production import FRAMES, with_cycle

    # Keep motion detection instantaneous while using the same cameras,
    # geometry, optics and acceleration as a single production sample.
    def render(cycle):
        for second in missing:
            encode(
                second, (cycle.frame(f) for f in range(second * 24, (second + 1) * 24))
            )

    for start, stop, priority in [(128, 198, [171, 132]), (38, 128, [46, 124, 38])]:
        order = [*priority, *(s for s in range(start, stop) if s not in priority)]
        missing = [s for s in order if not segment(s).exists()]
        if missing:
            frames = [s * 24 + i for s in missing for i in range(24)]
            with_cycle([0] * FRAMES, frames, render)


def skies():
    from bench_take import Take

    order = [16, 30, *(s for s in range(38) if s not in (16, 30))]
    frames = [s * 24 + i for s in order if not segment(s).exists() for i in range(24)]
    if not frames:
        return
    take = Take(plate_factory=plate, size=SIZE, ss=2)
    pending = []

    def collect(f, img):
        pending.append(take.composite_wide(img, f / 24) if f >= 696 else img)
        if len(pending) == 24:
            encode(f // 24, pending)
            pending.clear()

    weather(frames, collect)


def join(seconds, name, *, folder=ROOT):
    import subprocess

    import imageio_ffmpeg as ff

    listing = folder / (name + ".txt")
    listing.write_text("".join(f"file '{segment(i).name}'\n" for i in seconds))
    tmp = folder / (name + ".part.mp4")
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
    tmp.replace(folder / (name + ".mp4"))


def film():
    import subprocess
    import sys

    if not (ROOT / STORM_PLATE).exists():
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
    parser.add_argument(
        "--seconds", type=int, nargs="+", choices=range(228), metavar="SECOND"
    )
    parser.add_argument("--height", type=int, choices=(480,1080,2160))
    parser.add_argument("--reference")
    parser.add_argument("--passes", nargs="+")
    parser.add_argument("--shutter-workers", type=int, choices=(4, 8))
    args = parser.parse_args()
    if args.mode == "idle-preview":
        from reed_idle import work
        work()
        raise SystemExit(0)
    if args.mode == "spark-preview":
        from reed_idle import foreground

        if args.reference or args.passes or args.shutter_workers:
            parser.error("Experimental settings cannot populate the preview cache")
        foreground(args.seconds, args.height or 480)
        raise SystemExit(0)
    if args.mode == "resolution-study":
        from reed_resolution_study import weather_study

        weather_study()
        raise SystemExit(0)
    if args.shutter_workers is not None and args.mode != "spark":
        parser.error("--shutter-workers requires --mode spark")
    if args.mode in (
        "growth-mac",
        "growth-spark",
        "profile-mac",
        "profile-spark",
        "profile-native",
    ):
        if (
            args.mode == "profile-mac"
            and args.seconds
            and (len(args.seconds) > 1 or args.seconds[0] >= 128)
        ):
            from reed_study import study

            study(args.seconds)
            raise SystemExit(0)
        flags = args.passes or (["delivery"] if args.mode.startswith("growth-") else [])
        if (
            not args.seconds
            or len(args.seconds) != 1
            or not 38 <= args.seconds[0] < 128
        ):
            raise ValueError("Select one growth second")
        if args.mode == "profile-native":
            from reed_profile import native_sample

            native_sample(args.seconds[0] * 24 + 12)
        elif args.mode in ("profile-mac", "growth-mac"):
            from reed_profile import profile

            profile(args.seconds[0] * 24 + 12, flags)
        else:
            from reed_spark import run as spark_run

            spark_run(args.seconds, profile=True, flags=flags)
    if args.mode.startswith("temporal-"):
        if (
            not args.seconds
            or len(args.seconds) != 1
            or not 94 <= args.seconds[0] < 128
        ):
            raise ValueError("Select a single Draba second")
        if args.mode == "temporal-cuda":
            from reed_spark import run as spark_run

            spark_run(args.seconds, temporal=True)
        else:
            from reed_temporal import compare

            compare(args.seconds[0] * 24 + 12, args.mode.split("-")[1])
    if args.mode == "spark-resident":
        from reed_spark import compare_resident

        compare_resident(args.seconds)
    if args.mode in ("spark", "spark-segment"):
        from reed_spark import run as spark_run

        spark_run(
            args.seconds,
            args.reference,
            segment=args.mode == "spark-segment",
            shutter_workers=args.shutter_workers,
        )
    if args.mode == "trial":
        from reed_trials import run

        run(args.seconds)
    if args.mode in ("motion", "hybrid"):
        from reed_exposure import motion

        seconds = args.seconds or range(228)
        if args.reference:
            from reed_review import baseline, compare

            baseline(args.reference, seconds)
        folder = motion(seconds, hybrid=args.mode == "hybrid")
        if args.reference:
            compare(args.reference, seconds, folder)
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
