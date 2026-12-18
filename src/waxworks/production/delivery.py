"""Default video submissions. Each production supplies its own edit and framing."""

from enum import StrEnum


class ExportTarget(StrEnum):
    """Choose a destination by its stable lowercase name.

    These sizes are Waxworks editorial defaults. Preserve the film's cadence
    and use the approved vertical edit for portrait destinations.

    >>> from waxworks.production.delivery import ExportTarget
    >>> ExportTarget("youtube").size
    (3840, 2160)
    >>> ExportTarget.INSTAGRAM.size
    (1080, 1920)
    """

    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"
    THREADS = "threads"

    @property
    def size(self) -> tuple[int, int]:
        """Return the default output width and height in pixels."""
        return {
            ExportTarget.YOUTUBE: (3840, 2160),
            ExportTarget.INSTAGRAM: (1080, 1920),
            ExportTarget.TIKTOK: (1080, 1920),
            ExportTarget.LINKEDIN: (1920, 1080),
            ExportTarget.THREADS: (1920, 1080),
        }[self]
