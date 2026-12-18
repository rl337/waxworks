"""Measure full production exposures in the growth section of Reed Bed.

Submit reed-draft through the watcher with --mode profile-mac --seconds 123
or --mode profile-spark --seconds 123. Both time the middle frame of the
second with local line events on Take.frame only. Samples are chronological
and include the normal organ cache. Times are seconds, with setup outside
frame time. The integration bucket includes inter-sample Python work.
Reference hashes are SHA-256 of RGB before compression. The SparkStation
also reports deployment, readback and encoding in its outer wall clock.

Use growth-mac or growth-spark to measure the normal host policy. Explicit
--passes parallel shadow post compare checks an entire exposure against
serial delivery. Overlapping shutter samples only report elapsed time.
The experimental --passes grass clock terrain shadow post gpu compare
isolates first-sample errors and times one complete device exposure.
The grass clock comparison holds the rasteriser fixed.

For native attribution on the Mac, use --mode profile-native. This samples
the render process for 15 seconds with debug symbols on meadow only.
Use the normal profile for timing, and verify the same RGB hash before
interpreting sampled stacks. Inclusive call counts must not be added to
their children. No production buffers or source files are patched.
"""

import hashlib
import inspect
import json
import sys
from collections import Counter
from contextlib import contextmanager
from time import perf_counter

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

STAGES = (
    ("W, H = self.size", "setup"),
    ("plant = self.planting", "pimpernel_build"),
    ("terrain = fast.n", "terrain"),
    ("draw_landmark(self, self.stone", "stone"),
    ("if d < 340:", "grains"),
    ("for centers, radius", "scree"),
    ("if plant is not None:", "pimpernel_draw"),
    ("if t >= 94:", "draba_build"),
    ("self.draw(points, colors, 0.44)", "draba_draw"),
    ("for points, color in batches", "poppies"),
    ("count = np.searchsorted(self.ranges", "meadow"),
    ("uncovered = cv2.resize", "coverage"),
    ("rgb = cv2.resize", "rgb_resolve"),
    ('if "post" in flags and self.ss == 2', "depth_resolve"),
    ("height = front[2]", "sky_mask"),
    ('if "shadow" in flags:', "shadows"),
    ("rgb *= 1 - (", "shadow_blend"),
    ("if sky.any():", "sky"),
    ("tint = (", "tint"),
    ("rgb = defocus(", "focus"),
    ('linear = getattr(self, "linear_output", False)', "tone_map"),
    # The transition can draw the entire incoming board before blending.
    ("return approach.render(self, t)", "approach"),
    ("return approach.render(self, t, frame)", "approach"),
    ("return frame", "integration"),
)


@contextmanager
def track(method, stages=STAGES):
    """Use local CPython line events only on one sample method. Charge gaps to integration."""
    lines, base = inspect.getsourcelines(method)
    labels = {}
    for prefix, name in stages:
        matches = [
            base + i for i, line in enumerate(lines) if line.strip().startswith(prefix)
        ]
        if name == "integration":
            matches = matches[-1:]
        if len(matches) != 1:
            raise ValueError((prefix, matches))
        labels[matches[0]] = name
    m = sys.monitoring
    tool = m.PROFILER_ID
    event = m.events.LINE
    code = method.__code__
    samples = []
    previous = "integration"
    last = perf_counter()

    def tick(stage):
        nonlocal previous, last
        now = perf_counter()
        if samples:
            samples[-1][previous] += now - last
        if stage == "setup":
            samples.append(Counter())
        last = now
        previous = stage

    def visit(_, line):
        if line in labels:
            tick(labels[line])

    m.use_tool_id(tool, "waxworks.growth")
    try:
        m.register_callback(tool, event, visit)
        m.set_local_events(tool, code, event)
        yield samples
        tick("end")
    finally:
        m.set_local_events(tool, code, 0)
        m.register_callback(tool, event, None)
        m.free_tool_id(tool)


def profile(frame, flags=()):
    from reed_exposure import load_plan
    from reed_metrics import measure_objects
    from reed_production import Cycle

    if not 38 * 24 <= frame < 128 * 24:
        raise ValueError("Choose growth")
    levels = load_plan()
    start = perf_counter()
    cycle = Cycle(levels, [frame], None)
    prepared = perf_counter() - start
    from reed_growth import acceleration, delivery_passes

    if tuple(flags) == ("delivery",):
        flags = delivery_passes()

    from contextlib import nullcontext

    parallel = "parallel" in flags
    checks = []
    tracing = nullcontext([]) if parallel else track(cycle.take.frame)
    with acceleration(cycle.take, flags), tracing as samples:
        workers = cycle.take.growth.workers if parallel else 1
        accelerator_setup = perf_counter() - start - prepared
        if parallel and "compare" in flags:
            import numpy as np

            fast = cycle.take.growth
            fast.flags = ()
            before = perf_counter()
            baseline = cycle.frame(frame)
            original_time = perf_counter() - before
            fast.flags = flags
        elif "compare" in flags:
            import numpy as np
            from reed_exposure import DELIVERY

            fast = cycle.take.growth
            t = DELIVERY.times(frame, levels[frame])[0]
            trials = [
                (key,) for key in ("terrain", "grass", "shadow", "post") if key in flags
            ]
            if "gpu" in flags and "shadow" in flags:
                trials.append(("shadow", "gpu"))
            if "clock" in flags:
                trials.append(
                    tuple(key for key in ("grass", "clock", "gpu") if key in flags)
                )
            ref = base = None
            for test in [(), *trials, tuple(flags)]:
                fast.flags = test
                im = cycle.take.frame(t)
                if not test:
                    ref = im
                if test == ("grass",):
                    base = im
                compare = (
                    base
                    if test[:2] == ("grass", "clock")
                    and "terrain" not in test
                    and "post" not in test
                    else ref
                )
                delta = np.abs(im.astype("i2") - compare)
                checks.append(
                    dict(
                        passes=test,
                        reference="grass" if compare is base else "original",
                        pixels=int(np.count_nonzero(delta.max(axis=2))),
                        maximum=int(delta.max()),
                    )
                )
                print("Check", checks[-1], flush=True)
            samples.clear()
        start = perf_counter()
        with measure_objects(cycle.take) as costs:
            image = cycle.frame(frame)
        elapsed = perf_counter() - start
        if parallel and "compare" in flags:
            delta = np.abs(image.astype("i2") - baseline)
            checks.append(
                dict(
                    reference="full exposure",
                    seconds=original_time,
                    pixels=int(np.count_nonzero(delta.max(axis=2))),
                    maximum=int(delta.max()),
                )
            )
    if not parallel and len(samples) != 1 << levels[frame]:
        raise ValueError("Missing shutter samples")
    total = sum(samples, Counter())
    stats = dict(
        comparisons=checks,
        objects=costs.snapshot(),
        shutter_samples=1 << levels[frame],
        workers=workers,
        frame=frame,
        flags=flags,
        prepared=prepared,
        accelerator_setup=accelerator_setup,
        seconds=elapsed,
        sha=hashlib.sha256(image.tobytes()).hexdigest(),
        stages=dict(total.most_common()),
        samples=samples,
    )
    print(json.dumps(stats), flush=True)
    return stats, image


def native_sample(frame):
    """Sample only this process with a symbolised copy of the same meadow routine.

    Debug line information keeps optimisations enabled. Verify the decoded
    hash against the normal run before relying on the resulting breakdown.
    """
    import ctypes as ct
    import os
    import subprocess
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from reed_exposure import load_plan
    from reed_production import Cycle

    folder = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/profiles")
    folder.mkdir(parents=True, exist_ok=True)
    cycle = Cycle(load_plan(), [frame], None)
    with TemporaryDirectory() as tmp:
        lib = Path(tmp) / "reed_meadow.so"
        obj = lib.with_suffix(".o")
        src = Path(__file__).with_name("bench_camera.c")
        subprocess.run(
            [
                "clang",
                "-O3",
                "-ffast-math",
                "-Wall",
                "-Werror",
                "-g",
                "-fPIC",
                "-c",
                str(src),
                "-o",
                str(obj),
            ],
            check=True,
        )
        subprocess.run(
            ["clang", "-shared", str(obj), "-o", str(lib), "-lm"], check=True
        )
        subprocess.run(["dsymutil", str(lib)], check=True)
        meadow = ct.CDLL(str(lib)).meadow
        meadow.argtypes = cycle.take.n.meadow.argtypes
        meadow.restype = None
        cycle.take.n.meadow = meadow
        log = folder / f"native-{frame}-{os.getpid()}.txt"
        with subprocess.Popen(
            ["/usr/bin/sample", str(os.getpid()), "15", "1", "-file", str(log)]
        ) as sampler:
            image = cycle.frame(frame)
            if sampler.wait(timeout=30):
                raise RuntimeError("Sampling failed")
        print(log, hashlib.sha256(image.tobytes()).hexdigest(), flush=True)
