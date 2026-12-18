"""Constructor-injected radial profiles, independent of rendering and DI frameworks."""

from dataclasses import dataclass
from typing import Protocol

from waxworks.models.exhibition import Exhibit


class RadialProfile(Protocol):
    """Normalized height to normalized radius and derivative dr/dz."""

    def evaluate(self, height: float) -> tuple[float, float]:
        """Return radius and slope at height in [0, 1]; reject out-of-range input."""
        ...


@Exhibit(gallery=False)
@dataclass(frozen=True)
class BezierProfile:
    """Cubic Bézier radius spans with linear height parameterization.

    Spans are (start_height, end_height, r0, r1, r2, r3), in unit fractions.
    Positive control radii must not exceed one. Heights cover [0,1] without gaps.
    Adjacent spans must have matching radius and first derivative (C1).
    No filesystem effects. Invalid construction/evaluation raises ValueError.

    >>> from waxworks.models.lathe_profile import BezierProfile
    >>> curve = BezierProfile(((0., 1., 1., 1., .5, .5),))
    >>> curve.evaluate(.5)
    (0.75, -0.75)
    """

    spans: tuple[tuple[float, float, float, float, float, float], ...]

    def __post_init__(self):
        import math

        spans = tuple(tuple(s) for s in self.spans)
        if not spans or any(
            len(s) != 6
            or not all(math.isfinite(v) for v in s)
            or not 0 <= s[0] < s[1] <= 1
            or not all(0 < r <= 1 for r in s[2:])
            for s in spans
        ):
            raise ValueError("Invalid Bezier spans")
        if spans[0][0] != 0 or spans[-1][1] != 1:
            raise ValueError("Profile must cover [0,1]")
        for a, b in zip(spans, spans[1:]):
            if (
                a[1] != b[0]
                or abs(a[5] - b[2]) > 1e-10
                or abs((a[5] - a[4]) / (a[1] - a[0]) - (b[3] - b[2]) / (b[1] - b[0]))
                > 1e-8
            ):
                raise ValueError("Bezier joins must be C1 continuous")
        object.__setattr__(self, "spans", spans)

    def evaluate(self, height: float) -> tuple[float, float]:
        """Return normalized radius and dr/dz; reject nonfinite/out-of-range height."""
        import math

        if not math.isfinite(height) or not 0 <= height <= 1:
            raise ValueError("Height must be in [0,1]")
        for lo, hi, a, b, c, d in self.spans:
            if height <= hi:
                t = (height - lo) / (hi - lo)
                return (
                    (1 - t) ** 3 * a
                    + 3 * (1 - t) ** 2 * t * b
                    + 3 * (1 - t) * t * t * c
                    + t**3 * d,
                    3
                    * (
                        (1 - t) ** 2 * (b - a)
                        + 2 * (1 - t) * t * (c - b)
                        + t * t * (d - c)
                    )
                    / (hi - lo),
                )
        raise ValueError("Uncovered height")
