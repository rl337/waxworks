"""View-dependent geometric detail. All lengths use the same scene units."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
from math import isfinite


class DetailLevel(IntEnum):
    DISTANT = 0
    MEDIUM = 1
    CLOSE = 2
    FULL = 3
    MACRO = 4


class SceneRole(IntEnum):
    """A shot may pin a group or let its projected size drive every instance."""

    AUTO = 0
    DISTANT = 1
    BACKGROUND = 2
    FOREGROUND = 3
    MACRO = 4

    @property
    def requested(self):
        return {
            self.AUTO: None,
            self.DISTANT: DetailLevel.DISTANT,
            self.BACKGROUND: DetailLevel.MEDIUM,
            self.FOREGROUND: DetailLevel.FULL,
            self.MACRO: DetailLevel.MACRO,
        }[self]


@dataclass(frozen=True)
class DetailContext:
    """Projected radius in raster pixels, with an optional lens footprint."""

    pixels: float
    blur: float = 0

    def __post_init__(self):
        if not all(isfinite(x) and x >= 0 for x in (self.pixels, self.blur)):
            raise ValueError("Expected finite nonnegative pixel distances")

    @property
    def resolved(self):
        # Blur may simplify a surface, never erase a large silhouette.
        return max(self.pixels / max(1, self.blur), self.pixels / 5)

    @classmethod
    def project(cls, radius, depth, projection, focus=0, pupil=0):
        if (
            not all(
                isfinite(x) and x >= 0
                for x in (radius, depth, projection, focus, pupil)
            )
            or min(depth, projection) <= 0
        ):
            raise ValueError("Expected positive camera depth and projection")
        nearest = min(depth + radius, max(depth - radius, focus))
        blur = (
            0.5 * projection * pupil * abs(1 / focus - 1 / nearest)
            if focus and depth > radius
            else 0
        )
        return cls(radius * projection / depth, blur)


@dataclass(frozen=True)
class DetailProfile:
    """An object's supported representations, ordered by minimum resolved radius."""

    levels: tuple[tuple[float, DetailLevel], ...]

    def __post_init__(self):
        if not self.levels or self.levels[0][0] != 0:
            raise ValueError("A profile needs a zero-radius fallback")
        previous = (-1, -1)
        for size, level in self.levels:
            if (
                not isfinite(size)
                or size <= previous[0]
                or not isinstance(level, DetailLevel)
                or level <= previous[1]
            ):
                raise ValueError("Detail levels must increase with projected size")
            previous = size, level

    def select(self, context: DetailContext, role=SceneRole.AUTO):
        """Select by radius or fall back down the authored levels for a pinned role.

        >>> DetailProfile(((0, DetailLevel.CLOSE),)).select(DetailContext(0), SceneRole.MACRO).name
        'CLOSE'
        """
        requested = role.requested
        if requested is not None:
            return next(
                (level for _, level in reversed(self.levels) if level <= requested),
                self.levels[0][1],
            )
        return next(
            level
            for size, level in reversed(self.levels)
            # Keep a silhouette floor only for ordinary geometry. Fine structures
            # must survive the actual lens blur even on a frame-filling object.
            if (
                context.pixels / max(1, context.blur)
                if level == DetailLevel.MACRO
                else context.resolved
            )
            >= size
        )


class AdaptableDetailObject(ABC):
    """Objects declare their levels. Cameras supply context without mutating the object."""

    @property
    @abstractmethod
    def detail_profile(self) -> DetailProfile:
        """The representations available on this object."""

    def detail_for(self, context: DetailContext, role=SceneRole.AUTO) -> DetailLevel:
        return self.detail_profile.select(context, role)


class FullDetailObject(AdaptableDetailObject):
    """One authored representation, including procedural surfaces with continuous refinement."""

    detail_profile = DetailProfile(((0, DetailLevel.FULL),))
