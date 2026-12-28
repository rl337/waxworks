"""Captured binary union recipes and an injected, supervised local kernel."""

import json
import os
import subprocess
import sys
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec
from pathlib import Path
from threading import Event
from time import perf_counter

from waxworks.models.corner_normal_mesh import CornerNormalMesh
from waxworks.models.mesh_selection import VertexIndices, _destination
from waxworks.models.mesh_transform import _finite_number
from waxworks.models.polygon_mesh import (
    MeshTopologyBudget,
    PolygonMesh,
    _capture_polygon,
)


class MeshUnionError(ValueError):
    """Invalid, unsupported or unqualified union; no successful mesh is returned."""


class MeshUnionStopped(RuntimeError):
    """Cancellation/deadline stopped and reaped the worker; no result selected."""


@dataclass(frozen=True)
class MeshUnionBudget:
    """Per-union input/output counts and wall seconds, including qualification.

    Counts apply to each operand and the output; total input at most twice these
    counts. Limits: vertices1..100000, triangles1..200000, memberships1..1M,
    seconds(0,300]. JSON input/output are each bounded to64MiB. A supervised local
    worker bounds native execution; termination/reaping may add up to2s cleanup
    beyond the work deadline. No hard resident-memory limit is claimed.
    """

    max_seconds: float = 60
    max_vertices: int = 20_000
    max_triangles: int = 40_000
    max_memberships: int = 1_000_000
    cancellation: Event = field(default_factory=Event, compare=False, repr=False)

    def __post_init__(self):
        if not _finite_number(self.max_seconds) or not 0 < self.max_seconds <= 300:
            raise ValueError("Invalid union time budget")
        for name, cap in (
            ("max_vertices", 100000),
            ("max_triangles", 200000),
            ("max_memberships", 1000000),
        ):
            v = getattr(self, name)
            if type(v) is not int or not 1 <= v <= cap:
                raise ValueError("Invalid union count budget")
        if not isinstance(self.cancellation, Event):
            raise ValueError("Expected cancellation Event")


@dataclass(frozen=True, init=False)
class UnionOperand:
    """Own a labelled immutable explicit polygon source and its shading.

    label is a nonblank identifier of at most32characters without ':'. source is
    a PolygonMesh in metres/Z-up, captured independently (100000V/200000tri caps).
    corner_normals optionally supplies3unit-direction vectors per triangle in
    source.triangulated order; omitted means flat geometric shading. Vectors are
    normalized; zero/nonfinite/wrong counts fail. protected_vertices is an explicit
    VertexIndices selection required to survive unchanged; named sets alone do
    not imply protection. Invalid input raises ValueError. No files or evaluation.
    """

    label: str
    _snapshot: object
    corner_normals: tuple
    protected_vertices: tuple

    def __init__(self, label, source, *, corner_normals=None, protected_vertices=None):
        if (
            type(label) is not str
            or not label.strip()
            or len(label) > 32
            or ":" in label
        ):
            raise ValueError("Invalid operand label")
        s = _capture_polygon(source, budget=MeshTopologyBudget())
        mesh = s._mesh()
        if len(s.vertices) > 100000 or len(mesh.triangles) > 200000:
            raise ValueError("Union operand capture budget exceeded")
        if corner_normals is None:
            normals = []
            for a, b, c in mesh.triangles:
                p, q, r = (s.vertices[i] for i in (a, b, c))
                u = [q[i] - p[i] for i in range(3)]
                v = [r[i] - p[i] for i in range(3)]
                n = (
                    u[1] * v[2] - u[2] * v[1],
                    u[2] * v[0] - u[0] * v[2],
                    u[0] * v[1] - u[1] * v[0],
                )
                normals.extend([n] * 3)
        else:
            normals = corner_normals
        captured = CornerNormalMesh(mesh, normals)
        protected = (
            ()
            if protected_vertices is None
            else protected_vertices.indices
            if type(protected_vertices) is VertexIndices
            else None
        )
        if protected is None or any(i >= len(s.vertices) for i in protected):
            raise ValueError("Invalid protected source IDs")
        object.__setattr__(self, "label", label)
        object.__setattr__(self, "_snapshot", s)
        object.__setattr__(self, "corner_normals", captured.corner_normals)
        object.__setattr__(self, "protected_vertices", tuple(protected))

    def to_dict(self):
        """Allocate a fresh JSON-compatible source, shading and protection record."""
        s = self._snapshot
        mesh = PolygonMesh(
            s.name, s.role, list(s.vertices), list(s.faces), dict(s.vertex_sets)
        )
        return dict(
            label=self.label,
            source=mesh.to_dict(),
            corner_normals=[list(n) for n in self.corner_normals],
            protected_vertices=list(self.protected_vertices),
        )


@dataclass(frozen=True)
class MeshUnion:
    """Deferred binary union of two captured metric operands; no XYZ evaluation.

    collision_policy='error' rejects equal set names across operands. Explicit
    'namespace' prefixes only collisions with label+':'; other names remain.
    vertex_set_name optionally captures generated IDs (union with that name).
    New vertices inherit no old set. Mixed roles and unsupported attributes fail.
    Coincident boundaries must agree in supported shading; conflicting ownership
    rejects. Four normal-field samples per output triangle and visible-source
    samples must agree within0.01radian; this is sampled, not a global bound.
    evaluate requires an explicitly supplied kernel; no Config lookup occurs.
    """

    left: UnionOperand
    right: UnionOperand
    collision_policy: str = "error"
    vertex_set_name: str | None = None

    def __post_init__(self):
        if type(self.left) is not UnionOperand or type(self.right) is not UnionOperand:
            raise ValueError("Two captured UnionOperands required")
        if self.left.label == self.right.label:
            raise ValueError("Operand labels must differ")
        if self.collision_policy not in ("error", "namespace"):
            raise ValueError("Invalid name-collision policy")
        _destination(self.vertex_set_name, "add")
        if self.left._snapshot.role != self.right._snapshot.role:
            raise ValueError("Mixed material roles are not yet supported")
        if self.collision_policy == "error" and (
            {n for n, _ in self.left._snapshot.vertex_sets}
            & {n for n, _ in self.right._snapshot.vertex_sets}
        ):
            raise ValueError("Operand vertex-set names collide")

    def evaluate(self, kernel, *, budget=None):
        """Evaluate through an explicit MeshUnionKernel; see its bounded contract."""
        if not isinstance(kernel, MeshUnionKernel):
            raise ValueError("Expected an explicit MeshUnionKernel")
        return kernel.evaluate(self, budget=budget)

    def to_dict(self):
        """Allocate a versioned immutable-recipe record, without kernel state."""
        return dict(
            schema="waxworks.mesh-union/1",
            left=self.left.to_dict(),
            right=self.right.to_dict(),
            collision_policy=self.collision_policy,
            vertex_set_name=self.vertex_set_name,
        )

    @classmethod
    def from_dict(cls, record):
        """Capture a /1 recipe; malformed/unknown fields raise ValueError."""
        if (
            type(record) is not dict
            or set(record)
            != {"schema", "left", "right", "collision_policy", "vertex_set_name"}
            or record["schema"] != "waxworks.mesh-union/1"
        ):
            raise ValueError("Invalid union recipe")
        operands = []
        for key in ("left", "right"):
            r = record[key]
            if type(r) is not dict or set(r) != {
                "label",
                "source",
                "corner_normals",
                "protected_vertices",
            }:
                raise ValueError("Invalid operand record")
            operands.append(
                UnionOperand(
                    r["label"],
                    PolygonMesh(**r["source"]),
                    corner_normals=r["corner_normals"],
                    protected_vertices=VertexIndices(r["protected_vertices"]),
                )
            )
        return cls(
            *operands,
            collision_policy=record["collision_policy"],
            vertex_set_name=record["vertex_set_name"],
        )


@dataclass(frozen=True, init=False)
class MeshUnionResult:
    """Qualified captured canonical surface, corner shading and provenance.

    Constructed from a kernel record. materialize allocates geometry explicitly;
    shaded_mesh allocates the supported export/preview wrapper. diagnostics and
    source correspondence are returned by to_dict. Geometry is not a sparse cage
    or a rig. No general paint/UV transport or global minimality is implied.
    """

    _record: str

    def __init__(self, record):
        if (
            type(record) is not dict
            or record.get("schema") != "waxworks.mesh-union-result/1"
        ):
            raise ValueError("Invalid union result")
        if record.get("qualification") != "passed":
            raise ValueError("Unqualified union result")
        mesh = PolygonMesh(**record["mesh"])
        if any(len(f) != 3 for f in mesh.faces):
            raise ValueError("Union result must contain canonical triangles")
        CornerNormalMesh(mesh.triangulated(), record["corner_normals"])
        if len(record["face_sources"]) != len(mesh.faces):
            raise ValueError("Invalid result face provenance")
        if any(
            len(p) != 2
            or type(p[0]) is not int
            or p[0] not in (0, 1)
            or type(p[1]) is not int
            or p[1] < 0
            for p in record["face_sources"]
        ):
            raise ValueError("Invalid face provenance IDs")
        object.__setattr__(self, "_record", json.dumps(record, allow_nan=False))

    def to_dict(self):
        """Return independent canonical geometry, shading, lineage and diagnostics."""
        return json.loads(self._record)

    def materialize(self):
        """Allocate independent editable canonical triangles, excluding shading."""
        return PolygonMesh(**self.to_dict()["mesh"])

    def shaded_mesh(self):
        """Allocate explicit corner-normal export/preview data, retaining named sets."""
        r = self.to_dict()
        return CornerNormalMesh(
            PolygonMesh(**r["mesh"]).triangulated(), r["corner_normals"]
        )


class MeshUnionKernel(ABC):
    """Injected local union execution boundary; domain recipes never locate it."""

    @abstractmethod
    def evaluate(
        self, recipe: MeshUnion, *, budget: MeshUnionBudget | None = None
    ) -> MeshUnionResult:
        """Return qualified union or raise MeshUnionError/MeshUnionStopped atomically."""


class ManifoldUnionKernel(MeshUnionKernel):
    """Pinned Manifold4.0.0 CPU binary64 in a supervised bounded-JSON worker.

    No import fallback, network, repair or hidden simplification. The optional csg
    extra supplies the kernel. Termination/reaping adds at most2s cleanup allowance.
    Native and qualification wall time are hard-bounded by the parent; no hard
    peak-memory bound is promised. Returned diagnostics report actual kernel path.
    """

    def _worker_command(self, source, dest):
        return [
            sys.executable,
            "-m",
            "waxworks.models.mesh_union_worker",
            str(source),
            str(dest),
        ]

    def evaluate(self, recipe, *, budget=None):
        """Evaluate captured nonempty solids; reject unsupported/failing/late output.

        See MeshUnionBudget for counts/time. Work uses private temporary files
        and a fresh Python child, removed/reaped on every exit. ValueError-derived
        MeshUnionError reports missing dependency, invalid or unqualified solids.
        MeshUnionStopped reports caller cancellation/deadline; no partial result.
        """
        budget = MeshUnionBudget() if budget is None else budget
        if type(recipe) is not MeshUnion or type(budget) is not MeshUnionBudget:
            raise ValueError("Expected MeshUnion and MeshUnionBudget")
        start = perf_counter()
        deadline = start + budget.max_seconds

        def checkpoint():
            if budget.cancellation.is_set() or perf_counter() > deadline:
                raise MeshUnionStopped("Union cancelled or deadline exceeded")

        checkpoint()
        try:
            if version("manifold3d") != "4.0.0":
                raise MeshUnionError(
                    "Pinned manifold3d4.0.0 required; install waxworks[csg]"
                )
        except PackageNotFoundError as exc:
            raise MeshUnionError("Install waxworks[csg] for local mesh union") from exc
        for o in (recipe.left, recipe.right):
            if (
                len(o._snapshot.vertices) > budget.max_vertices
                or len(o.corner_normals) // 3 > budget.max_triangles
                or sum(len(ids.indices) for _, ids in o._snapshot.vertex_sets)
                > budget.max_memberships
            ):
                raise MeshUnionError("Operand count budget exceeded")
        limits = dict(
            max_vertices=budget.max_vertices,
            max_triangles=budget.max_triangles,
            max_memberships=budget.max_memberships,
        )
        native = find_spec("manifold3d")
        if native is None or native.origin is None:
            raise MeshUnionError("Pinned native kernel unavailable")
        identity = dict(
            native_sha256=sha256(Path(native.origin).read_bytes()).hexdigest(),
            code_sha256={
                name: sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
                for name in (
                    "mesh_union.py",
                    "mesh_union_worker.py",
                    "mesh_union_validation.py",
                    "corner_normal_mesh.py",
                )
            },
        )
        with tempfile.TemporaryDirectory(prefix="waxworks-union-") as directory:
            root = Path(directory)
            source = root / "request.json"
            dest = root / "result.json"
            with source.open("w") as stream:
                size = 0
                for chunk in json.JSONEncoder(
                    allow_nan=False, separators=(",", ":")
                ).iterencode(
                    dict(recipe=recipe.to_dict(), limits=limits, identity=identity)
                ):
                    checkpoint()
                    size += len(chunk.encode())
                    if size > 64 * 1024**2:
                        raise MeshUnionError("Union request exceeds64MiB")
                    stream.write(chunk)
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            env["PYTHONNOUSERSITE"] = "1"
            with (root / "worker.log").open("wb") as log:
                with subprocess.Popen(
                    self._worker_command(source, dest),
                    stdout=log,
                    stderr=log,
                    cwd=root,
                    env=env,
                ) as process:
                    try:
                        while process.poll() is None:
                            checkpoint()
                            try:
                                process.wait(
                                    timeout=min(
                                        0.05, max(0.001, deadline - perf_counter())
                                    )
                                )
                            except subprocess.TimeoutExpired:
                                pass
                    finally:
                        if process.poll() is None:
                            process.terminate()
                            try:
                                process.wait(timeout=1)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait(timeout=1)
            checkpoint()
            if not dest.is_file() or dest.stat().st_size > 64 * 1024**2:
                raise MeshUnionError("Worker returned no bounded result")
            record = json.loads(dest.read_text())
            if process.returncode or record.get("error"):
                raise MeshUnionError(record.get("error", "Union worker failed"))
            m = record["mesh"]
            if (
                len(m["vertices"]) > budget.max_vertices
                or len(m["faces"]) > budget.max_triangles
                or sum(map(len, m.get("vertex_sets", {}).values()))
                > budget.max_memberships
            ):
                raise MeshUnionError("Worker output count budget exceeded")
            result = MeshUnionResult(record)
            checkpoint()
            r = result.to_dict()
            r["diagnostics"]["total_seconds"] = perf_counter() - start
            result = MeshUnionResult(r)
            checkpoint()
            return result
