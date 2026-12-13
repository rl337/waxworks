# Adapted from Submediant production_handoff.py, Copyright (c) 2026 Richard Lee.
# MIT license; see repository LICENSE. Neutral wire contract retained.
"""Portable, immutable artifact-edition graphs for cross-project coordination.

The neutral JSON schema is ``production.handoff/1``. It describes bytes and
explicit time/space mappings; it never imports a foreign producer or runs DSP.

>>> ArtifactClock('film', (24, 1), 1, 24).seconds(25)
Fraction(1, 1)
>>> ArtifactClock('film', (48000, 1), 0, 48000).interval
(Fraction(0, 1), Fraction(1, 1))
"""

import math
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import PurePosixPath


def text(value, name="text"):
    if not isinstance(value, str) or not value.strip() or len(value) > 10000:
        raise ValueError(f"Invalid {name}")
    return value


def ident(value):
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", value)
        or len(value) > 100
    ):
        raise ValueError("Invalid stable identifier")
    return value


def relative_path(value):
    text(value, "relative path")
    p = PurePosixPath(value)
    if (
        p.is_absolute()
        or "\\" in value
        or ":" in value
        or any(x in ("", ".", "..") for x in value.split("/"))
    ):
        raise ValueError("Unsafe relative path")
    return value


def sha256(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("Expected SHA-256")
    return value


def record(value, required, optional=()):
    if (
        not isinstance(value, dict)
        or not set(required) <= value.keys()
        or value.keys() - set(required) - set(optional)
    ):
        raise ValueError("Invalid fields: expected " + ", ".join(required))


def rational(value, positive=False):
    if (
        not isinstance(value, (tuple, list))
        or len(value) != 2
        or any(type(x) is not int for x in value)
        or value[1] <= 0
        or (positive and value[0] <= 0)
    ):
        raise ValueError("Expected rational [numerator, positive denominator]")
    fraction = Fraction(*value)
    return fraction.numerator, fraction.denominator


@dataclass(frozen=True)
class ArtifactKey:
    """Producer/project/edition/artifact identity, pinned to exact bytes."""

    producer: str
    project: str
    edition: str
    id: str
    sha256: str

    def __post_init__(self):
        for value in (self.producer, self.project, self.edition, self.id):
            ident(value)
        sha256(self.sha256)

    @property
    def identity(self):
        return self.producer, self.project, self.edition, self.id

    def to_dict(self):
        return dict(
            producer=self.producer,
            project=self.project,
            edition=self.edition,
            id=self.id,
            sha256=self.sha256,
        )

    @classmethod
    def from_dict(cls, d):
        record(d, ("producer", "project", "edition", "id", "sha256"))
        return cls(**d)


@dataclass(frozen=True)
class ArtifactClock:
    """Half-open extent; t = offset + (frame-origin)/rate, in exact seconds."""

    timeline: str
    rate: tuple[int, int]
    origin: int
    frames: int
    offset: tuple[int, int] = (0, 1)

    def __post_init__(self):
        ident(self.timeline)
        object.__setattr__(self, "rate", rational(self.rate, True))
        object.__setattr__(self, "offset", rational(self.offset))
        if (
            type(self.origin) is not int
            or type(self.frames) is not int
            or not 0 < self.frames <= 10**12
        ):
            raise ValueError("Invalid frame origin/extent")

    def seconds(self, frame):
        return Fraction(*self.offset) + (Fraction(frame) - self.origin) / Fraction(
            *self.rate
        )

    def frame_at(self, seconds):
        return (Fraction(seconds) - Fraction(*self.offset)) * Fraction(
            *self.rate
        ) + self.origin

    @property
    def interval(self):
        return self.seconds(self.origin), self.seconds(self.origin + self.frames)

    def to_dict(self):
        return dict(
            timeline=self.timeline,
            rate=list(self.rate),
            origin=self.origin,
            frames=self.frames,
            offset=list(self.offset),
        )

    @classmethod
    def from_dict(cls, d):
        record(d, ("timeline", "rate", "origin", "frames", "offset"))
        return cls(**d)


@dataclass(frozen=True)
class CoordinateFrame:
    """Declared affine mapping to metres/right-handed Z-up; not a geometry solve."""

    units: str
    coordinates: str
    to_canonical: tuple[float, ...]

    def __post_init__(self):
        text(self.units)
        text(self.coordinates)
        values = self.to_canonical
        if (
            not isinstance(values, (tuple, list))
            or len(values) != 16
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in values)
        ):
            raise ValueError("Invalid coordinate transform")
        values = tuple(float(v) for v in values)
        if values[12:] != (0.0, 0.0, 0.0, 1.0):
            raise ValueError("Expected affine transform")
        a, b, c, _, d, e, f, _, g, h, i, _ = values[:12]
        determinant = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
        if not math.isfinite(determinant) or determinant == 0:
            raise ValueError("Coordinate transform is singular or unstable")
        object.__setattr__(self, "to_canonical", values)

    def canonical_point(self, point):
        if len(point) != 3 or not all(math.isfinite(v) for v in point):
            raise ValueError("Invalid point")
        p = (*point, 1)
        return tuple(
            sum(self.to_canonical[row * 4 + i] * p[i] for i in range(4))
            for row in range(3)
        )

    def canonical_direction(self, direction):
        if len(direction) != 3 or not all(math.isfinite(v) for v in direction):
            raise ValueError("Invalid direction")
        return tuple(
            sum(self.to_canonical[row * 4 + i] * direction[i] for i in range(3))
            for row in range(3)
        )

    def to_dict(self):
        return dict(
            units=self.units,
            coordinates=self.coordinates,
            to_canonical=list(self.to_canonical),
        )

    @classmethod
    def from_dict(cls, d):
        record(d, ("units", "coordinates", "to_canonical"))
        return cls(**d)


@dataclass(frozen=True)
class Artifact:
    """An immutable output and its consumed artifact editions.

    Path is relative to the producer's explicit source/output root. Clock and
    coordinate declarations remain metadata until a domain validator proves them.
    """

    key: ArtifactKey
    path: str
    role: str
    format: str
    parents: tuple[ArtifactKey, ...] = ()
    clock: ArtifactClock | None = None
    space: CoordinateFrame | None = None
    coverage_policy: str = "full"
    root: str = "project"

    def __post_init__(self):
        if not isinstance(self.key, ArtifactKey):
            raise ValueError("Expected artifact key")
        if len(self.parents) > 128:
            raise ValueError("Parent budget exceeded")
        relative_path(self.path)
        text(self.role)
        text(self.format)
        if not isinstance(self.parents, (tuple, list)) or not all(
            isinstance(p, ArtifactKey) for p in self.parents
        ):
            raise ValueError("Expected parent artifact keys")
        object.__setattr__(self, "parents", tuple(self.parents))
        if self.root not in ("project", "build"):
            raise ValueError("Unknown producer artifact root")
        if self.coverage_policy not in ("full", "overlap"):
            raise ValueError("Unknown parent coverage policy")
        if self.clock is not None and not isinstance(self.clock, ArtifactClock):
            raise ValueError("Expected artifact clock")
        if self.space is not None and not isinstance(self.space, CoordinateFrame):
            raise ValueError("Expected coordinate mapping")

    def to_dict(self):
        return dict(
            key=self.key.to_dict(),
            path=self.path,
            role=self.role,
            format=self.format,
            parents=[p.to_dict() for p in self.parents],
            clock=self.clock.to_dict() if self.clock else None,
            space=self.space.to_dict() if self.space else None,
            coverage_policy=self.coverage_policy,
            root=self.root,
        )

    @classmethod
    def from_dict(cls, d):
        record(
            d,
            (
                "key",
                "path",
                "role",
                "format",
                "parents",
                "clock",
                "space",
                "coverage_policy",
                "root",
            ),
        )
        if not isinstance(d["parents"], list) or len(d["parents"]) > 128:
            raise ValueError("Parent budget exceeded")
        return cls(
            ArtifactKey.from_dict(d["key"]),
            d["path"],
            d["role"],
            d["format"],
            tuple(ArtifactKey.from_dict(p) for p in d["parents"]),
            ArtifactClock.from_dict(d["clock"]) if d["clock"] is not None else None,
            CoordinateFrame.from_dict(d["space"]) if d["space"] is not None else None,
            d["coverage_policy"],
            d["root"],
        )


@dataclass(frozen=True)
class Handoff:
    """Self-contained bounded ancestor graph; owner return is not a graph cycle."""

    roots: tuple[ArtifactKey, ...]
    artifacts: tuple[Artifact, ...]
    adapter: str | None = None

    def __post_init__(self):
        if (
            not isinstance(self.roots, (tuple, list))
            or not 0 < len(self.roots) <= 128
            or not all(isinstance(v, ArtifactKey) for v in self.roots)
        ):
            raise ValueError("Invalid handoff roots")
        if (
            not isinstance(self.artifacts, (tuple, list))
            or not 0 < len(self.artifacts) <= 1024
            or not all(isinstance(v, Artifact) for v in self.artifacts)
        ):
            raise ValueError("Invalid handoff graph")
        if len({key.identity for key in self.roots}) != len(self.roots):
            raise ValueError("Duplicate handoff roots")
        object.__setattr__(self, "roots", tuple(self.roots))
        object.__setattr__(self, "artifacts", tuple(self.artifacts))
        if self.adapter is not None:
            text(self.adapter)

    def validate(self):
        nodes = {}
        for node in self.artifacts:
            if node.key.identity in nodes:
                raise ValueError("Duplicate or conflicting artifact identity")
            nodes[node.key.identity] = node
        visited = set()
        coverage = []

        def visit(key, stack):
            if len(stack) > 64:
                raise ValueError("Handoff ancestry depth exceeded")
            if key.identity in stack:
                raise ValueError("Artifact edition cycle")
            node = nodes.get(key.identity)
            if node is None or node.key != key:
                raise ValueError("Missing parent or mismatched artifact hash")
            if key.identity in visited:
                return
            for parent_key in node.parents:
                visit(parent_key, stack + (key.identity,))
                parent = nodes[parent_key.identity]
                if node.clock and parent.clock:
                    if node.clock.timeline != parent.clock.timeline:
                        raise ValueError("Explicit shared timeline mapping required")
                    a, b = node.clock.interval
                    c, d = parent.clock.interval
                    if max(a, c) >= min(b, d):
                        raise ValueError(
                            "Parent and output timeline extents do not overlap"
                        )
                    complete = c <= a and b <= d
                    if not complete and node.coverage_policy == "full":
                        raise ValueError(
                            "Parent does not cover required output interval"
                        )
                    coverage.append(
                        dict(
                            artifact=node.key.id,
                            parent=parent.key.id,
                            coverage="full" if complete else "partial",
                        )
                    )
            visited.add(key.identity)

        for key in self.roots:
            visit(key, ())
        if len(visited) != len(nodes):
            raise ValueError("Handoff contains unrelated artifact disclosures")
        return coverage

    def to_dict(self):
        return dict(
            schema="production.handoff/1",
            roots=[k.to_dict() for k in self.roots],
            artifacts=[a.to_dict() for a in self.artifacts],
            adapter=self.adapter,
        )

    @classmethod
    def from_dict(cls, d):
        record(d, ("schema", "roots", "artifacts", "adapter"))
        if (
            d["schema"] != "production.handoff/1"
            or not isinstance(d["roots"], list)
            or not isinstance(d["artifacts"], list)
        ):
            raise ValueError("Unsupported handoff schema")
        if len(d["roots"]) > 128 or len(d["artifacts"]) > 1024:
            raise ValueError("Handoff graph budget exceeded")
        result = cls(
            tuple(ArtifactKey.from_dict(k) for k in d["roots"]),
            tuple(Artifact.from_dict(a) for a in d["artifacts"]),
            d["adapter"],
        )
        result.validate()
        return result
