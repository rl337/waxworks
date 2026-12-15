"""Compare two matched directories of numbered RGB PNGs before encoding.

Run python scripts/render_residuals.py REFERENCE CANDIDATE --start 96 --stop 104
with NumPy and Pillow. Stop is exclusive. Exit 0 for pass, 1 for residuals,
2 for invalid input. Redirect JSON stdout under build/. Coordinates start at
the top left. Settings receipts are optional but must agree when present.
"""

import argparse
import ast
import json
from pathlib import Path

import numpy as np
from PIL import Image


def _component(mask):
    """Largest eight-connected area and a member (x, y), using row runs."""
    previous = []
    best = (0, None)
    for y, row in enumerate(mask):
        starts = np.flatnonzero(np.diff(row, prepend=False, append=False))
        current = []
        j = 0
        for left, end in starts.reshape(-1, 2).tolist():
            while j < len(previous) and previous[j][1] < left:
                j += 1
            group = [end - left, None]
            for k in range(j, len(previous)):
                a, _, parent = previous[k]
                if a > end:
                    break
                while parent[1] is not None:
                    parent = parent[1]
                if parent is not group:
                    group[0] += parent[0]
                    parent[1] = group
            current.append((left, end, group))
            if group[0] > best[0]:
                best = (group[0], [left, y])
        previous = current
    return best


def _settings(folder):
    path = folder / "settings.txt"
    if not path.exists():
        return None
    values = ast.literal_eval(path.read_text())
    if not isinstance(values, dict):
        raise ValueError("invalid settings receipt")
    return {
        k: v
        for k, v in values.items()
        if k not in ("instances", "period", "host", "validate_gpu")
    }


def _read(folder, frame):
    path = folder / f"{frame:04}.png"
    if not path.exists():
        path = folder / f"{frame:06}.png"
    with Image.open(path) as image:
        if image.format != "PNG" or image.mode != "RGB" or image.is_animated:
            raise ValueError(f"expected a single RGB PNG at {path}")
        return np.asarray(image, dtype=np.int16)


def _peak(array):
    y, x = np.unravel_index(array.argmax(), array.shape)
    return int(array[y, x]), [int(x), int(y)]


def compare(reference, candidate, start, stop, *, frames=None):
    """Return JSON-ready metrics over [start, stop). Raise on unreadable pairs."""
    if start < 0 or stop - start < 2 or reference.samefile(candidate):
        raise ValueError("require distinct takes and at least two consecutive frames")
    settings = _settings(reference)
    if settings != _settings(candidate):
        raise ValueError("mismatched take settings")
    if settings is not None and not (
        settings["start"] <= start < stop <= settings["stop"]
    ):
        raise ValueError("range outside take")
    limits = dict(peak=8, cluster=1, consecutive=1, flicker=8)
    rows = []
    previous = None
    total = 0
    selection = range(start, stop) if frames is None else sorted(frames)
    if not selection or len(set(selection)) != len(selection) or any(
        f < start or f >= stop for f in selection
    ):
        raise ValueError("Invalid reference selection")
    for frame in selection:
        # A jump is not an adjacent-frame flicker or persistence observation.
        if rows and frame != rows[-1]["frame"] + 1:
            previous = None
        a, b = (_read(folder, frame) for folder in (reference, candidate))
        if a.shape != b.shape or (previous is not None and previous.shape != a.shape):
            raise ValueError(f"size mismatch at {frame}")
        if settings is not None and settings["width"] != a.shape[1]:
            raise ValueError("width disagrees with receipt")
        delta = b - a
        magnitude = np.abs(delta)
        total += int(magnitude.sum())
        error = magnitude.max(axis=2)
        mask = error > 3
        if previous is None:
            runs = np.zeros(mask.shape, dtype=np.uint32)
        runs[~mask] = 0
        runs += mask
        metrics = dict(
            peak=_peak(error),
            cluster=_component(mask),
            consecutive=_peak(runs),
            flicker=_peak(np.abs(delta - previous).max(axis=2))
            if previous is not None
            else (0, None),
        )
        rows.append(
            dict(
                frame=frame,
                above_3=int(mask.sum()),
                above_8=int((error > 8).sum()),
                failed=[k for k, (v, _) in metrics.items() if v > limits[k]],
                **metrics,
            )
        )
        previous = delta
    return dict(
        reference=str(reference),
        candidate=str(candidate),
        settings=settings,
        limits=limits,
        size=[a.shape[1], a.shape[0]],
        mean_abs=total / (a.size * len(rows)),
        maxima={k: max(row[k][0] for row in rows) for k in limits},
        passed=not any(row["failed"] for row in rows),
        frames=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "candidate"):
        parser.add_argument(name, type=Path)
    for name in ("--start", "--stop"):
        parser.add_argument(name, type=int, required=True)
    try:
        result = compare(**vars(parser.parse_args()))
    except (OSError, ValueError, SyntaxError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    raise SystemExit(int(not result["passed"]))
