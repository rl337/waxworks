"""Non-destructive finishing of linear RGB and a small set of picture profiles.

The working space is linear Rec.709/D65. HLG uses Rec.2020 primaries and
maps scene white to 1/4 of the signal's linear range. Keep look controls
independent of platform encoding. Import optional image libraries only on use.
"""

from dataclasses import dataclass
from math import isfinite

from waxworks.production.delivery import ExportTarget


@dataclass(frozen=True)
class PictureProfile:
    """House encoding settings, independent of changing uploader limits."""

    target: ExportTarget
    hdr: bool = False

    def __post_init__(self):
        if not isinstance(self.target, ExportTarget):
            raise ValueError("Unknown export target")
        if self.hdr and self.target != ExportTarget.YOUTUBE:
            raise ValueError("HLG is currently enabled only for YouTube")

    @property
    def peak_mbps(self):
        return {
            ExportTarget.YOUTUBE: 56 if self.hdr else 45,
            ExportTarget.INSTAGRAM: 16,
            ExportTarget.TIKTOK: 16,
            ExportTarget.LINKEDIN: 12,
            ExportTarget.THREADS: 12,
        }[self.target]

    @property
    def tags(self):
        """FFmpeg primaries, transfer and YUV matrix names."""
        return ("bt2020", "arib-std-b67", "bt2020nc") if self.hdr else ("bt709",) * 3

    @property
    def file_limit(self):
        return {
            ExportTarget.INSTAGRAM: 300_000_000,
            ExportTarget.THREADS: 1_000_000_000,
            ExportTarget.TIKTOK: 4_000_000_000,
        }.get(self.target)


@dataclass(frozen=True)
class Look:
    """Exposure in stops, contrast about middle grey, saturation and final edge gain."""

    exposure: float = 0
    contrast: float = 1
    saturation: float = 1
    shoulder: float = 0.65
    sharpen: float = 0
    highlight_fade: float = 0

    def __post_init__(self):
        for value, lo, hi in (
            (self.exposure, -10, 10),
            (self.contrast, 0.1, 4),
            (self.saturation, 0, 3),
            (self.shoulder, 0.1, 0.95),
            (self.sharpen, 0, 1),
            (self.highlight_fade, 0, 1),
        ):
            if not isfinite(value) or not lo <= value <= hi:
                raise ValueError("Look parameter outside range")

    def apply(self, rgb, *, hdr=False):
        """Return display-encoded RGB floats. Optionally fade extreme highlights towards white."""
        import cv2
        import numpy as np

        if (
            rgb.ndim != 3
            or rgb.shape[2] != 3
            or rgb.dtype.kind != "f"
            or not np.isfinite(rgb).all()
        ):
            raise ValueError("Expected finite linear RGB floats")
        x = np.maximum(rgb.astype("f"), 0)
        x *= 2**self.exposure
        if self.contrast != 1:
            x = 0.18 * (x / 0.18) ** self.contrast
        if self.saturation != 1:
            y = cv2.transform(x, np.array([[0.2126, 0.7152, 0.0722]], "f"))[..., None]
            x = np.maximum(0, y + (x - y) * self.saturation)
        if hdr:
            x = cv2.transform(
                x,
                np.array(
                    [
                        [0.627404, 0.329283, 0.043313],
                        [0.069097, 0.919540, 0.011363],
                        [0.016391, 0.088013, 0.895596],
                    ],
                    "f",
                ),
            )
            x *= 0.25
        peak = x.max(axis=2)
        above = np.maximum(peak - self.shoulder, 0)
        rolled = self.shoulder + above / (1 + above / (1 - self.shoulder))
        x *= np.minimum(1, rolled / np.maximum(peak, 1e-8))[..., None]
        if self.highlight_fade:
            # Keep the warm halo intact. Restore luminance contrast by moving
            # extreme highlights towards neutral at the rolled channel peak.
            start = 2.5 * (0.25 if hdr else 1.0)
            u = np.clip(np.log2(np.maximum(peak, start) / start) / 3, 0, 1)
            fade = self.highlight_fade * u * u * (3 - 2 * u)
            x += fade[..., None] * (rolled[..., None] - x)
        if hdr:
            x = np.where(
                x <= 1 / 12,
                np.sqrt(3 * x),
                0.17883277 * np.log(np.maximum(12 * x - 0.28466892, 1e-7)) + 0.55991073,
            )
        else:
            x = np.where(x < 0.018, 4.5 * x, 1.099 * x**0.45 - 0.099)
        if self.sharpen:
            x += self.sharpen * (x - cv2.GaussianBlur(x, (0, 0), 0.8))
        return np.clip(x, 0, 1)


@dataclass(frozen=True)
class AutoExposure:
    """Causal highlight compensation in stops, independent of render order.

    Durations are in frames. Meter the selected normalised rectangle in linear
    Rec.709. Blend mean and upper-tail changes in log space. Each bright event
    contributes a smooth envelope. Overlapping events take the stronger
    reduction so repeated flashes never compound beyond the profile limit.
    """

    region: tuple[float, float, float, float] = (0, 0, 1, 1)
    highlight_weight: float = 0.75
    percentile: float = 99.9
    threshold: float = 0.35
    sensitivity: float = 1.15
    baseline: int = 6
    delay: int = 2
    attack: int = 4
    hold: int = 2
    recovery: int = 18
    sdr_limit: float = 1.5
    hdr_limit: float = 0.85

    def __post_init__(self):
        x, y, right, bottom = self.region
        if not (0 <= x < right <= 1 and 0 <= y < bottom <= 1):
            raise ValueError("Expected a normalised metering rectangle")
        if not 0 <= self.highlight_weight <= 1 or not 0 < self.percentile <= 100:
            raise ValueError("Invalid metering weights")
        if any(
            not isfinite(x) or x < 0
            for x in (self.threshold, self.sensitivity, self.sdr_limit, self.hdr_limit)
        ):
            raise ValueError("Invalid exposure response")
        for v in (self.baseline, self.delay, self.attack, self.hold, self.recovery):
            if type(v) is not int or v < 0:
                raise ValueError("Expected nonnegative frame counts")
        if min(self.baseline, self.attack, self.recovery) < 1:
            raise ValueError("Baseline, attack and recovery must be positive")

    @property
    def duration(self):
        """Number of frames from a flash to complete recovery."""
        return self.delay - 1 + self.attack + self.hold + self.recovery

    @property
    def history(self):
        return self.baseline + self.duration

    def meter(self, rgb):
        """Return log luminance without letting black or one hot pixel dominate."""
        from math import ceil, log2

        import numpy as np

        if rgb.ndim != 3 or rgb.shape[-1] != 3 or rgb.dtype.kind != "f":
            raise ValueError("Expected linear RGB")
        h, w = rgb.shape[:2]
        x, y, r, b = self.region
        patch = rgb[int(y * h) : ceil(b * h), int(x * w) : ceil(r * w)]
        luma = patch @ np.array([0.2126, 0.7152, 0.0722], "f")
        if not luma.size or not np.isfinite(luma).all():
            raise ValueError("Invalid luminance")
        np.maximum(luma, 0, out=luma)
        tail = log2(max(float(np.percentile(luma, self.percentile)), 0.001))
        mean = log2(max(float(luma.mean()), 0.001))
        return self.highlight_weight * tail + (1 - self.highlight_weight) * mean

    def curve(self, readings, *, hdr=False):
        """Map absolute frame numbers to EV. Supply contiguous readings including history."""
        from statistics import median

        def ease(t):
            t = min(1.0, max(0.0, t))
            return t * t * (3 - 2 * t)

        keys = sorted(readings)
        if not keys:
            return {}
        if keys[-1] - keys[0] + 1 != len(keys) or not all(
            isfinite(v) for v in readings.values()
        ):
            raise ValueError("Missing or invalid meter readings")
        result = dict.fromkeys(range(keys[0], keys[-1] + self.duration + 1), 0.0)
        limit = self.hdr_limit if hdr else self.sdr_limit
        for f in keys[self.baseline :]:
            reference = median(readings[i] for i in range(f - self.baseline, f))
            peak = min(
                limit, (readings[f] - reference - self.threshold) * self.sensitivity
            )
            if peak <= 0:
                continue
            for age in range(self.delay, self.duration):
                elapsed = age - self.delay + 1
                response = ease(elapsed / self.attack) * ease(
                    (self.duration - age) / self.recovery
                )
                result[f + age] = min(result[f + age], -peak * response)
        return result
