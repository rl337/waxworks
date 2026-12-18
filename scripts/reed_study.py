"""Compare unchanged shutter times through the actual Cycle renderer.

Use profile-mac --seconds 166 for bee stages or 219 for the return.
Use profile-mac --seconds 123 126 123 to separate a later camera pose from
drift at an identical pose. The serial stage totals include nested calls.
In particular, encounters includes body generation and solid rasterisation.
Do not sum timings across parallel lanes. CPU seconds cover this process
and its threads, excluding other jobs. High-water RSS cannot measure
individual allocations. Load averages are not thermal or GPU counters.
"""

import hashlib
import json
import os
import resource
import sys
import time
from collections import Counter
from contextlib import nullcontext
from uuid import uuid4

BOARD = (
    ("self.strands = StrandPass", "setup"),
    ("rgb = self.background.copy", "buffers"),
    ("self.draw_ground(", "field"),
    ("self.wing_transforms = []", "encounters"),
    ("for i, route in enumerate(self.visits):", "background_bees"),
    ("self.strand_pixels =", "fur_coverage"),
    ("for rotation,", "wings"),
    ("size = max(1, W // 2)", "downsample"),
    ("if post:", "shadows"),
    ("rgb *= 1 - 0.38", "shadow_blend_and_tone"),
    ("rgb = defocus(", "defocus"),
)


def observe(cycle, f, workers):
    from reed_growth import acceleration
    from reed_metrics import measure_objects
    from reed_production import RETURN, VISITS
    from reed_profile import STAGES, track
    from reed_samples import samples

    growth = f < VISITS
    if growth:
        method = cycle.take.frame
        pool = acceleration(
            cycle.take,
            ("shadow", "post", "parallel") if workers > 1 else (),
            workers=workers,
        )
    else:
        method = (cycle.patch if f < RETURN else cycle.closing).render
        pool = samples(cycle, workers)
    tracing = (
        track(method, STAGES if growth else BOARD) if workers == 1 else nullcontext([])
    )
    with pool, tracing as times, measure_objects(method.__self__) as costs:
        cpu = time.process_time()
        start = time.perf_counter()
        image = cycle.frame(f)
        elapsed = time.perf_counter() - start
        cpu = time.process_time() - cpu
    if workers == 1 and len(times) != 1 << cycle.levels[f]:
        raise ValueError("Incomplete shutter trace")
    return dict(
        frame=f,
        workers=workers,
        seconds=elapsed,
        cpu_seconds=cpu,
        peak_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
        load=os.getloadavg(),
        sha=hashlib.sha256(image.tobytes()).hexdigest(),
        stages=dict(sum(times, Counter()).most_common()),
        samples=times,
        objects=costs.snapshot(),
        **cycle.stats,
    )


def study(seconds):
    """Same-scene seeks reuse one setup. Duplicate seconds deliberately rerender."""
    from reed_draft import ROOT
    from reed_exposure import load_plan
    from reed_production import Cycle
    from reed_samples import lanes

    if not seconds or not any(
        all(a <= s < b for s in seconds) for a, b in ((38, 128), (128, 198), (198, 222))
    ):
        raise ValueError("Choose one section before the storm blend")
    frames = [24 * s + 12 for s in seconds]
    cycle = Cycle(load_plan(), frames, None)
    folder = ROOT.parent / "profiles"
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / f"shutter-{uuid4().hex}.jsonl"
    print(path, flush=True)
    seen = {}
    schedules = tuple(dict.fromkeys((1, lanes())))
    with path.open("x") as out:
        for f in frames:
            for n in schedules:
                row = observe(cycle, f, n)
                row["exact"] = seen.setdefault(f, row["sha"]) == row["sha"]
                print(json.dumps(row), file=out, flush=True)
                print({k: v for k, v in row.items() if k not in ("samples","objects")}, flush=True)
                if not row["exact"]:
                    raise RuntimeError("Same-host exposure changed")
