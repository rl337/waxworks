"""Bounded batch-transform execution; the single future geometry-offload boundary."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from threading import Event
from time import perf_counter

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_selection import (
    VertexBox,
    VertexIndices,
    VertexSet,
    _destination,
    _reflection,
    _resolve,
    _updated_sets,
)
from waxworks.models.mesh_transform import (
    MeshSnapshot,
    MeshTransform,
    _finite_number,
    _transform_vertices,
    _vector,
)


class MeshTransformStopped(RuntimeError):
    """Cancellation or a wall budget stopped a batch; no partial result is returned."""


@dataclass(frozen=True)
class MeshBatchBudget:
    """Per-call limits including capture, validation, execution and materialization.

    max_seconds is in (0,300]; max_vertices bounds unique input and total output
    vertices, max_triangles similarly bounds faces. Limits are at most 1M vertices
    and 2M triangles. max_vertex_set_memberships (1..1M) and max_vertex_sets
    (1..16384) bound unique captured inputs plus every output, including empty
    set entries and memberships added during edits. Each mesh also permits at
    most1024sets and128characters per name. cancellation is caller-owned.
    No resources survive the call.
    Deadlines are cooperative; a blocking native kernel cannot be preempted by
    the service. Late results are rejected.
    """

    max_seconds: float = 30.0
    max_vertices: int = 1_000_000
    max_triangles: int = 2_000_000
    cancellation: Event = field(default_factory=Event, compare=False, repr=False)
    max_vertex_set_memberships: int = 1_000_000
    max_vertex_sets: int = 16_384

    def __post_init__(self):
        if not _finite_number(self.max_seconds) or not 0 < self.max_seconds <= 300:
            raise ValueError("Invalid batch wall budget")
        if (
            type(self.max_vertices) is not int
            or not 1 <= self.max_vertices <= 1_000_000
            or type(self.max_triangles) is not int
            or not 1 <= self.max_triangles <= 2_000_000
        ):
            raise ValueError("Invalid batch geometry budget")
        if not isinstance(self.cancellation, Event):
            raise ValueError("Expected a cancellation Event")
        if (
            type(self.max_vertex_set_memberships) is not int
            or not 1 <= self.max_vertex_set_memberships <= 1_000_000
        ):
            raise ValueError("Invalid vertex membership budget")
        if (
            type(self.max_vertex_sets) is not int
            or not 1 <= self.max_vertex_sets <= 16_384
        ):
            raise ValueError("Invalid vertex set count budget")


@dataclass(frozen=True)
class MeshInstance:
    """Reference a source slot, transform, optional vertex selector and pivot.

    source_index is a nonnegative integer into the caller's source list. The
    service checks its range before execution. vertices is None (all),
    VertexIndices, VertexBox or VertexSet resolved against the captured source. pivot_m is
    evaluated XYZ metres, default origin; translation follows pivoted scale and
    rotation. Empty selectors are no-ops; partial odd reflections are rejected.
    vertex_set_name optionally captures participation: membership=add unions,
    remove subtracts, including identity edits. Missing destinations start empty.
    No name means no membership update. No source geometry is duplicated.
    Invalid names/modes/values raise ValueError.
    """

    source_index: int
    transform: MeshTransform = field(default_factory=MeshTransform)
    vertices: VertexIndices | VertexBox | VertexSet | None = None
    pivot_m: tuple[float, float, float] = (0, 0, 0)
    vertex_set_name: str | None = None
    membership: str = "add"

    def __post_init__(self):
        if (
            type(self.source_index) is not int
            or self.source_index < 0
            or not isinstance(self.transform, MeshTransform)
        ):
            raise ValueError("Invalid mesh instance")
        if self.vertices is not None and type(self.vertices) not in (
            VertexIndices,
            VertexBox,
            VertexSet,
        ):
            raise ValueError("Expected a typed vertex selector")
        object.__setattr__(self, "pivot_m", _vector(self.pivot_m, "pivot_m"))
        _destination(self.vertex_set_name, self.membership)


@dataclass(frozen=True)
class CompiledMeshInstance:
    """Kernel input: source snapshot index, row-major 3x4 matrix and reflection.

    The matrix multiplies a column (x,y,z,1); coordinates/translations are metres.
    Captured/compiled by MeshBatchService; no per-vertex Python callback or recipe
    needs to cross the kernel boundary. reflected controls output triangle winding.
    vertex_indices is None for all or a canonical sorted tuple (empty for none).
    Repeated immutable masks can be shared within this request. Total mask IDs
    cannot exceed the already bounded total output vertex count.
    """

    source_index: int
    matrix: tuple
    reflected: bool
    vertex_indices: tuple[int, ...] | None = None


@dataclass(frozen=True)
class MeshTransformRequest:
    """Captured kernel-only data, compiled instances and a remaining wall budget.

    Sources are immutable MeshSnapshot values with named metadata removed;
    host-side capture resolves names first. Instances preserve caller order.
    max_seconds excludes already charged service setup. No GPU format, residency,
    network transport or arbitrary Python modelling callback is part of this type.
    """

    sources: tuple[MeshSnapshot, ...]
    instances: tuple[CompiledMeshInstance, ...]
    max_seconds: float
    cancellation: Event = field(compare=False, repr=False)


@dataclass(frozen=True)
class MeshKernelCapabilities:
    """Actual selected geometry backend and numerical scope, separate from rendering.

    Default operations declare legacy whole-mesh transforms only. A backend must
    explicitly add "selected vertex transforms" before receiving a selector.
    Selected outputs are checked for exact unchanged unselected coordinates.
    """

    backend: str
    device: str
    precision: str
    operations: tuple[str, ...] = ("static mesh transforms",)
    gpu_execution: bool = False


class MeshTransformKernel(ABC):
    """Injected numerical batch implementation; unsupported/device failures propagate."""

    @abstractmethod
    def capabilities(self) -> MeshKernelCapabilities:
        """Describe actual precision/device support without selecting a fallback."""

    @abstractmethod
    def execute(self, request: MeshTransformRequest) -> tuple:
        """Return metre XYZ vertex tuples in instance order; honor cancellation/time.

        Input geometry is already captured and compiled by MeshBatchService.
        Do not mutate it. Return one full coordinate array per instance or raise;
        no partial success, topology change or implicit precision fallback.
        """


class PythonMeshTransformKernel(MeshTransformKernel):
    """Binary64 CPU reference using the same matrix arithmetic as Mesh methods."""

    def capabilities(self) -> MeshKernelCapabilities:
        """Declare CPU execution; this implementation performs no GPU work."""
        return MeshKernelCapabilities(
            "python",
            "CPU",
            "binary64",
            ("static mesh transforms", "selected vertex transforms"),
        )

    def execute(self, request: MeshTransformRequest) -> tuple:
        """Transform captured vertices in bounded chunks; raise on stop/overflow."""
        deadline = perf_counter() + request.max_seconds

        def checkpoint():
            if request.cancellation.is_set() or perf_counter() > deadline:
                raise MeshTransformStopped("Mesh transform batch stopped")

        output = []
        for instance in request.instances:
            checkpoint()
            output.append(
                _transform_vertices(
                    request.sources[instance.source_index].vertices,
                    instance.matrix,
                    checkpoint,
                    indices=instance.vertex_indices,
                )
            )
        checkpoint()
        return tuple(output)


@dataclass(frozen=True)
class MeshBatchResult:
    """Fresh independent mutable Mesh values plus actual backend/timing evidence.

    Timings are elapsed seconds for source capture/validation, matrix compilation
    and capability metadata,
    synchronous kernel completion, output validation/allocation and total. CPU
    packing/upload/readback are zero. No persistent device cache is established.
    """

    meshes: tuple[Mesh, ...]
    capabilities: MeshKernelCapabilities
    timings: dict
    source_count: int
    instance_count: int
    input_vertices: int
    output_vertices: int
    output_triangles: int
    input_vertex_set_memberships: int = 0
    output_vertex_set_memberships: int = 0

    def to_dict(self) -> dict:
        """Return JSON-compatible mesh/results; no filesystem or device action."""
        from dataclasses import asdict

        return dict(
            meshes=[m.to_dict() for m in self.meshes],
            capabilities=asdict(self.capabilities),
            timings=dict(self.timings),
            source_count=self.source_count,
            instance_count=self.instance_count,
            input_vertices=self.input_vertices,
            output_vertices=self.output_vertices,
            output_triangles=self.output_triangles,
            input_vertex_set_memberships=self.input_vertex_set_memberships,
            output_vertex_set_memberships=self.output_vertex_set_memberships,
        )


class MeshBatchService:
    """Snapshot sources once per request and execute an injected transform kernel.

    Geometry deduplication uses object identity within a request only. Equal but
    distinct sources remain distinct. Capture precedes validation and all capture
    finishes before kernel execution. Concurrent mutation during capture is
    unsupported. Caller and sibling outputs share no mutable geometry containers.
    """

    def __init__(self, kernel: MeshTransformKernel):
        self.kernel = kernel

    def transform(
        self, sources, instances, budget: MeshBatchBudget | None = None
    ) -> MeshBatchResult:
        """Return a bounded static-transform batch, including full validation cost.

        Args:
            sources: 1–1024 plain static Mesh values; no source is modified.
            instances: 1–4096 MeshInstance values referencing source slots.
            budget: Explicit limits/cancellation, or a new default budget.

        Raises:
            ValueError: Invalid/oversized inputs or malformed kernel results.
            MeshTransformStopped: Wall budget/cancellation; no partial result.
            Kernel-specific failures propagate without selecting another backend.
        """
        started = perf_counter()
        budget = MeshBatchBudget() if budget is None else budget
        if not isinstance(budget, MeshBatchBudget):
            raise ValueError("Expected MeshBatchBudget")
        deadline = started + budget.max_seconds

        def checkpoint():
            if budget.cancellation.is_set() or perf_counter() > deadline:
                raise MeshTransformStopped("Mesh transform batch stopped")

        checkpoint()
        if not isinstance(sources, (list, tuple)) or not isinstance(
            instances, (list, tuple)
        ):
            raise ValueError("Expected bounded source/instance sequences")
        sources = tuple(sources)
        instances = tuple(instances)
        if not 1 <= len(sources) <= 1024 or not 1 <= len(instances) <= 4096:
            raise ValueError("Invalid batch counts")
        if any(
            not isinstance(i, MeshInstance) or i.source_index >= len(sources)
            for i in instances
        ):
            raise ValueError("Invalid source index or instance")
        remap = []
        unique = []
        seen = {}
        nv = nf = 0
        for source in sources:
            checkpoint()
            identity = id(source)
            if identity not in seen:
                if not isinstance(source, Mesh):
                    raise ValueError("Expected Mesh sources")
                try:
                    nv += len(source.vertices)
                    nf += len(source.triangles)
                except (TypeError, OverflowError) as exc:
                    raise ValueError("Expected bounded mesh arrays") from exc
                if nv > budget.max_vertices or nf > budget.max_triangles:
                    raise ValueError("Input geometry budget exceeded")
                seen[identity] = len(unique)
                unique.append(source)
            remap.append(seen[identity])
        output_vertices = sum(len(sources[i.source_index].vertices) for i in instances)
        output_triangles = sum(
            len(sources[i.source_index].triangles) for i in instances
        )
        if (
            output_vertices > budget.max_vertices
            or output_triangles > budget.max_triangles
        ):
            raise ValueError("Output geometry budget exceeded")
        snapshots = []
        captured_vertices = captured_triangles = captured_memberships = (
            captured_sets
        ) = 0
        for mesh in unique:
            snapshot = MeshSnapshot._capture(
                mesh,
                checkpoint,
                vertex_limit=budget.max_vertices - captured_vertices,
                triangle_limit=budget.max_triangles - captured_triangles,
                membership_limit=budget.max_vertex_set_memberships
                - captured_memberships,
                set_limit=budget.max_vertex_sets - captured_sets,
            )
            snapshots.append(snapshot)
            captured_vertices += len(snapshot.vertices)
            captured_triangles += len(snapshot.triangles)
            captured_memberships += sum(
                len(ids.indices) for _, ids in snapshot.vertex_sets
            )
            captured_sets += len(snapshot.vertex_sets)
        snapshots = tuple(snapshots)
        output_vertices = sum(
            len(snapshots[remap[i.source_index]].vertices) for i in instances
        )
        output_triangles = sum(
            len(snapshots[remap[i.source_index]].triangles) for i in instances
        )
        if (
            output_vertices > budget.max_vertices
            or output_triangles > budget.max_triangles
        ):
            raise ValueError("Captured output geometry budget exceeded")
        captured = perf_counter()
        capabilities = self.kernel.capabilities()
        if (
            not isinstance(capabilities, MeshKernelCapabilities)
            or any(
                type(v) is not str or not v
                for v in (
                    capabilities.backend,
                    capabilities.device,
                    capabilities.precision,
                )
            )
            or type(capabilities.gpu_execution) is not bool
            or type(capabilities.operations) is not tuple
            or not 1 <= len(capabilities.operations) <= 16
            or any(type(op) is not str or not op for op in capabilities.operations)
        ):
            raise ValueError("Invalid kernel capability metadata")
        required = ["static mesh transforms"]
        if any(i.vertices is not None for i in instances):
            required.append("selected vertex transforms")
        for operation in required:
            if operation not in capabilities.operations:
                raise ValueError(f"Kernel does not support {operation}")
        compiled = []
        output_sets = []
        remaining_memberships = budget.max_vertex_set_memberships - captured_memberships
        remaining_sets = budget.max_vertex_sets - captured_sets
        selections = {}
        for instance in instances:
            checkpoint()
            source_index = remap[instance.source_index]
            snapshot = snapshots[source_index]
            key = (source_index, instance.vertices)
            if key not in selections:
                selections[key] = _resolve(instance.vertices, snapshot, checkpoint)
            indices = selections[key]
            sets = _updated_sets(
                snapshot.vertex_sets,
                indices,
                len(snapshot.vertices),
                instance.vertex_set_name,
                instance.membership,
                remaining_memberships,
                checkpoint,
                set_limit=remaining_sets,
            )
            remaining_memberships -= sum(len(ids.indices) for _, ids in sets)
            remaining_sets -= len(sets)
            output_sets.append(sets)
            compiled.append(
                CompiledMeshInstance(
                    source_index,
                    instance.transform._matrix(instance.pivot_m),
                    _reflection(instance.transform, indices, len(snapshot.vertices)),
                    indices,
                )
            )
        compiled = tuple(compiled)
        checkpoint()
        prepared = perf_counter()
        request = MeshTransformRequest(
            tuple(
                replace(s, vertex_sets=()) if s.vertex_sets else s for s in snapshots
            ),
            compiled,
            deadline - prepared,
            budget.cancellation,
        )
        vertices = self.kernel.execute(request)
        executed = perf_counter()
        checkpoint()
        if not isinstance(vertices, (tuple, list)) or len(vertices) != len(instances):
            raise ValueError("Kernel instance count mismatch")
        meshes = []
        for instance, xyz, sets in zip(compiled, vertices, output_sets, strict=True):
            checkpoint()
            meshes.append(
                snapshots[instance.source_index]._materialize(
                    xyz,
                    instance.reflected,
                    checkpoint,
                    indices=instance.vertex_indices,
                    vertex_sets=sets,
                )
            )
        checkpoint()
        done = perf_counter()
        timings = dict(
            capture_validation_s=captured - started,
            matrix_preparation_s=prepared - captured,
            kernel_s=executed - prepared,
            output_validation_allocation_s=done - executed,
            total_s=done - started,
        )
        return MeshBatchResult(
            tuple(meshes),
            capabilities,
            timings,
            len(snapshots),
            len(instances),
            sum(len(s.vertices) for s in snapshots),
            output_vertices,
            output_triangles,
            captured_memberships,
            budget.max_vertex_set_memberships
            - captured_memberships
            - remaining_memberships,
        )
