"""The production frame boundary shared by stills, films and measured runs."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL.Image import Image


@dataclass(frozen=True)
class FrameScene:
    """A prepared scene with an absolute frame clock and one production renderer.

    The worker owns meshes, materials, pose evaluation, cameras and device
    resources. Bind them once in the callable named by selected. A still has
    frame_count=1. No rendering callable receives the scheduling mode, so a
    measured pass cannot quietly switch resolution, sampling or scene time.

    Optional controls are independent renderers of the same scene. Record
    the settings and source digests in identity and read device counters via
    observe after readback, outside the per-frame clock. Each call must
    return a complete image, even for nonconsecutive or repeated frames.
    """

    identity: dict
    frame_count: int
    validate: Callable[[Path], None]
    renderers: Mapping[str, Callable[[int], Image]]
    selected: str
    observe: Callable[[str], dict] | None = None

    def __post_init__(self):
        if type(self.frame_count) is not int or self.frame_count < 1:
            raise ValueError("A scene requires at least one frame")
        if not self.selected or self.selected not in self.renderers:
            raise ValueError("Missing production renderer")
