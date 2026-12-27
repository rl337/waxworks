"""Measure local detail changes against paired, fixed-detail exposures."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TransitionError:
    """Worst local RMS change in display codes after removing ordinary motion.

    The control uses the same scene, shutter, seed, lens and times with the
    previous detail setting held for both exposures. Check reverse playback
    with the other endpoint held as well. Coordinates refer to the input crop.
    """

    expected: float
    residual: float
    peak: float
    origin: tuple[int, int]

    def passes(self, floor=2.0, peak_limit=32):
        """Allow a small noise floor plus a fraction of local camera motion."""
        return self.residual <= floor + 0.15 * self.expected and self.peak <= peak_limit


def compare_transition(before, after, held_before, held_after, *, tile=16):
    """Compare signed temporal differences, including partially covered edges.

    Input arrays are matched RGB in display codes (0 to 255). Evaluate tiles
    with a half-width stride so a feature on a boundary cannot disappear
    into a whole-frame mean. Return the tile with the largest excess error.
    """
    images = (before, after, held_before, held_after)
    shape = before.shape
    if (
        len(shape) != 3
        or shape[-1] != 3
        or min(shape) < 1
        or any(im.shape != shape for im in images)
        or type(tile) is not int
        or tile < 1
    ):
        raise ValueError(
            "Expected matching nonempty RGB frames and a positive tile size"
        )
    h, w = shape[:2]
    step = max(1, tile // 2)
    best = None
    peak = 0.0
    # Bound temporary storage even when checking full delivery frames.
    for top in range(0, h, step * 32):
        rows = min(h - top, step * 32)
        a, b, c, d = (im[top : top + rows + tile].astype("f") for im in images)
        control = d - c
        error = (b - a) - control
        if not np.isfinite(error).all():
            raise ValueError("Nonfinite frame")
        peak = max(peak, float(np.abs(error).max()))
        y = np.arange(0, rows, step)[:, None]
        x = np.arange(0, w, step)
        y1 = np.minimum(h - top, y + tile)
        x1 = np.minimum(w, x + tile)

        def rms(diff):
            power = np.square(diff).mean(axis=-1)
            sums = np.pad(power, ((1, 0), (1, 0))).cumsum(0, dtype=float).cumsum(1)
            energy = sums[y1, x1] - sums[y, x1] - sums[y1, x] + sums[y, x]
            return np.sqrt(np.maximum(0, energy) / ((y1 - y) * (x1 - x)))

        expected, residual = rms(control), rms(error)
        score = residual - 0.15 * expected
        i, j = np.unravel_index(score.argmax(), score.shape)
        if best is None or score[i, j] > best[0]:
            best = (
                score[i, j],
                float(expected[i, j]),
                float(residual[i, j]),
                (int(x[j]), top + int(y[i, 0])),
            )
    return TransitionError(best[1], best[2], peak, best[3])
