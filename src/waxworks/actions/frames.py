"""Verified frame workflow actions, independent of a particular renderer/codec."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from waxworks.production.checkpoints import FrameCheckpoints, atomic_bytes


class FrameSessionActions:
    """Actions on a verified run; caller owns its exclusive writer lock and codec."""

    def __init__(self, checkpoints: FrameCheckpoints):
        self.checkpoints = checkpoints

    def reusable(self, frame: int) -> bool:
        """Inspect receipt/content/codec without changing frames; false means rerender."""
        return self.checkpoints.reusable(frame)

    def write(self, frame: int, payload: bytes) -> Path:
        """Atomically write a frame then record validated bytes; invalid frames get no receipt."""
        path = self.checkpoints.path(frame)
        atomic_bytes(path, payload)
        self.checkpoints.record(frame)
        return path

    def require(self, frames: range) -> None:
        """Reject missing or corrupt completed frames before delivery; no encoding occurs."""
        self.checkpoints.require(frames)


class FrameActions:
    """Open a new or explicitly resumed verified frame workflow."""

    def open(
        self,
        output: Path,
        identity: dict,
        validate: Callable[[Path], None],
        *,
        resume: bool = False,
    ) -> FrameSessionActions:
        """Create/read checkpoints; mismatched identity or implicit reuse raises ValueError.

        The caller provides codec validation and holds an exclusive writer lock.
        No renderer, fake completion state or automatic legacy-frame adoption is used.
        """
        return FrameSessionActions(
            FrameCheckpoints(output, identity, validate, resume=resume)
        )
