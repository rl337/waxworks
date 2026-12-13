"""Centred shutter and finite-aperture sampling for perspective inspection."""

from dataclasses import dataclass
from math import cos, isfinite, pi, sin, sqrt


@dataclass(frozen=True)
class LensSample:
    """One off-axis aperture position and axial focus distance, all in metres.

    >>> LensSample(.04, .001, 0).shift(.04)
    (0.0, 0.0)
    """

    focus_m: float
    x_m: float
    y_m: float

    def __post_init__(self):
        if (
            not all(map(isfinite, (self.focus_m, self.x_m, self.y_m)))
            or self.focus_m <= 0.001
        ):
            raise ValueError(
                "Focus must be beyond the 1 mm near plane with finite offsets"
            )

    def shift(self, depth_m: float) -> tuple[float, float]:
        """Return camera-plane offsets before perspective divide at positive depth."""
        if not isfinite(depth_m) or depth_m <= 0:
            raise ValueError("Invalid subject depth")
        scale = depth_m / self.focus_m - 1
        return self.x_m * scale, self.y_m * scale


def exposure(seconds: float, fps: float, angle: float, radius_m: float, count: int):
    """Return (time, right, up) tuples for a centred shutter in degrees and a disk in metres.

    The caller evaluates its scene at each time, including preroll before zero.
    Invalid dimensions and requests for more than 1024 samples raise ValueError.

    >>> exposure(1, 24, 0, 0, 1)
    ((1.0, 0.0, 0.0),)
    """
    if (
        not all(map(isfinite, (seconds, fps, angle, radius_m)))
        or fps <= 0
        or not 0 <= angle <= 360
        or radius_m < 0
        or type(count) is not int
        or not 1 <= count <= 1024
    ):
        raise ValueError("Invalid exposure or sample budget")
    samples = []
    for i in range(count):
        # Permute the aperture spiral relative to shutter time.
        j = (i * (count - 1) + count // 2) % count
        theta = j * pi * (3 - sqrt(5))
        radius = radius_m * sqrt((j + 0.5) / count) if count > 1 else 0.0
        time = seconds + ((i + 0.5) / count - 0.5) * angle / (360 * fps)
        samples.append((time, radius * cos(theta), radius * sin(theta)))
    return tuple(samples)
