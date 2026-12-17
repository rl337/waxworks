"""Production UHD frames at 24 fps, with explicit low-resolution study modes."""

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


def validate(path, size=(576, 324)):
    with Image.open(path) as image:
        if image.mode != "RGB" or image.size != size or image.format != "PNG":
            raise ValueError(f"Expected a {size[0]} by {size[1]} RGB frame")
        image.load()


def render(args):
    from reed_exposure import detect, expose, wings

    start = time.perf_counter()
    production = not (args.board or args.instant or args.cuda)
    adaptive = not (args.instant or args.cuda)
    levels = detect() if adaptive else None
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
        root / "scripts/strand_raster.h",
        root / "scripts/growth_raster.h",
        root / "src/waxworks/rendering/strand_sampling.py",
        *root.glob("src/waxworks/rendering/temporal*.py"),
        *root.glob("scripts/*.cu"),
        *root.glob("scripts/*.cuh"),
        *root.glob("src/waxworks/environment/*.py"),
        root / "src/waxworks/models/detail.py",
        root / "src/waxworks/rendering/macro_lens.py",
        root / "src/waxworks/rendering/macro_surface.py",
        root / "src/waxworks/rendering/dielectric.py",
        timeline.manager.source("reed-bed", "project_config.py"),
    ]
    identity = dict(
        exposure=sha256(bytes(levels)).hexdigest() if adaptive else "instant",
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

    if production:
        from reed_production import FRAMES, SIZE, with_cycle

        if timeline.frame_count != FRAMES or args.samples is not None:
            raise ValueError(
                "Production requires the full 228-second timeline and fixed storm quality"
            )
        identity.update(
            size=SIZE,
            frame_count=FRAMES,
            samples=432,
            mist=True,
            sky_rays=4,
            backend="hybrid",
            spatial_grid=2,
            strand_grid=4,
            density=2.0,
            shutter_degrees=144,
            stabilised=True,
            wing_poses=16,
            sample_counts={str(f): 1 << levels[f] for f in frames},
        )

        def deliver(cycle):
            identity.update(cycle.inputs)
            scene = FrameScene(
                identity,
                FRAMES,
                lambda path: validate(path, SIZE),
                {"selected": lambda f: Image.fromarray(cycle.frame(f))},
                "selected",
                lambda _: cycle.stats,
            )
            print("Prepared production in", time.perf_counter() - start, flush=True)
            return graph.inject(FrameActions).render(
                args.output / "timeline", scene, frames, benchmark=args.benchmark
            )

        return with_cycle(levels, frames, deliver)

    if any(f >= 198 * FPS for f in frames):
        raise ValueError("The diagnostic board ends at 198 seconds")
    if any(f >= VISITS - 2 * FPS for f in frames):
        from reed_production import visit_board

        patch = visit_board((576, 324))
        wings(patch, 0)

    def schedule(storm=None, rate=None):
        if any(limit <= f < VISITS for f in frames):
            from bench_take import Take

            # Only the last sky image is needed for the ground handoff.
            # Avoid constructing or decoding a whole movie for a random seek.
            def last_plate():
                return [np.asarray(storm(911 * rate / FPS, samples=samples, seek=True))]

            take = Take(plate_factory=last_plate if storm else None, ss=2)
            if any(VISITS - 2 * FPS <= f < VISITS for f in frames):
                from reed_production import Approach

                take.approach = Approach(take, patch)

        def sample(t, seek=True):
            if t < limit / FPS:
                return storm(
                    t * rate,
                    samples=samples,
                    seek=seek,
                    device=cuda if seek else None,
                ).convert("RGB")
            if t < 38:
                return Image.fromarray(
                    take.composite_wide(
                        np.asarray(storm(t * rate, samples=samples, seek=seek)), t
                    )
                )
            if t < VISITS / FPS:
                return Image.fromarray(take.frame(t))
            return Image.fromarray(patch.render(t - VISITS / FPS)).resize(
                (576, 324), Image.Resampling.LANCZOS
            )

        def picture(f, seek=True):
            if not adaptive:
                return sample(f / FPS, seek)
            if f >= VISITS:
                wings(patch, levels[f])
            return Image.fromarray(expose(lambda t: sample(t, seek), f, levels[f]))

        if cuda:
            if (
                not storm
                or any(f < 0 or f >= limit for f in frames)
                or len(frames) > 12
            ):
                raise ValueError("Choose up to twelve opening frames")
            for f in frames:
                storm(
                    (f / FPS) * rate, samples=samples, seek=True, capture=cuda.capture
                )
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

    if min(frames) < 40.4 * FPS + (0.2 if adaptive else 0):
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
    parser.add_argument("--board", action="store_true")
    parser.add_argument("--instant", action="store_true")
    parser.add_argument("--air-study", action="store_true")
    parser.add_argument("--mist", action="store_true")
    parser.add_argument("--morning", action="store_true")
    parser.add_argument("--cuda", action="store_true")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--selected-frames", type=int, nargs="+", required=True)
    render(parser.parse_args())
