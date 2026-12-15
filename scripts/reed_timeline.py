"""Absolute frames for the authored Reed Bed board, at 24 fps."""

import argparse
import os
import platform
import time
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from waxworks.actions.frames import FrameActions
from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector
from waxworks.production.frame_scene import FrameScene

FPS = 24
STORM = 29 * FPS
VISITS = 128 * FPS


def validate(path):
    with Image.open(path) as image:
        if image.mode != "RGB" or image.size != (576, 324) or image.format != "PNG":
            raise ValueError("Expected a 576 by 324 RGB board frame")
        image.load()


def render(args):
    start = time.perf_counter()
    graph = build_injector().inject(ProjectConfigs).injector("reed-bed")
    timeline = graph.inject(TimelineRenderer)
    frames = args.selected_frames
    samples = args.samples or int(os.environ.get("WAXWORKS_REED_SAMPLES", "144"))
    if samples not in (144, 432, 864):
        raise ValueError("Expected 144, 432 or 864 storm samples")
    if (args.air_study or args.mist or args.morning) and not args.cuda:
        raise ValueError("Atmosphere studies require CUDA")
    if args.air_study and (args.morning or any(f not in range(4) for f in frames)):
        raise ValueError("Air comparison uses stages 0 through 3")
    if args.cuda and args.benchmark:
        raise ValueError("Use per-batch device timings for CUDA")
    limit = 912 if args.morning or args.mist else STORM
    cuda = None
    if args.cuda:
        from storm_cuda import StormCuda

        cuda = StormCuda(
            graph, timeline.spark_host, args.morning, args.mist, args.air_study
        )
    root = timeline.manager.workspace.root
    paths = [
        *root.glob("scripts/*.py"),
        *root.glob("scripts/*.c"),
        *root.glob("scripts/*.cu"),
        *root.glob("scripts/*.cuh"),
        *root.glob("src/waxworks/environment/*.py"),
        timeline.manager.source("reed-bed", "project_config.py"),
    ]
    identity = dict(
        morning=args.morning,
        mist=args.mist or args.morning or args.air_study,
        air_study=args.air_study,
        project=timeline.project_id,
        fps=FPS,
        samples=samples,
        system=platform.platform(),
        backend="cuda-volume" if cuda else "native-cpu",
        sources={
            str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)
        },
    )

    if any(f >= VISITS for f in frames):
        from bench_bee_patch import Patch

        patch = Patch()

    def schedule(storm=None, rate=None):
        if any(limit <= f < VISITS for f in frames):
            from bench_take import Take

            # Only the last sky image is needed for the ground handoff.
            # Avoid constructing or decoding a whole movie for a random seek.
            def last_plate():
                return [np.asarray(storm(911 * rate / FPS, samples=samples, seek=True))]

            take = Take(plate_factory=last_plate if storm else None)

        def picture(f, seek=True):
            if f < limit:
                return storm(
                    f * rate / FPS,
                    samples=samples,
                    seek=seek,
                    device=cuda if seek else None,
                ).convert("RGB")
            if f < 38 * FPS:
                return Image.fromarray(
                    take.composite_wide(
                        np.asarray(storm(f * rate / FPS, samples=samples, seek=seek))
                    )
                )
            if f < VISITS:
                return Image.fromarray(take.frame(f / FPS))
            return Image.fromarray(patch.render((f - VISITS) / FPS)).resize(
                (576, 324), Image.Resampling.LANCZOS
            )

        if cuda:
            if (
                not storm
                or any(f < 0 or f >= limit for f in frames)
                or len(frames) > 12
            ):
                raise ValueError("Choose up to twelve opening frames")
            for f in frames:
                storm(f * rate / FPS, samples=samples, seek=True, capture=cuda.capture)
            cuda.submit()
        methods = {"selected": picture}
        if storm is not None:
            methods["replay"] = lambda f: picture(f, False)
        scene = FrameScene(
            identity,
            timeline.frame_count,
            validate,
            methods,
            "selected",
            lambda name: cuda.stats if cuda and name == "selected" else {},
        )
        print(
            "Prepared in",
            round(time.perf_counter() - start, 3),
            "seconds",
            args.output,
            flush=True,
        )
        return graph.inject(FrameActions).render(
            args.output / "timeline", scene, frames, benchmark=args.benchmark
        )

    if min(frames) < 40.4 * FPS:
        from storm_study import StormApproach, run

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
        )
    return schedule()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--air-study", action="store_true")
    parser.add_argument("--mist", action="store_true")
    parser.add_argument("--morning", action="store_true")
    parser.add_argument("--cuda", action="store_true")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--selected-frames", type=int, nargs="+", required=True)
    render(parser.parse_args())
