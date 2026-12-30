"""Internal fixed-topology proposal accommodation with explicit target handles.

NumPy supplies the geometry and independent feasibility assessment. A caller may
use these objective/constraint callbacks with a bounded numerical optimizer.
There is no default optimizer, pressure reduction, topology edit, collision
certificate or public brush-policy API. Coordinates and correction caps are m.
"""

import numpy as np


def _skew(v):
    result = np.zeros((len(v), 3, 3))
    result[:, 0, 1] = -v[:, 2]
    result[:, 0, 2] = v[:, 1]
    result[:, 1, 0] = v[:, 2]
    result[:, 1, 2] = -v[:, 0]
    result[:, 2, 0] = -v[:, 1]
    result[:, 2, 1] = v[:, 0]
    return result


def _interior_ball_coordinates(problem, parameters):
    """Map finite 3D parameters into open correction balls, with exact Jacobian.

    This numerical search parameterization does not reach the cap at finite
    parameters. It cannot certify infeasibility of the closed-ball problem.
    """
    u = np.asarray(parameters, float)
    if u.shape != (problem.dimension,) or not np.isfinite(u).all():
        raise ValueError("Invalid correction-ball parameters")
    u = u.reshape(-1, 3)
    square = np.sum(u * u, axis=1)
    if not np.isfinite(square).all():
        raise ValueError("Correction-ball parameter overflow")
    denominator = np.sqrt(1 + square)
    ratio = problem.caps[problem.free] / problem.scale
    z = ratio[:, None] * u / denominator[:, None]
    derivative = ratio[:, None, None] * (
        np.eye(3)[None, :, :] / denominator[:, None, None]
        - u[:, :, None] * u[:, None, :] / denominator[:, None, None] ** 3
    )
    return z.ravel(), derivative


class _AccommodationProblem:
    """Capture a local triangle patch plus its complete touched-edge halo.

    ``requested`` is a frozen full-strength proposal. Outside ``correction_caps``
    the proposal remains exact; genuine holds must be declared separately and
    already unchanged in that proposal. Core IDs retain their requested 3D
    positions. Fixed row-normalized response weights retain band means within
    ``response_tolerance_m``. Corrections, not surface positions, are regularized.

    Variables are 3D corrections divided by ``maximum_correction_m``. All trials
    retain orientation/area, relative triangle quality, declared edge turning,
    correction bounds and cumulative movement from ``motion_origin`` (default
    ``original``). Optional ``quality_reference`` freezes orientation, relative
    quality and default turn baselines across substeps/strokes without changing
    the current input, requested response or protected targets. Optional
    ``edge_turn_limits`` contains unique canonical endpoint/absolute-degree
    triples, validated against actual constrained edges, never positional rows.
    All reference arrays are independently copied. Original poor
    triangles are not certified good by a relative-quality bound. Degenerate
    trial geometry raises ValueError; no regularized normal hides it.

    The default unknown-point allowance is 300; an explicit allowance up to 768
    admits larger instances of the same equations. Context remains limited to
    2048 points and 2048 triangles. Before dense matrix allocation, exact row and
    column counts must fit ``maximum_working_bytes`` (at most 512 MiB). The
    conservative estimate reserves six dense Jacobians, the smoothing matrix,
    and 16 MiB of geometric scratch; it is not a process peak-memory guarantee.
    """

    def __init__(
        self,
        original,
        requested,
        faces,
        correction_caps,
        *,
        core_ids=(),
        protected_ids=(),
        response_weights=(),
        response_tolerance_m=5e-5,
        maximum_correction_m=0.0025,
        maximum_motion_m=0.02,
        minimum_oriented_area_ratio=0.2,
        minimum_quality_ratio=0.5,
        maximum_turn_increase_degrees=2.0,
        turn_floor_degrees=25.0,
        intentional_edges=(),
        smoothness=0.1,
        quality_reference=None,
        motion_origin=None,
        edge_turn_limits=(),
        maximum_variable_vertices=300,
        face_quality_floors=None,
        maximum_working_bytes=512 * 1024 * 1024,
    ):
        self.original = np.array(original, dtype=float, copy=True)
        self.requested = np.array(requested, dtype=float, copy=True)
        self.quality_reference = np.array(
            original if quality_reference is None else quality_reference,
            dtype=float,
            copy=True,
        )
        self.motion_origin = np.array(
            original if motion_origin is None else motion_origin, dtype=float, copy=True
        )
        raw_faces = np.asarray(faces)
        if raw_faces.dtype.kind not in "iu":
            raise ValueError("Triangle IDs must be integers")
        self.faces = raw_faces.astype(int, copy=True)
        self.caps = np.array(correction_caps, dtype=float, copy=True)
        n = len(self.original)
        if (
            self.original.shape != (n, 3)
            or self.quality_reference.shape != (n, 3)
            or self.motion_origin.shape != (n, 3)
            or self.requested.shape != (n, 3)
            or self.caps.shape != (n,)
            or self.faces.ndim != 2
            or self.faces.shape[1] != 3
            or not len(self.faces)
            or n > 2048
            or len(self.faces) > 2048
            or np.any(self.faces < 0)
            or np.any(self.faces >= n)
            or not np.isfinite(self.original).all()
            or not np.isfinite(self.quality_reference).all()
            or not np.isfinite(self.motion_origin).all()
            or not np.isfinite(self.requested).all()
            or not np.isfinite(self.caps).all()
        ):
            raise ValueError("Invalid or over-budget accommodation patch")
        scalars = [
            response_tolerance_m,
            maximum_correction_m,
            maximum_motion_m,
            minimum_oriented_area_ratio,
            minimum_quality_ratio,
            maximum_turn_increase_degrees,
            turn_floor_degrees,
            smoothness,
        ]
        if (
            not np.isfinite(scalars).all()
            or min(scalars[:5]) <= 0
            or not 0 < minimum_oriented_area_ratio <= 1
            or not 0 < minimum_quality_ratio <= 1
            or not 0 <= maximum_turn_increase_degrees < 180
            or not 0 < turn_floor_degrees < 180
            or smoothness < 0
            or np.any(self.caps < 0)
            or np.any(self.caps > maximum_correction_m)
        ):
            raise ValueError("Invalid accommodation policy")
        self.core = self._ids(core_ids, n)
        self.protected = self._ids(protected_ids, n)
        if np.any(
            self.requested[list(self.protected)] != self.original[list(self.protected)]
        ):
            raise ValueError("Proposal moved genuinely protected points")
        self.caps[list(self.core)] = 0
        self.caps[list(self.protected)] = 0
        self.free = np.flatnonzero(self.caps > 0)
        if (
            type(maximum_variable_vertices) is not int
            or not 1 <= maximum_variable_vertices <= 768
        ):
            raise ValueError("Invalid accommodation variable allowance")
        if len(self.free) > maximum_variable_vertices:
            raise ValueError("Accommodation variable budget exceeded")
        self.lookup = np.full(n, -1, int)
        self.lookup[self.free] = np.arange(len(self.free))
        self.dimension = 3 * len(self.free)
        self.scale = float(maximum_correction_m)
        self.maximum_motion = float(maximum_motion_m)
        self.orientation_floor = float(minimum_oriented_area_ratio)
        self.quality_floor = float(minimum_quality_ratio)
        self.quality_floors = (
            np.full(len(self.faces), float(minimum_quality_ratio))
            if face_quality_floors is None
            else np.array(face_quality_floors, dtype=float, copy=True)
        )
        if (
            self.quality_floors.shape != (len(self.faces),)
            or not np.isfinite(self.quality_floors).all()
            or np.any(self.quality_floors <= 0)
            or np.any(self.quality_floors > 1)
        ):
            raise ValueError("Invalid captured face quality floors")
        self.quality_floors.flags.writeable = False
        self.response_tolerance = float(response_tolerance_m)
        self.weights = np.asarray(response_weights, dtype=float)
        if self.weights.size == 0:
            self.weights = np.zeros((0, n))
        if (
            self.weights.ndim != 2
            or self.weights.shape[1] != n
            or self.weights.shape[0] > 8
            or not np.isfinite(self.weights).all()
            or np.any(self.weights < 0)
            or not np.allclose(self.weights.sum(1), 1, atol=1e-12, rtol=0)
        ):
            raise ValueError("Response weights must be fixed normalized rows")
        self.weights = self.weights.copy()
        owners = {}
        for i, f in enumerate(self.faces):
            if len(set(map(int, f))) != 3:
                raise ValueError("Repeated triangle vertex")
            for a, b in zip(f, np.roll(f, -1), strict=True):
                owners.setdefault(tuple(sorted((int(a), int(b)))), []).append(i)
        intentional = {tuple(sorted(map(int, e))) for e in intentional_edges}
        if not intentional <= set(owners):
            raise ValueError("Unknown intentional crease")
        if (
            type(maximum_working_bytes) is not int
            or not 1 <= maximum_working_bytes <= 512 * 1024 * 1024
        ):
            raise ValueError("Invalid accommodation working memory allowance")
        pair_count = sum(
            len(slots) == 2 and edge not in intentional
            for edge, slots in owners.items()
        )
        row_count = 2 * len(self.faces) + pair_count + len(self.free) + n + 6 * len(self.weights)
        dense_bytes = row_count * self.dimension * 8
        working_bytes = 6 * dense_bytes + len(self.free) ** 2 * 8 + 16 * 1024 * 1024
        self.allocation = dict(
            unknown_points=len(self.free),
            scalar_unknowns=self.dimension,
            constraint_rows=row_count,
            dense_jacobian_bytes=dense_bytes,
            estimated_working_bytes=working_bytes,
            maximum_working_bytes=maximum_working_bytes,
        )
        if working_bytes > maximum_working_bytes:
            raise ValueError("Accommodation working memory budget exceeded")
        changed = np.zeros(n, dtype=bool)
        changed[self.free] = True
        touched = changed[self.faces].any(1)
        pairs = []
        edges = []
        self.H = np.eye(len(self.free))
        for edge, slots in owners.items():
            if len(slots) > 2:
                raise ValueError("Nonmanifold accommodation patch")
            if len(slots) == 1 and touched[slots[0]]:
                raise ValueError("Incomplete touched-edge halo")
            if len(slots) == 2 and edge not in intentional:
                pairs.append(slots)
                edges.append(edge)
            i, j = self.lookup[list(edge)]
            if i >= 0:
                self.H[i, i] += smoothness
            if j >= 0:
                self.H[j, j] += smoothness
            if i >= 0 and j >= 0:
                self.H[i, j] -= smoothness
                self.H[j, i] -= smoothness
        self.pairs = np.array(pairs, int).reshape(-1, 2)
        self.edges = np.array(edges, int).reshape(-1, 2)
        _, self.n0, self.area0, _, self.quality0 = self._geometry(
            self.quality_reference
        )
        self.den0 = self.area0**2
        self.unit0 = self.n0 / self.area0[:, None]
        p = self.pairs
        cosine = np.einsum("ij,ij->i", self.unit0[p[:, 0]], self.unit0[p[:, 1]])
        before = np.degrees(np.arccos(np.clip(cosine, -1, 1)))
        self.turn_limits = np.minimum(
            180, np.maximum(turn_floor_degrees, before + maximum_turn_increase_degrees)
        )
        lookup = {tuple(edge): i for i, edge in enumerate(self.edges)}
        seen = set()
        for a, b, limit in edge_turn_limits:
            edge = tuple(sorted((a, b)))
            if (
                type(a) is not int
                or type(b) is not int
                or edge not in lookup
                or edge in seen
                or not np.isfinite(limit)
                or not 0 < limit < 180
            ):
                raise ValueError("Invalid captured edge turn limit")
            seen.add(edge)
            self.turn_limits[lookup[edge]] = limit
        self.cosine_limits = np.cos(np.radians(self.turn_limits))
        self.cosine_scale = np.maximum(1 - self.cosine_limits, 1e-8)
        for value in [
            self.original,
            self.quality_reference,
            self.motion_origin,
            self.requested,
            self.faces,
            self.caps,
            self.free,
            self.lookup,
            self.weights,
            self.H,
        ]:
            value.flags.writeable = False

    @staticmethod
    def _ids(values, count):
        result = tuple(values)
        if any(type(i) is not int or not 0 <= i < count for i in result):
            raise ValueError("Invalid accommodation selection")
        return tuple(sorted(set(result)))

    def positions(self, z):
        z = np.asarray(z, float)
        if z.shape != (self.dimension,) or not np.isfinite(z).all():
            raise ValueError("Invalid accommodation variables")
        q = self.requested.copy()
        q[self.free] += self.scale * z.reshape(-1, 3)
        return q

    def objective(self, z):
        x = np.asarray(z).reshape(-1, 3)
        return 0.5 * float(np.sum(x * (self.H @ x)))

    def objective_gradient(self, z):
        return (self.H @ np.asarray(z).reshape(-1, 3)).ravel()

    def _geometry(self, points):
        t = points[self.faces]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = np.linalg.norm(n, axis=1)
        square_sum = np.sum((np.roll(t, -1, axis=1) - t) ** 2, axis=(1, 2))
        if not np.isfinite(n).all() or np.any(area <= 0) or np.any(square_sum <= 0):
            raise ValueError("Degenerate accommodation trial")
        return t, n, area, square_sum, 2 * np.sqrt(3) * area / square_sum

    def _scatter(self, blocks, faces):
        rows = len(faces)
        result = np.zeros((rows, self.dimension))
        for c in range(3):
            ids = self.lookup[faces[:, c]]
            active = np.flatnonzero(ids >= 0)
            np.add.at(
                result,
                (active[:, None], 3 * ids[active, None] + np.arange(3)),
                self.scale * blocks[active, c],
            )
        return result

    def evaluate(self, z, *, jacobian=False):
        q = self.positions(z)
        t, n, area, square_sum, quality = self._geometry(q)
        unit = n / area[:, None]
        p = self.pairs
        cosine = np.einsum("ij,ij->i", unit[p[:, 0]], unit[p[:, 1]])
        orientation = np.einsum("ij,ij->i", n, self.n0) / self.den0
        motion = q - self.motion_origin
        response = self.weights @ (q - self.requested)
        variables = np.asarray(z).reshape(-1, 3)
        cap_ratio = self.caps[self.free] / self.scale
        values = [
            orientation - self.orientation_floor,
            quality / self.quality0 - self.quality_floors,
            (cosine - self.cosine_limits) / self.cosine_scale,
            1 - np.sum(variables**2, axis=1) / cap_ratio**2,
            1 - np.sum(motion**2, axis=1) / self.maximum_motion**2,
            1 - response.ravel() / self.response_tolerance,
            1 + response.ravel() / self.response_tolerance,
        ]
        result = np.concatenate(values)
        if not jacobian:
            return result
        u = t[:, 1] - t[:, 0]
        w = t[:, 2] - t[:, 0]
        dn = np.stack([_skew(w - u), -_skew(w), _skew(u)], axis=1)
        d_orientation = (
            np.einsum("fi,fcij->fcj", self.n0, dn) / self.den0[:, None, None]
        )
        d_area = np.einsum("fi,fcij->fcj", unit, dn)
        d_sum = 2 * (2 * t - np.roll(t, 1, axis=1) - np.roll(t, -1, axis=1))
        d_quality = (
            2
            * np.sqrt(3)
            * (d_area * square_sum[:, None, None] - area[:, None, None] * d_sum)
            / square_sum[:, None, None] ** 2
        )
        d_quality /= self.quality0[:, None, None]
        project = (np.eye(3)[None, :, :] - unit[:, :, None] * unit[:, None, :]) / area[
            :, None, None
        ]
        d_unit = np.einsum("fij,fcjk->fcik", project, dn)
        left = (
            np.einsum("fi,fcij->fcj", unit[p[:, 1]], d_unit[p[:, 0]])
            / self.cosine_scale[:, None, None]
        )
        right = (
            np.einsum("fi,fcij->fcj", unit[p[:, 0]], d_unit[p[:, 1]])
            / self.cosine_scale[:, None, None]
        )
        j_turn = self._scatter(left, self.faces[p[:, 0]]) + self._scatter(
            right, self.faces[p[:, 1]]
        )
        j_cap = np.zeros((len(self.free), self.dimension))
        j_cap[
            np.arange(len(self.free))[:, None],
            3 * np.arange(len(self.free))[:, None] + np.arange(3),
        ] = -2 * variables / cap_ratio[:, None] ** 2
        j_motion = np.zeros((len(q), self.dimension))
        j_motion[
            self.free[:, None], 3 * np.arange(len(self.free))[:, None] + np.arange(3)
        ] = -2 * self.scale * motion[self.free] / self.maximum_motion**2
        j_response = np.zeros((3 * len(self.weights), self.dimension))
        for c in range(3):
            j_response[
                3 * np.arange(len(self.weights))[:, None] + c,
                3 * np.arange(len(self.free))[None, :] + c,
            ] = self.scale * self.weights[:, self.free] / self.response_tolerance
        return result, np.vstack(
            [
                self._scatter(d_orientation, self.faces),
                self._scatter(d_quality, self.faces),
                j_turn,
                j_cap,
                j_motion,
                -j_response,
                j_response,
            ]
        )

    def assess(self, z, *, feasibility_tolerance=1e-7):
        """Recompute primal geometry/intent; no optimizer or collision claim."""
        values = self.evaluate(z)
        q = self.positions(z)
        correction = q - self.requested
        return dict(
            feasible=bool(values.min(initial=0) >= -feasibility_tolerance),
            minimum_constraint=float(values.min(initial=0)),
            maximum_correction_m=float(np.linalg.norm(correction, axis=1).max()),
            maximum_motion_m=float(
                np.linalg.norm(q - self.motion_origin, axis=1).max()
            ),
            maximum_core_error_m=float(
                np.linalg.norm(correction[list(self.core)], axis=1).max(initial=0)
            ),
            maximum_response_error_m=float(
                abs(self.weights @ correction).max(initial=0)
            ),
            protected_exact=bool(
                np.array_equal(
                    q[list(self.protected)], self.original[list(self.protected)]
                )
            ),
            outside_correction_exact=bool(
                np.array_equal(q[self.caps == 0], self.requested[self.caps == 0])
            ),
        )
