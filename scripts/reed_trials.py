"""Bounded production comparisons. Never publish a trial as a delivery.

Submit reed-draft through the watcher with --mode trial --seconds 16 to
compare paired and eight-sample sessions in both orders. Seconds 108
and 157 test visible Draba and bee fur at the first shutter time of the
middle frame. Only the raster stage moves to CUDA. Both candidates failed
exact comparison, so they remain isolated here. Keep coverage_tiles.c
separate from the production compilation unit. Sharing its shading helper
with the fast-math CPU build changed frame 2964 even with CUDA disabled.

Use --mode trial --seconds 123 124 or 157 158 to request a resident
geometry pair. The two consecutive seconds select the experiment. It
samples the middle frame of the first second and its immediate successor.
Compare the first exposure time of each, including vertex and RGB checks.
Changing organ meshes and dynamic appendages cannot share static inputs.

Use --mode hybrid --seconds 0 48 for disjoint storm and growth delivery.
Omit --seconds only for a full resume. The hybrid worker uses the original
CPU raster and identical exposure times. Both workers must finish before
assembly. The storm session lifetime is eight shutter samples at most.
"""

import hashlib
import time

from reed_draft import with_weather
from reed_exposure import detect
from reed_production import Cycle


def storm_trial(second):
    levels = detect()
    frames = []
    for f in range(second * 24, (second + 1) * 24):
        frames.append(f)
        if sum(1 << levels[i] for i in frames) >= 8:
            break
    reference = None
    for size in (2, 8, 8, 2):

        def sample(weather):
            cycle = Cycle(levels, frames, weather)
            start = time.perf_counter()
            images = cycle.storm_frames(frames)
            elapsed = time.perf_counter() - start
            hashes = [hashlib.sha256(i.tobytes()).hexdigest() for i in images]
            print("Session", size, frames, elapsed, hashes, flush=True)
            return hashes

        hashes = with_weather(sample, session_size=size)
        if reference is None:
            reference = hashes
        if hashes != reference:
            raise ValueError("Storm session changed pixels")


def run(seconds):
    if (
        seconds
        and len(seconds) == 2
        and seconds[1] == seconds[0] + 1
        and 118 <= seconds[0] < 197
    ):
        from reed_resident import trial

        return trial(seconds[0] * 24 + 12)
    if seconds and len(seconds) == 1 and 94 <= seconds[0] < 198:
        return coverage_trial(seconds[0] * 24 + 12)
    if not seconds or len(seconds) != 1 or seconds[0] >= 38:
        raise ValueError("Select a storm second")
    storm_trial(seconds[0])


def coverage_trial(frame):
    """Measure one real shutter sample before enabling temporal multiplication."""
    from functools import partial

    import numpy as np
    from bench_take import native
    from reed_exposure import DELIVERY, wings

    from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector
    from waxworks.rendering.coverage import CudaCoverage

    graph = build_injector().inject(ProjectConfigs).injector("reed-bed")
    raster = graph.inject(CudaCoverage)
    levels = detect()
    cycle = Cycle(levels, [frame], None)
    t = DELIVERY.times(frame, levels[frame])[0]
    if frame < 128 * 24:
        scene = cycle.take

        def render():
            return scene.frame(t)
    else:
        scene = cycle.patch
        wings(scene, levels[frame])

        def render():
            return scene.render(t - 128)

    start = time.perf_counter()
    ref = render()
    print("CPU", frame, time.perf_counter() - start, flush=True)
    submit = partial(
        raster.draw, graph.inject(TimelineRenderer).spark_host, native(coverage=True)
    )
    touched = []

    def coverage(*args, **kwargs):
        touched.append(submit(*args, **kwargs))
        return touched[-1]

    scene.coverage = coverage
    start = time.perf_counter()
    result = render()
    if not sum(touched):
        raise ValueError("No visible tiles submitted to CUDA")
    delta = np.abs(ref.astype("i2") - result)
    print(
        "Candidate",
        frame,
        time.perf_counter() - start,
        "peak",
        delta.max(),
        "pixels",
        np.count_nonzero(delta.max(axis=2)),
        "mean",
        delta.mean(),
        flush=True,
    )
    if delta.max():
        raise ValueError("CUDA coverage changed the image")
