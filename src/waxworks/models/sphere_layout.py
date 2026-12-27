"""Captured coordinate-layout strategies for shared cube-boundary sphere topology."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from math import hypot, isfinite, sqrt


class QuadSphereLayout(ABC):
    """Trusted CPU extension point for cube-boundary vertex distribution.

    snapshot() returns an independently captured deterministic immutable strategy;
    built-in frozen strategies return themselves. unit_point maps a finite point
    on the [-1,1] cube boundary to a finite unit-sphere point. It changes neither
    connectivity nor logical IDs. Callers supplying custom implementations own
    these obligations; typing is not a sandbox. Persistence supports only the two
    explicit built-ins; arbitrary callbacks/class names are never serialized.
    GPU execution/batch kernels are not implied by this CPU interface. Arbitrary
    custom Python code is not preemptible; operation budgets are cooperative,
    not a strict time bound on user callbacks.
    """

    @abstractmethod
    def snapshot(self) -> "QuadSphereLayout":
        """Capture immutable evaluation state without coordinates or side effects."""
        raise NotImplementedError

    @abstractmethod
    def unit_point(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        """Evaluate one cube-boundary point; return dimensionless unit XYZ."""
        raise NotImplementedError


def _boundary(x, y, z):
    if (
        not all(
            isinstance(v, (int, float))
            and not isinstance(v, bool)
            and abs(v) <= 1
            and isfinite(v)
            for v in (x, y, z)
        )
        or max(abs(x), abs(y), abs(z)) != 1
    ):
        raise ValueError("Layout input must lie on the finite unit cube boundary")


@dataclass(frozen=True)
class RadialCubeLayout(QuadSphereLayout):
    """Normalize regular cube-grid rays; preserves the legacy radial recipe.

    >>> from waxworks.models import RadialCubeLayout
    >>> RadialCubeLayout().unit_point(1, 0, 0)
    (1.0, 0.0, 0.0)
    """

    def snapshot(self) -> QuadSphereLayout:
        """Return this immutable stateless strategy; no coordinate allocation."""
        return self

    def unit_point(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        """Radially normalize a cube-boundary point; invalid input raises ValueError."""
        _boundary(x, y, z)
        length = hypot(x, y, z)
        return x / length, y / length, z / length


@dataclass(frozen=True)
class SpherifiedCubeLayout(QuadSphereLayout):
    """Analytical cube-to-sphere map with a different spacing distribution.

    Each component a uses a*sqrt(1-b²/2-c²/2+b²c²/3). On the cube boundary
    squared output length is one. This is an original mathematical layout choice,
    not a claim to recover Blender's prepared tutorial template. No subdivision,
    GPU execution, area-uniformity or planar-quad guarantee is implied.

    >>> from waxworks.models import SpherifiedCubeLayout
    >>> SpherifiedCubeLayout().unit_point(1, 0, 0)
    (1.0, 0.0, 0.0)
    """

    def snapshot(self) -> QuadSphereLayout:
        """Return this immutable stateless strategy; no coordinate allocation."""
        return self

    def unit_point(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        """Map one cube-boundary point; invalid input raises ValueError."""
        _boundary(x, y, z)
        p = (x, y, z)
        return tuple(
            p[i]
            * sqrt(
                1
                - p[(i + 1) % 3] ** 2 / 2
                - p[(i + 2) % 3] ** 2 / 2
                + p[(i + 1) % 3] ** 2 * p[(i + 2) % 3] ** 2 / 3
            )
            for i in range(3)
        )


def _layout_record(layout):
    if type(layout) is RadialCubeLayout:
        return {"kind": "radial-cube/1"}
    if type(layout) is SpherifiedCubeLayout:
        return {"kind": "spherified-cube/1"}
    raise ValueError(
        "Unsupported layout persistence; custom Python strategies are not serialized"
    )


def _load_layout(record):
    if type(record) is dict and set(record) == {"kind"}:
        if record["kind"] == "radial-cube/1":
            return RadialCubeLayout()
        if record["kind"] == "spherified-cube/1":
            return SpherifiedCubeLayout()
    raise ValueError("Unsupported versioned quad-sphere layout")
