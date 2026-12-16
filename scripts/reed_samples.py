"""Bounded shutter parallelism for the bee visit and the closing move."""

import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import copy


def lanes():
    """Keep room for the other hybrid worker and its storm buffers."""
    from reed_growth import shutter_workers

    return shutter_workers()


@contextmanager
def samples(cycle, workers):
    """Own a separate pool for a shot. Release every job, including failed seeks."""
    if workers not in (1, 2, 3, 4, 8):
        raise ValueError("Expected one to four or eight shutter lanes")
    if workers == 1:
        yield
        return
    # Preserve the measured three native tile lanes per exposure. The
    # eight-worker trial included this nested parallelism on Apple Silicon.
    patch = getattr(cycle, "patch", None)
    original = None
    if patch is not None and (os.cpu_count() or 1) >= 16:
        from bench_take import native

        original = patch.n
        patch.n = native(strand_lanes=3)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        cycle.sample_pool = pool
        cycle.sample_workers = workers
        try:
            yield
        finally:
            cycle.sample_pool = None
            cycle.sample_workers = 0
            if original is not None:
                patch.n = original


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
