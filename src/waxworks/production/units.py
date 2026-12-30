"""Independent filming units and exact, speed-one editorial source selections.

No renderer, filesystem, mission epoch, retiming or audio is implied.

>>> clip = LayoutClip('orbiter', 120, 144)
>>> clip.frames
24
>>> Layout((24, 1), (clip,)).seconds
Fraction(1, 1)
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from waxworks.production.handoff_model import (
    ArtifactClock,
    ident,
    rational,
    record,
    sha256,
)


@dataclass(frozen=True)
class ProductionUnit:
    """One footage owner with an independent clock and maintained-source digest."""

    id: str
    clock: ArtifactClock
    source_sha256: str

    def __post_init__(self):
        ident(self.id)
        sha256(self.source_sha256)
        if not isinstance(self.clock, ArtifactClock) or self.clock.frames > 1_000_000:
            raise ValueError("Expected a bounded unit clock")


@dataclass(frozen=True)
class PreviewLevel:
    """Preview dimensions and render-settings digest; automatic ceiling is 1080p."""

    id: str
    width: int
    height: int
    settings_sha256: str

    def __post_init__(self):
        ident(self.id)
        sha256(self.settings_sha256)
        if (
            type(self.width) is not int or type(self.height) is not int
            or not 2 <= self.width <= 4096 or not 2 <= self.height <= 1080
            or self.width % 2 or self.height % 2
        ):
            raise ValueError("Expected even preview dimensions, height at most 1080")


@dataclass(frozen=True)
class LayoutClip:
    """A unit-local half-open frame interval, played forward at source speed."""

    unit: str
    start: int
    end: int

    def __post_init__(self):
        ident(self.unit)
        if type(self.start) is not int or type(self.end) is not int or self.end <= self.start:
            raise ValueError("Expected a nonempty integer source interval")

    @property
    def frames(self):
        """Number of selected frames; the end frame is excluded."""
        return self.end - self.start


@dataclass(frozen=True)
class Layout:
    """Ordered cuts at one exact frame rate; equal-rate speed-one cuts only."""

    rate: tuple[int, int]
    clips: tuple[LayoutClip, ...]

    def __post_init__(self):
        object.__setattr__(self, "rate", rational(self.rate, True))
        object.__setattr__(self, "clips", tuple(self.clips))
        if (
            not self.clips or len(self.clips) > 10000
            or any(not isinstance(c, LayoutClip) for c in self.clips)
            or sum(c.frames for c in self.clips) > 1_000_000
        ):
            raise ValueError("Expected a bounded, nonempty layout")

    @property
    def seconds(self):
        """Exact duration in seconds, independent of unit clock offsets."""
        return Fraction(sum(c.frames for c in self.clips), 1) / Fraction(*self.rate)

    def to_dict(self):
        """Return maintained JSON-compatible edit decisions, without file paths."""
        return dict(rate=list(self.rate), clips=[dict(vars(c)) for c in self.clips])


@dataclass(frozen=True)
class UnitProduction:
    """Declared unit order, quality levels and edit; no source footage is executed."""

    id: str
    units: tuple[ProductionUnit, ...]
    levels: tuple[PreviewLevel, ...]
    layout: Layout

    def __post_init__(self):
        ident(self.id)
        object.__setattr__(self, "units", tuple(self.units))
        object.__setattr__(self, "levels", tuple(self.levels))
        if (
            not self.units or len(self.units) > 128
            or any(not isinstance(u, ProductionUnit) for u in self.units)
            or len({u.id for u in self.units}) != len(self.units)
            or sum(u.clock.frames for u in self.units) > 1_000_000
            or not self.levels or len(self.levels) > 8
            or any(not isinstance(q, PreviewLevel) for q in self.levels)
            or len({q.id for q in self.levels}) != len(self.levels)
            or [q.height for q in self.levels] != sorted({q.height for q in self.levels})
            or not isinstance(self.layout, Layout)
        ):
            raise ValueError("Expected unique units and strictly increasing preview levels")
        units = {u.id: u for u in self.units}
        if any(u.clock.rate != self.layout.rate for u in self.units):
            raise ValueError("Mixed frame rates/retiming are not supported")
        for clip in self.layout.clips:
            unit = units.get(clip.unit)
            if unit is None or not unit.clock.origin <= clip.start < clip.end <= unit.clock.origin + unit.clock.frames:
                raise ValueError("Layout selects unavailable unit frames")

    @classmethod
    def from_dict(cls, data):
        """Parse strict ``waxworks.unit-production/1``; unknown features raise ValueError."""
        record(data, ("schema", "id", "units", "levels", "layout"))
        if data["schema"] != "waxworks.unit-production/1":
            raise ValueError("Unsupported unit production schema")
        units = []
        for row in data["units"]:
            record(row, ("id", "clock", "source_sha256"))
            units.append(ProductionUnit(row["id"], ArtifactClock.from_dict(row["clock"]), row["source_sha256"]))
        levels = []
        for row in data["levels"]:
            record(row, ("id", "width", "height", "settings_sha256"))
            levels.append(PreviewLevel(**row))
        edit = data["layout"]
        record(edit, ("rate", "clips"))
        clips = []
        for row in edit["clips"]:
            record(row, ("unit", "start", "end"))
            clips.append(LayoutClip(**row))
        return cls(data["id"], tuple(units), tuple(levels), Layout(edit["rate"], tuple(clips)))

    def to_dict(self):
        """Return the complete maintained plan without generated-media dependencies."""
        return dict(
            schema="waxworks.unit-production/1", id=self.id,
            units=[dict(id=u.id, clock=u.clock.to_dict(), source_sha256=u.source_sha256) for u in self.units],
            levels=[dict(vars(q)) for q in self.levels], layout=self.layout.to_dict(),
        )

    def compile_layout(self):
        """Report source, concatenated-reel and final ranges; timestamps never sort clips."""
        offsets = {}
        reel = 0
        for unit in self.units:
            offsets[unit.id] = reel - unit.clock.origin
            reel += unit.clock.frames
        final = 0
        rows = []
        for clip in self.layout.clips:
            rows.append(dict(
                unit=clip.unit, source_start=clip.start, source_end=clip.end,
                render_start=offsets[clip.unit] + clip.start,
                render_end=offsets[clip.unit] + clip.end,
                layout_start=final, layout_end=final + clip.frames,
            ))
            final += clip.frames
        return rows
