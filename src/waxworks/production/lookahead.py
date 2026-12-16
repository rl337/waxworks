"""Bounded CPU preparation for sequential production renderers."""

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from typing import TypeVar

T = TypeVar("T")


@contextmanager
def prepared_frames(frames: Iterable[int], prepare: Callable[[int], T]):
    """Yield a function that consumes the declared frame order one call at a time.

    Use inside the worker that owns the scene. Call take(frame) immediately
    before rendering that frame. The first preparation is charged to the
    first call. Later calls wait only for unfinished work. Compare batch
    wall time, since individual frame timers no longer include all CPU work.

    Only the CPU producer runs on the extra thread. It must accept absolute
    indices, own its scratch storage and return an independent snapshot.
    Never hand off views into a buffer the next preparation can overwrite.
    One future limits retained results to one beyond the caller's current
    pose. Leave GPU submission, seeks, refits and receipts on the caller.
    Exit waits for running work even if rendering fails. Speculative results
    are never submitted or checkpointed automatically.

    >>> with prepared_frames([7, 0, 7], lambda frame: frame * 2) as take:
    ...     [take(i) for i in (7, 0, 7)]
    [14, 0, 14]
    """
    order = iter(frames)
    end = object()
    expected = next(order, end)
    pending = None
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="pose") as pool:
        def take(frame: int) -> T:
            nonlocal expected, pending
            if expected is end or frame != expected:
                raise ValueError("Frame outside the declared preparation order")
            if pending is None:
                pending = pool.submit(prepare, frame)
            result = pending.result()
            expected = next(order, end)
            pending = None if expected is end else pool.submit(prepare, expected)
            return result

        yield take
