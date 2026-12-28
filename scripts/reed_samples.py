"""Bounded shutter parallelism for the bee visit and the closing move."""

import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from copy import copy


def lanes():
    """Keep room for the other hybrid worker and its storm buffers."""
    from reed_growth import shutter_workers

    return shutter_workers()


@contextmanager
def samples(cycle, workers):
    """Bound parallel work for a shot and release it even on failed seeks.

    Preserve the original shutter sequence, 4x4 strand coverage and lens.
    The high-core visit path rejects offscreen field faces before lighting
    and rejects tiles behind opaque depth. At frames 3996 and 4020 this
    saved about 59 and 34 ms on a single fur pass with identical buffers.

    Reuse the growth renderer's nearest-depth reduction and shadow rows.
    Separate executors prevent an exposure waiting for its own worker.
    Dry clay uses up to four Apple dispatch bands, divided across active
    shutter samples. This helps the single-exposure return most. Eight
    simultaneous samples already saturate the available CPU budget.
    """
    if workers not in (1, 2, 3, 4, 8):
        raise ValueError("Expected one to four or eight shutter lanes")
    if workers == 1:
        yield
        return
    from reed_growth import acceleration

    with ExitStack() as stack:
        # Use shot-local boards so failures cannot leak native handles or
        # closed executors into subsequent serial seeks.
        for name in ("patch", "closing"):
            original = getattr(cycle, name, None)
            if original is None or not hasattr(original, "n"):
                continue
            board = copy(original)
            stack.callback(setattr, cycle, name, original)
            setattr(cycle, name, board)
            if name == "closing":
                board.terrain_workers = min(workers, 4)
            elif (os.cpu_count() or 1) >= 16:
                from bench_take import native

                board.fast_field = True
                board.n = native(strand_lanes=3)
            stack.enter_context(acceleration(board, ("shadow", "post")))
            board.post = board.growth
        # Drain every exposure before closing the shared post-processing pool.
        pool = stack.enter_context(ThreadPoolExecutor(max_workers=workers))
        cycle.sample_pool = pool
        cycle.sample_workers = workers
        try:
            yield
        finally:
            cycle.sample_pool = None
            cycle.sample_workers = 0


def parallel_frame(cycle, f, level, board, offset, closing=False):
    """Each lane owns depth, strands, pose cache, wing transform and mutable field.

    Immutable models and the camera's read-only interpolation keys stay shared.
    The serial renderer reuses one pose cache. A concurrent sample must never
    replace another sample's cache or reuse its native view pointers. Preserve
    chronological integration even when the last shutter finishes first.
    """
    from reed_exposure import DELIVERY, integrate

    times = DELIVERY.times(f, level)

    def render(t):
        local = copy(board)
        if closing:
            local.terrain_workers = max(1, getattr(board, "terrain_workers", 1) // len(times))
            return local.shot(t - offset, cycle.opening)
        local.body_cache = {}
        return local.render(t - offset)

    return integrate(cycle.sample_pool.map(render, times), len(times))


def ordered_frames(cycle, frames, *, guard=None):
    """Yield (frame, RGB, amortised seconds) in request order.

    Two adjacent two-sample bee frames can fill four shutter lanes. An
    isolated test on frames 4008–4018 fell from 31.39 to 19.39 seconds
    with identical RGB. Keep at most one pair in flight. Never submit
    coordinators to the shutter pool they wait on, which can deadlock.
    Each coordinator owns its stats and wing settings. Growth and closing
    shots retain their existing cache lifetimes and serial frame order.

    Divide pair wall time equally for throughput reports. Segment elapsed
    remains authoritative and also includes encoding and guard overhead.
    """
    from time import perf_counter

    from reed_production import RETURN, VISITS

    def eligible(f):
        return (
            getattr(cycle, "sample_workers", 0) >= 4
            and VISITS <= f < RETURN
            and cycle.levels[f] == 1
        )

    def isolated(f):
        local = copy(cycle)
        local.patch = copy(cycle.patch)
        image = local.frame(f)
        return image, local.stats

    i = 0
    with ThreadPoolExecutor(max_workers=1) as coordinator:
        while i < len(frames):
            f = frames[i]
            pair = (
                eligible(f)
                and i + 1 < len(frames)
                and frames[i + 1] == f + 1
                and eligible(f + 1)
            )
            if guard:
                guard()
                if pair:
                    guard()
            start = perf_counter()
            if pair:
                future = coordinator.submit(isolated, f + 1)
                first, cycle.stats = isolated(f)
                second, stats = future.result()
                cost = (perf_counter() - start) / 2
                yield f, first, cost
                cycle.stats = stats
                yield f + 1, second, cost
                del first, second, future
                i += 2
            else:
                image = cycle.frame(f)
                yield f, image, perf_counter() - start
                del image
                i += 1
