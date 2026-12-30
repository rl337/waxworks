"""Internal fixed-pose midpoint detail encoding, not a public asset format.

The caller supplies a separately qualified midpoint refinement. This module
captures its identity and retains the authored original-index positions plus
hierarchical Cartesian vector residuals. Fine topology and memberships remain
stored. No coefficient dropping, inverse subdivision, normal-map substitution,
compression, animation transport, file access or geometry repair is performed.
"""

import json
import math
from dataclasses import dataclass, replace
from hashlib import sha256

from waxworks.models.mesh_modifiers import _work
from waxworks.models.mesh_transform import _finite_number, _vector
from waxworks.models.polygon_mesh import PolygonMesh, _capture_polygon


def _midpoint(a, b):
    return tuple(x + (y - x) / 2 for x, y in zip(a, b, strict=True))


def _identity(snapshot):
    return dict(
        name=snapshot.name,
        role=snapshot.role,
        vertices=snapshot.vertices,
        faces=snapshot.faces,
        vertex_sets={name: ids.indices for name, ids in snapshot.vertex_sets},
    )


@dataclass(frozen=True)
class _EncodedMidpointDetail:
    basis_sha256: str
    coarse_positions_m: tuple
    residuals_m: tuple
    tolerance_m: float
    measured_reconstruction_error_m: float = 0.0

    def to_dict(self):
        """Return independent metadata for diagnostic persistence only."""
        return json.loads(
            json.dumps(
                dict(
                    schema="internal.midpoint-detail/1",
                    basis_sha256=self.basis_sha256,
                    coarse_positions_m=self.coarse_positions_m,
                    residuals_m=self.residuals_m,
                    tolerance_m=self.tolerance_m,
                    measured_reconstruction_error_m=self.measured_reconstruction_error_m,
                ),
                allow_nan=False,
            )
        )


@dataclass(frozen=True)
class _MidpointDetailBasis:
    _prepared: object
    source_vertex_count: int
    parents: tuple
    protected_vertices: tuple
    sha256: str

    @classmethod
    def capture(cls, source, prepared, parents, *, protected_vertices=(), budget=None):
        """Capture known refinement ancestry and exact old membership identity.

        Source/prepared are plain triangle PolygonMeshes in metres. Parents must
        cover every appended point once in allocation order, using earlier IDs.
        The caller's shared refinement action qualifies the represented surface;
        this captures point ancestry, not an independent tessellation proof.
        Invalid input raises ValueError; budget cancellation stops atomically.
        """
        budget, checkpoint = _work(budget)
        coarse = _capture_polygon(source, checkpoint, budget)
        fine = _capture_polygon(prepared, checkpoint, budget)
        n = len(coarse.vertices)
        if any(len(f) != 3 for f in coarse.faces + fine.faces):
            raise ValueError("Detail basis requires triangle surfaces")
        if (fine.name, fine.role, fine.vertex_sets) != (
            coarse.name,
            coarse.role,
            coarse.vertex_sets,
        ) or fine.vertices[:n] != coarse.vertices:
            raise ValueError("Refinement changed original coordinates or named sets")
        if type(parents) not in (tuple, list) or len(parents) != len(fine.vertices) - n:
            raise ValueError("Midpoint ancestry must cover every generated point")
        captured = []
        for index, record in enumerate(parents, n):
            if index % 256 == 0:
                checkpoint()
            if (
                type(record) not in (tuple, list)
                or len(record) != 3
                or any(type(i) is not int for i in record)
            ):
                raise ValueError("Invalid midpoint ancestry")
            i, a, b = record
            if i != index or not 0 <= a < i or not 0 <= b < i or a == b:
                raise ValueError("Midpoint ancestry must be unique and ordered")
            if fine.vertices[i] != _midpoint(fine.vertices[a], fine.vertices[b]):
                raise ValueError("Prepared point differs from captured midpoint")
            captured.append((i, a, b))
        if (
            type(protected_vertices) not in (tuple, list)
            or len(protected_vertices) > budget.max_vertices
        ):
            raise ValueError("Protected detail budget or container invalid")
        held = []
        for index, i in enumerate(protected_vertices):
            if index % 256 == 0:
                checkpoint()
            if type(i) is not int or not 0 <= i < len(fine.vertices):
                raise ValueError("Invalid protected detail ID")
            held.append(i)
        held = tuple(sorted(set(held)))
        identity = dict(
            source=_identity(coarse),
            prepared=_identity(fine),
            parents=captured,
            protected=held,
        )
        digest = sha256(
            json.dumps(identity, separators=(",", ":"), allow_nan=False).encode()
        ).hexdigest()
        checkpoint()
        return cls(fine, n, tuple(captured), held, digest)

    def _check_budget(self, budget, checkpoint):
        fine = self._prepared
        if (
            len(fine.vertices) > budget.max_vertices
            or len(fine.faces) > budget.max_faces
            or len(fine.faces) > budget.max_triangles
            or sum(len(v.indices) for _, v in fine.vertex_sets)
            > budget.max_vertex_set_memberships
        ):
            raise ValueError("Detail reconstruction budget exceeded")
        checkpoint()

    def encode(self, authored, *, tolerance_m, budget=None):
        """Encode an authored fine surface with unchanged topology/sets/held IDs.

        Generated residuals use authored parent coordinates, including generated
        parents from earlier levels. Measure the actual reconstruction error and
        reject if it exceeds the supplied positive finite metre tolerance.
        """
        budget, checkpoint = _work(budget)
        self._check_budget(budget, checkpoint)
        if not _finite_number(tolerance_m) or tolerance_m <= 0:
            raise ValueError("Positive finite reconstruction tolerance required")
        target = _capture_polygon(authored, checkpoint, budget)
        fine = self._prepared
        if (
            target.name,
            target.role,
            target.faces,
            target.vertex_sets,
            len(target.vertices),
        ) != (fine.name, fine.role, fine.faces, fine.vertex_sets, len(fine.vertices)):
            raise ValueError("Authored fine topology, identity or named sets changed")
        if any(target.vertices[i] != fine.vertices[i] for i in self.protected_vertices):
            raise ValueError("Protected authored coordinates changed")
        residual = []
        for j, (i, a, b) in enumerate(self.parents):
            if j % 256 == 0:
                checkpoint()
            midpoint = _midpoint(target.vertices[a], target.vertices[b])
            residual.append(
                _vector(
                    tuple(
                        x - y for x, y in zip(target.vertices[i], midpoint, strict=True)
                    ),
                    "detail residual",
                )
            )
        field = _EncodedMidpointDetail(
            self.sha256,
            target.vertices[: self.source_vertex_count],
            tuple(residual),
            float(tolerance_m),
        )
        points = self._positions(field, budget, checkpoint)
        error = 0.0
        for i, (a, b) in enumerate(zip(points, target.vertices, strict=True)):
            if i % 512 == 0:
                checkpoint()
            error = max(error, math.dist(a, b))
        if error > tolerance_m:
            raise ValueError("Detail reconstruction exceeds tolerance")
        return replace(field, measured_reconstruction_error_m=error)

    def _positions(self, field, budget, checkpoint):
        self._check_budget(budget, checkpoint)
        if (
            type(field) is not _EncodedMidpointDetail
            or field.basis_sha256 != self.sha256
        ):
            raise ValueError("Detail field belongs to another captured basis")
        if not _finite_number(field.tolerance_m) or field.tolerance_m <= 0:
            raise ValueError("Invalid detail tolerance")
        if len(field.coarse_positions_m) != self.source_vertex_count or len(
            field.residuals_m
        ) != len(self.parents):
            raise ValueError("Detail coefficient count mismatch")
        points = []
        held = set(self.protected_vertices)
        for i, p in enumerate(field.coarse_positions_m):
            if i % 256 == 0:
                checkpoint()
            p = _vector(p, "coarse position")
            if i in held and p != self._prepared.vertices[i]:
                raise ValueError("Protected coarse coordinate changed")
            points.append(p)
        for j, ((i, a, b), residual) in enumerate(
            zip(self.parents, field.residuals_m, strict=True)
        ):
            if j % 256 == 0:
                checkpoint()
            r = _vector(residual, "detail residual")
            midpoint = _midpoint(points[a], points[b])
            p = _vector(
                tuple(x + y for x, y in zip(midpoint, r, strict=True)),
                "reconstructed detail",
            )
            if i in held:
                if math.dist(p, self._prepared.vertices[i]) > field.tolerance_m:
                    raise ValueError("Protected reconstructed coordinate changed")
                p = self._prepared.vertices[
                    i
                ]  # Explicit held-coordinate anchor removes only reconstruction roundoff.
            points.append(p)
        checkpoint()
        return points

    def materialize(self, field, *, budget=None):
        """Allocate an independent fine mesh. No normals or validity certificate."""
        budget, checkpoint = _work(budget)
        points = self._positions(field, budget, checkpoint)
        s = self._prepared
        result = PolygonMesh(s.name, s.role, points, list(s.faces), dict(s.vertex_sets))
        _capture_polygon(result, checkpoint, budget)
        checkpoint()
        return result
