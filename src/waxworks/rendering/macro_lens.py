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


@dataclass(frozen=True)
class MotionBlur:
    """Subdivide a centred exposure in time. Level zero freezes the pose.

    Use times() for batched backends. For moving occluders, evaluate all
    interacting objects and the camera together at each instant. A local
    effect can instead pass an isolated layer with premultiplied alpha.

    >>> MotionBlur(2, 180).times(1, 1)
    (0.8125, 0.9375, 1.0625, 1.1875)
    """

    subdivisions: int = 3
    angle: float = 180.0

    def __post_init__(self):
        if type(self.subdivisions) is not int or not 0 <= self.subdivisions <= 10:
            raise ValueError("Expected 0 to 10 temporal subdivisions")
        if not isfinite(self.angle) or not 0 <= self.angle <= 360:
            raise ValueError("Expected a shutter angle in [0, 360]")

    def times(self, seconds, fps):
        """Return absolute scene times in seconds, including any preroll."""
        count = 1 << self.subdivisions if self.angle else 1
        return tuple(t for t, _, _ in exposure(seconds, fps, self.angle, 0, count))

    def apply(self, sample, seconds, fps):
        """Average linear radiance or premultiplied RGBA with bounded memory."""
        import numpy as np

        times = self.times(seconds, fps)
        total = np.array(sample(times[0]), dtype=np.float32, copy=True)
        for t in times[1:]:
            frame = np.asarray(sample(t))
            if frame.shape != total.shape:
                raise ValueError("Inconsistent shutter sample dimensions")
            total += frame
        total /= len(times)
        return total


@dataclass(frozen=True)
class AdaptiveShutter:
    """Select temporal subdivisions from a tracked screen-space path in pixels.

    The projection callback returns the same landmarks in the same order at
    every time. Include both foreground and distant landmarks during pans.
    """

    pixels_per_sample: float = 2.0
    limit: MotionBlur = MotionBlur(4, 180)

    def __post_init__(self):
        if not isfinite(self.pixels_per_sample) or self.pixels_per_sample <= 0:
            raise ValueError("Expected a positive pixel distance")

    def select(self, project, seconds, fps):
        """Measure arc length so a reversal within the shutter still counts."""
        import numpy as np

        self.limit.times(seconds, fps)
        if not self.limit.angle or not self.limit.subdivisions:
            return MotionBlur(0, self.limit.angle)
        half = self.limit.angle / (720 * fps)
        points = np.stack(
            [
                np.array(project(seconds + i * half / 2), copy=True, dtype=float)
                for i in range(-2, 3)
            ]
        )
        if points.ndim < 2 or points.shape[-1] != 2 or not points.size:
            raise ValueError("Expected projected xy positions")
        if not np.isfinite(points).all():
            return self.limit
        length = np.linalg.norm(np.diff(points, axis=0), axis=-1).sum(axis=0).max()
        return self.for_distance(length)

    def for_distance(self, length):
        """Budget for projected displacement during the open shutter."""
        if not isfinite(length) or length < 0:
            raise ValueError("Expected a finite nonnegative pixel distance")
        if not self.limit.angle:
            return MotionBlur(0, 0)
        level = 0
        while level < self.limit.subdivisions and length > self.pixels_per_sample * (
            1 << level
        ):
            level += 1
        return MotionBlur(level, self.limit.angle)
