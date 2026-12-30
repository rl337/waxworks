"""Immutable lateral brush footprints, independent of depth and stroke strength."""

import math
from abc import ABC, abstractmethod
from bisect import bisect_right
from dataclasses import dataclass

from waxworks.models.mesh_transform import _finite_number


class BrushHead(ABC):
    """A dimensionless lateral footprint for explicitly framed Clay Strips.

    Coordinates u,v are tangent/bitangent distances divided by the stroke's
    unchanged nominal radius. support_extent bounds their Euclidean distance.
    Depth, pressure, displacement and plane estimation belong to the stroke.
    These heads do not change legacy strokes or perform viewport interpretation.
    """

    @property
    @abstractmethod
    def support_extent(self):
        """Return a finite conservative lateral radius in nominal-radius units."""

    @abstractmethod
    def influence(self, u, v):
        """Return lateral influence in[0,1]; reject nonfinite coordinates."""

    @abstractmethod
    def to_dict(self):
        """Return an independent JSON-ready head record, without mesh or services."""

    @staticmethod
    def from_dict(record):
        """Restore a supported head; invalid type, fields or parameters reject."""
        if type(record) is not dict or set(record) != {"type", "parameters"}:
            raise ValueError("Expected brush head record")
        cls = next(
            (
                c
                for c in (RoundedSquareBrushHead, GaussianBrushHead)
                if c.__name__ == record["type"]
            ),
            None,
        )
        if cls is None or type(record["parameters"]) is not dict:
            raise ValueError("Unsupported brush head")
        try:
            return cls(**record["parameters"])
        except TypeError as exc:
            raise ValueError("Invalid brush head parameters") from exc


def _coordinates(u, v):
    if not _finite_number(u) or not _finite_number(v):
        raise ValueError("Brush coordinates must be finite")


@dataclass(frozen=True)
class RoundedSquareBrushHead(BrushHead):
    """A square with circular corner arcs and a full-influence inner square.

    roundness is the arc radius/half-width in(0,1]. radial_samples is an immutable
    piecewise-linear edge-distance curve, bounded to1025samples, from(0,1) to
    (1,0). Its distance is0 throughout the inner square and1 at the outer edge.
    The default linear curve is an explicit native choice, not a vendor preset.

    >>> from waxworks.mesh import RoundedSquareBrushHead
    >>> RoundedSquareBrushHead().influence(0, 0)
    1.0
    """

    roundness: float = 0.18
    radial_samples: tuple = ((0.0, 1.0), (1.0, 0.0))

    def __post_init__(self):
        if not _finite_number(self.roundness) or not 0 < self.roundness <= 1:
            raise ValueError("Roundness must be in(0,1]")
        try:
            samples = tuple(tuple(p) for p in self.radial_samples)
        except TypeError as exc:
            raise ValueError("Expected radial samples") from exc
        if (
            not 2 <= len(samples) <= 1025
            or any(len(p) != 2 for p in samples)
            or any(not _finite_number(v) for p in samples for v in p)
            or samples[0] != (0, 1)
            or samples[-1] != (1, 0)
            or any(not 0 <= y <= 1 for x, y in samples)
            or any(a[0] >= b[0] for a, b in zip(samples, samples[1:]))
        ):
            raise ValueError("Expected bounded0..1 radial sample table")
        object.__setattr__(self, "radial_samples", samples)

    @property
    def support_extent(self):
        """Return sqrt(2), including square corners outside the nominal circle."""
        return math.sqrt(2)

    def influence(self, u, v):
        """Evaluate the rounded square; return zero outside its full boundary."""
        _coordinates(u, v)
        inner = 1 - self.roundness
        distance = (
            math.hypot(max(0, abs(u) - inner), max(0, abs(v) - inner)) / self.roundness
        )
        if distance >= 1:
            return 0.0
        j = bisect_right(self.radial_samples, (distance, math.inf))
        a, b = self.radial_samples[j - 1], self.radial_samples[j]
        return a[1] + (b[1] - a[1]) * (distance - a[0]) / (b[0] - a[0])

    def to_dict(self):
        """Serialize roundness and a fresh copy of the explicit edge curve."""
        return dict(
            type=type(self).__name__,
            parameters=dict(
                roundness=self.roundness,
                radial_samples=[list(p) for p in self.radial_samples],
            ),
        )


@dataclass(frozen=True)
class GaussianBrushHead(BrushHead):
    """Circular Gaussian with a C1 finite tail; nominal radius keeps its meaning.

    sigma_ratio is sigma/nominal-radius, default.5: the nominal radius is2sigma.
    cutoff_sigma defaults3, giving lateral support1.5times nominal radius.
    taper_sigma defaults.5. Weight is exp(-r²/(2sigma²)) times a cubic smoothstep
    taper from1 to0 over the last taper_sigma units before cutoff_sigma. Value
    and first radial derivative vanish at the cutoff. This is an opt-in native
    alternative, not the tutorial's rounded-square tip or a Blender preset.
    All parameters are finite positive; cutoff_sigma is in(1,8], sigma_ratio
    in(0,2], and taper_sigma is strictly less than cutoff_sigma.

    >>> from waxworks.mesh import GaussianBrushHead
    >>> GaussianBrushHead().support_extent
    1.5
    >>> GaussianBrushHead().influence(1.5, 0)
    0.0
    """

    sigma_ratio: float = 0.5
    cutoff_sigma: float = 3.0
    taper_sigma: float = 0.5

    def __post_init__(self):
        if (
            any(
                not _finite_number(x)
                for x in (self.sigma_ratio, self.cutoff_sigma, self.taper_sigma)
            )
            or not 0 < self.sigma_ratio <= 2
            or not 1 < self.cutoff_sigma <= 8
            or not 0 < self.taper_sigma < self.cutoff_sigma
        ):
            raise ValueError("Invalid Gaussian width or finite taper")

    @property
    def support_extent(self):
        """Return the exact lateral cutoff/nominal-radius ratio."""
        return self.sigma_ratio * self.cutoff_sigma

    def influence(self, u, v):
        """Return the Gaussian times its smooth tail taper, or zero at cutoff."""
        _coordinates(u, v)
        r = math.hypot(u, v) / self.sigma_ratio
        if r >= self.cutoff_sigma:
            return 0.0
        q = min(1.0, (self.cutoff_sigma - r) / self.taper_sigma)
        return math.exp(-0.5 * r * r) * q * q * (3 - 2 * q)

    def to_dict(self):
        """Serialize explicit width, cutoff and taper, without changing radius."""
        return dict(
            type=type(self).__name__,
            parameters=dict(
                sigma_ratio=self.sigma_ratio,
                cutoff_sigma=self.cutoff_sigma,
                taper_sigma=self.taper_sigma,
            ),
        )
