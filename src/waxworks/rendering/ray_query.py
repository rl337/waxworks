"""Bounded primary traversal and independent exhaustive replay on packed geometry."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, sqrt
from struct import unpack_from

from waxworks.environment.mesh_motion import MeshInterval
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.rendering.moving_geometry import RayGeometry
from waxworks.rendering.render_contract import RenderStopped

_Point = tuple[float, float, float]


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def _cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


@dataclass(frozen=True)
class Ray:
    """World-space origin in metres, unit direction and closed distance interval.

    >>> from waxworks.rendering.ray_query import Ray
    >>> Ray((0,0,0), (0,1,0)).far
    1.0
    """

    origin: _Point
    direction: _Point
    near: float = 1e-7
    far: float = 1.0

    def __post_init__(self):
        if (
            len(self.origin) != 3
            or len(self.direction) != 3
            or not all(
                map(isfinite, (*self.origin, *self.direction, self.near, self.far))
            )
            or not 0 <= self.near < self.far
            or abs(_dot(self.direction, self.direction) - 1) > 1e-6
        ):
            raise ValueError("Expected a finite unit ray and ordered metre bounds")


@dataclass(frozen=True)
class Hit:
    """Original triangle index and nearest distance in metres."""

    primitive: int
    distance: float


@dataclass(frozen=True)
class Candidate:
    """Fast traversal decision with numerical warning flags, including risky misses."""

    hit: Hit | None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class Verification:
    """Replay policy. The cap counts triangles per ray, including audited misses."""

    audit_misses: bool = False
    audit_all: bool = False
    max_triangles: int = 4096

    def __post_init__(self):
        if (
            type(self.max_triangles) is not int
            or not 1 <= self.max_triangles <= 100_000
        ):
            raise ValueError("Exact verification budget must be 1..100000 triangles")


@dataclass(frozen=True)
class Decision:
    """Resolved hit, original candidate, reasons and exact triangle count."""

    hit: Hit | None
    candidate: Candidate
    reasons: tuple[str, ...]
    exact_tests: int


class MotionSampler:
    """Replaceable simulation step for a single authored shutter instant."""

    def sample(self, motion: MeshInterval, seconds: float) -> tuple[Mesh, ...]:
        """Interpolate meshes at absolute seconds, rejecting out-of-range times."""
        return motion.sample(seconds)


class GeometryBuilder:
    """Build immutable snapshots and refit compatible connectivity."""

    def prepare(
        self, meshes: tuple[Mesh, ...], previous: RayGeometry | None
    ) -> RayGeometry:
        """Validate and pack meshes in input order without mutating previous."""
        return RayGeometry.sample(meshes, previous)


def _overlaps(node, ray):
    low, high = ray.near, ray.far
    for i, d in enumerate(ray.direction):
        origin = ray.origin[i]
        if not d:
            if not node[i] <= origin <= node[i + 3]:
                return False
            continue
        a, b = (node[i] - origin) / d, (node[i + 3] - origin) / d
        low, high = max(low, min(a, b)), min(high, max(a, b))
        if low > high:
            return False
    return True


def _triangle(pose, i):
    v = unpack_from("<9f", pose.vertices, 36 * i)
    return v[:3], v[3:6], v[6:]


class Traversal:
    """CPU reference for the fast path. Warning thresholds only trigger replay."""

    def trace(self, pose: RayGeometry, ray: Ray) -> Candidate:
        """Visit intersected BVH leaves and flag uncertain triangle decisions."""
        flags = set()
        best = None
        index = 0
        while index < len(pose.nodes):
            node = pose.nodes[index]
            escape, start, count = node[6:]
            if not _overlaps(node, ray):
                index = escape
                continue
            index += 1
            for i in pose.order[start : start + count]:
                a, b, c = _triangle(pose, i)
                e, f = _sub(b, a), _sub(c, a)
                normal = _cross(e, f)
                h = _cross(ray.direction, f)
                det = _dot(e, h)
                if abs(det) <= 1e-7 * sqrt(_dot(normal, normal)):
                    flags.add("grazing")
                    continue
                s = _sub(ray.origin, a)
                q = _cross(s, e)
                u, v, t = (
                    _dot(s, h) / det,
                    _dot(ray.direction, q) / det,
                    _dot(f, q) / det,
                )
                if not all(map(isfinite, (u, v, t))):
                    flags.add("nonfinite")
                    continue
                margin = min(u, v, 1 - u - v)
                if abs(margin) <= 1e-6:
                    flags.add("edge")
                if margin < 0 or not ray.near <= t <= ray.far:
                    continue
                if best and abs(best.distance - t) <= 1e-7 * max(1, t):
                    flags.add("overlap")
                if best is None or t < best.distance:
                    best = Hit(i, t)
        return Candidate(best, tuple(sorted(flags)))


class ExactReplay:
    """Independent plane and oriented-edge test on exact packed vertex values."""

    def trace(self, pose: RayGeometry, ray: Ray) -> Hit | None:
        """Bypass BVH culling. Exact ties keep the lowest original primitive ID."""
        origin, direction = (
            tuple(map(Fraction, v)) for v in (ray.origin, ray.direction)
        )
        best = None
        for i in range(len(pose.order)):
            a, b, c = (tuple(map(Fraction, v)) for v in _triangle(pose, i))
            n = _cross(_sub(b, a), _sub(c, a))
            denom = _dot(n, direction)
            if not denom:
                continue
            t = _dot(n, _sub(a, origin)) / denom
            if not ray.near <= t <= ray.far or (best and t >= best[0]):
                continue
            point = tuple(o + d * t for o, d in zip(origin, direction, strict=True))
            if all(
                _dot(n, _cross(_sub(y, x), _sub(point, x))) >= 0
                for x, y in ((a, b), (b, c), (c, a))
            ):
                best = t, i
        return Hit(best[1], float(best[0])) if best else None


class RayResolver:
    """Verify before accepting a hit. Fail closed when replay exceeds budget."""

    def __init__(self, traversal: Traversal, replay: ExactReplay):
        self.traversal, self.replay = traversal, replay

    def resolve(self, pose: RayGeometry, ray: Ray, policy: Verification) -> Decision:
        """Apply warnings and explicit audits. Raise RenderStopped on exhausted budget."""
        candidate = self.traversal.trace(pose, ray)
        hit = candidate.hit
        reasons = list(candidate.warnings)
        if hit and (
            not 0 <= hit.primitive < len(pose.order)
            or not ray.near <= hit.distance <= ray.far
        ):
            reasons.append("invalid")
        if policy.audit_all or (policy.audit_misses and hit is None):
            reasons.append("audit")
        if not reasons:
            return Decision(hit, candidate, (), 0)
        if len(pose.order) > policy.max_triangles:
            raise RenderStopped("Exact replay triangle budget exceeded")
        return Decision(
            self.replay.trace(pose, ray), candidate, tuple(reasons), len(pose.order)
        )
