"""Optional per-exposure attribution for the Reed Bed macro renderer."""

from contextlib import contextmanager
from threading import Lock
from time import perf_counter


class ObjectCosts:
    """Accumulate inclusive CPU-side submission times across shutter lanes.

    Bytes measure array payloads presented to the renderer, not allocations,
    device memory or process RSS. Timings can overlap. No image data is kept.
    """

    def __init__(self):
        self._lock = Lock()
        self._rows = {}

    def record(self, name, start, triangles, size, macro=False):
        elapsed = perf_counter() - start
        with self._lock:
            row = self._rows.setdefault(
                name,
                dict(
                    calls=0,
                    macro_calls=0,
                    seconds=0.0,
                    triangles=0,
                    bytes_submitted=0,
                    largest_batch_bytes=0,
                ),
            )
            row["calls"] += 1
            row["macro_calls"] += int(macro)
            row["seconds"] += elapsed
            row["triangles"] += int(triangles)
            row["bytes_submitted"] += int(size)
            row["largest_batch_bytes"] = max(row["largest_batch_bytes"], int(size))

    def snapshot(self):
        with self._lock:
            return {name: dict(row) for name, row in sorted(self._rows.items())}


@contextmanager
def measure_objects(*boards):
    """Collect for a bounded run, including copies made inside the context."""
    costs = ObjectCosts()
    missing = object()
    previous = []
    try:
        for board in boards:
            if board is not None:
                previous.append((board, getattr(board, "object_costs", missing)))
                board.object_costs = costs
        yield costs
    finally:
        for board, old in reversed(previous):
            if old is missing:
                del board.object_costs
            else:
                board.object_costs = old
