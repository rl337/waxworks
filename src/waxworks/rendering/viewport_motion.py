"""Viewport motion for adaptive exposure. Requires the optional OpenCV renderer."""

from dataclasses import dataclass
from math import isfinite

from waxworks.rendering.macro_lens import AdaptiveShutter


@dataclass(frozen=True)
class ViewportMotion:
    """Displacements in output pixels per frame, measured on smaller RGB proxies."""

    percentile: float = 95
    local_percentile: float = 90

    def __post_init__(self):
        if not all(
            isfinite(q) and 0 < q <= 100
            for q in (self.percentile, self.local_percentile)
        ):
            raise ValueError("Expected percentiles in (0, 100]")

    def measure(self, before, after, size):
        """Return global and busiest supported tile speeds or None for lost tracks."""
        import cv2
        import numpy as np

        if (
            before.shape != after.shape
            or before.ndim != 3
            or before.shape[2] != 3
            or min(size) <= 0
        ):
            raise ValueError(
                "Expected matching RGB proxies and positive output dimensions"
            )
        h, w = before.shape[:2]

        def edges(img):
            gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype("f")
            # Local contrast removes broad exposure shifts, including accelerated sunset.
            detail = gray - cv2.GaussianBlur(gray, (0, 0), 3)
            rms = np.sqrt(cv2.GaussianBlur(detail * detail, (0, 0), 5))
            return np.clip(128 + 40 * detail / np.maximum(rms, 3), 0, 255).astype(
                "uint8"
            )

        a, b = edges(before), edges(after)
        if np.array_equal(a, b):
            return (0.0, 0.0)
        src = cv2.goodFeaturesToTrack(a, 1200, 0.015, 5)
        if src is None:
            return None
        options = dict(winSize=(15, 15), maxLevel=3)
        dst, valid, _ = cv2.calcOpticalFlowPyrLK(a, b, src, None, **options)
        back, matched, _ = cv2.calcOpticalFlowPyrLK(b, a, dst, None, **options)
        ok = (valid & matched).ravel().astype(bool) & (
            np.linalg.norm((back - src)[:, 0], axis=1) < 0.75
        )
        ok &= ((dst[:, 0] >= 0) & (dst[:, 0] < [w, h])).all(axis=1)
        if ok.sum() < max(8, 0.35 * len(src)):
            return None
        start = src[ok, 0]
        dist = np.linalg.norm((dst[ok, 0] - start) * (np.array(size) / [w, h]), axis=1)
        tile = (start * [8 / w, 4 / h]).astype(int) @ [1, 8]
        local = max(
            (
                np.percentile(dist[tile == k], self.local_percentile)
                for k, c in enumerate(np.bincount(tile))
                if c >= 12
            ),
            default=0.0,
        )
        return float(np.percentile(dist, self.percentile)), float(local)

    def select(self, speeds, policy: AdaptiveShutter):
        """Use the cap when fast motion or disocclusion defeats tracking."""
        if speeds is None:
            return policy.limit
        return policy.for_distance(max(speeds) * policy.limit.angle / 360)
