"""Frame invalidation within one immutable production fingerprint."""

import json
from contextlib import contextmanager

from reed_cache import WIDTH, inventory


@contextmanager
def locked(root):
    """Serialise invalidation and publication, never the render itself."""
    import fcntl

    root.mkdir(parents=True, exist_ok=True)
    with (root / ".publish.lock").open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def revisions(root):
    path = root / "revisions.json"
    if path.exists():
        return json.loads(path.read_text())
    return {"epoch": 0, "tiers": {str(h): {} for h in WIDTH}}


def mark(root, start, stop, height, atomic):
    if not 0 <= start < stop <= 5472 or height not in (None, *WIDTH):
        raise ValueError("Invalid frame range or tier")
    with locked(root):
        state = revisions(root)
        state["epoch"] += 1
        for h in WIDTH if height is None else [height]:
            state["tiers"][str(h)].update(
                dict.fromkeys(map(str, range(start, stop)), state["epoch"])
            )
        atomic(root / "revisions.json", state)
    return state["epoch"]


def required(state, height, frame):
    return state["tiers"][str(height)].get(str(frame), 0)


def acceptable(state, epoch, height, seconds):
    return [
        s
        for s in seconds
        if all(required(state, height, f) <= epoch for f in range(s * 24, s * 24 + 24))
    ]


def scan(root):
    """A current higher resolution can supply a lower one at assembly time."""
    state = revisions(root)
    epochs = {h: {} for h in WIDTH}
    available = {h: inventory(root / f"{h}p", h, epochs[h]) for h in WIDTH}
    current = {
        h: {
            f: source
            for f, source in available[h].items()
            if epochs[h][f] >= required(state, h, f)
        }
        for h in WIDTH
    }
    satisfied = {
        h: {
            f
            for upper in WIDTH
            if upper >= h
            for f in current[upper]
            if epochs[upper][f] >= required(state, h, f)
        }
        for h in WIDTH
    }
    dirty = {h: set(map(int, state["tiers"][str(h)])) - satisfied[h] for h in WIDTH}
    return available, current, satisfied, dirty
