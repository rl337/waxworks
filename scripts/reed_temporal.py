"""Same-host diagnostic for the temporal Draba using the actual shutter and camera."""

from functools import partial
from time import perf_counter

import numpy as np
from reed_exposure import DELIVERY, load_plan
from reed_production import Cycle

from waxworks.di import build_injector
from waxworks.environment.draba_temporal import DrabaLeaves
from waxworks.environment.spring_draba import _procedural_leaves
from waxworks.rendering.backends import GB10Backend, GenericRendererBackend, M5Backend
from waxworks.rendering.temporal import TemporalCompiler


def visible_pixels(take, t):
    """Count pixels influenced by the blades at the first shutter time.

    A closeup of flowers can entirely exclude foliage. This probe runs
    outside the timing window and must never change the next draw binding.
    """
    previous = take.temporal_leaves
    try:
        take.temporal_leaves = None
        full = take.frame(t)
        take.temporal_leaves = lambda *_: ()
        return int(np.count_nonzero(np.any(full != take.frame(t), axis=2)))
    finally:
        take.temporal_leaves = previous


def compare(frame, engine):
    """Use watcher reed-draft --mode temporal-metal --seconds 123.

    The same arguments with temporal-cuda use a temporary SparkStation
    workspace. Select temporal-cpu to measure the precomputed CPU path.
    Frame 2604 is a useful offscreen control. Frame 2964 shows the leaves.
    The legacy and candidate renders always use the same machine.
    """
    if not 94 * 24 <= frame < 128 * 24:
        raise ValueError("Expected a Draba frame")
    backend = {"cuda": GB10Backend, "metal": M5Backend, "cpu": GenericRendererBackend}[
        engine
    ]
    compiler = build_injector().inject(TemporalCompiler)
    t = perf_counter()
    plant = DrabaLeaves()
    crown = np.array([0.13, -0.01, 0.47])
    times = [0.0, 9.15, 2.0, 3.55, 6.9, 8.0, 12.2, 19.2, 2.0, 4.7]
    stats = dict(engine=engine, frame=frame)
    with compiler.bind(plant.transform, backend) as evaluate:
        stats["setup"] = perf_counter() - t
        errors = []
        for age in times:
            pose, _ = plant.pose(age, crown)
            errors.append(
                np.max(
                    np.abs(evaluate(pose) - plant.transform.evaluate(pose)), axis=(0, 1)
                )
            )
        stats["max_error"] = np.max(errors, axis=0).tolist()
        elapsed = {k: [] for k in ("original", "cpu", engine)}
        choices = {
            "original": _procedural_leaves,
            "cpu": partial(plant.generate, plant.transform.evaluate),
            engine: partial(plant.generate, evaluate),
        }
        for order in (list(choices), list(reversed(choices))):
            for key in order:
                t = perf_counter()
                for age in times:
                    list(choices[key](age, crown))
                elapsed[key].append((perf_counter() - t) * 1000 / len(times))
        stats["leaf_ms"] = elapsed
        print(stats, flush=True)
        levels = load_plan()
        cycle = Cycle(levels, [frame], None)
        stats["samples"] = 1 << levels[frame]
        for key in ["original", engine]:
            cycle.take.temporal_leaves = choices[key] if key != "original" else None
            t = perf_counter()
            image = cycle.frame(frame)
            stats[key + "_seconds"] = perf_counter() - t
            if key == "original":
                reference = image
        diff = np.abs(reference.astype("i2") - image)
        stats.update(
            peak=int(diff.max()),
            changed=int(np.count_nonzero(diff.max(axis=2))),
            mean=float(diff.mean()),
        )
        print(stats, flush=True)
        stats["visible_pixels"] = visible_pixels(
            cycle.take, DELIVERY.times(frame, levels[frame])[0]
        )
        if not stats["visible_pixels"]:
            raise ValueError("Leaves are offscreen at first shutter time")
        print("Visible pixels", stats["visible_pixels"], flush=True)
        return stats, image
