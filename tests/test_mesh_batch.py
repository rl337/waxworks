"""Captured-source batching, DI substitution and bounded kernel execution."""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    MeshBatchBudget,
    MeshInstance,
    MeshTransform,
    MeshTransformStopped,
)
from waxworks.models import Cylinder, UVSphere
from waxworks.models.mesh_batch import MeshBatchService, PythonMeshTransformKernel


def test_batch_matches_functional_methods_and_deduplicates_source_identity():
    (source,) = UVSphere(0.1).mesh(24)
    transforms = [
        MeshTransform((i * 0.1, 0, 1), (10, 20, 30), (-1, 1.2, 0.8)) for i in range(4)
    ]
    result = MeshBatchService(PythonMeshTransformKernel()).transform(
        [source, source], [MeshInstance(i % 2, t) for i, t in enumerate(transforms)]
    )
    assert result.source_count == 1 and result.instance_count == 4
    assert result.input_vertices == len(source.vertices)
    assert result.output_vertices == 4 * len(source.vertices)
    assert not result.capabilities.gpu_execution
    assert result.capabilities.precision == "binary64"
    for actual, t in zip(result.meshes, transforms, strict=True):
        expected = source.transformed(t)
        np.testing.assert_allclose(
            actual.vertices, expected.vertices, atol=1e-12, rtol=0
        )
        assert actual.triangles == expected.triangles
        assert (actual.name, actual.role) == (source.name, source.role)
    assert all(v >= 0 for v in result.timings.values())
    assert sum(v for k, v in result.timings.items() if k != "total_s") == pytest.approx(
        result.timings["total_s"]
    )
    first = result.meshes[0]
    first.vertices[0] = (99, 99, 99)
    first.triangles[0] = (0, 1, 2)
    assert result.meshes[1].vertices[0] != (99, 99, 99)
    assert source.vertices[0] != (99, 99, 99)
    assert source.triangles[0] != (0, 1, 2)


def test_capture_is_independent_before_kernel_and_distinct_sources_stay_distinct():
    (first,) = Cylinder().mesh(12)
    (second,) = Cylinder().mesh(12)
    saved = first.to_dict()["vertices"].copy()

    class MutatingKernel(PythonMeshTransformKernel):
        def execute(self, request):
            first.vertices[0] = (9, 9, 9)
            return super().execute(request)

    result = MeshBatchService(MutatingKernel()).transform(
        [first, second], [MeshInstance(0), MeshInstance(1)]
    )
    assert result.source_count == 2
    assert result.meshes[0].vertices == saved
    assert result.meshes[1].vertices == saved


def test_configured_kernel_reaches_the_real_application_action(tmp_path):
    class TaggedKernel(PythonMeshTransformKernel):
        def capabilities(self):
            return replace(super().capabilities(), backend="injected-cpu")

    class Config(WaxworksConfig):
        def get_mesh_transform_kernel_class(self):
            return TaggedKernel

    action = build_injector(Config(workspace=tmp_path)).inject(AssetActions)
    (source,) = action.mesh(UVSphere(), 12)
    result = action.transform_meshes(
        [source], [MeshInstance(0, MeshTransform(translation_m=(0, 0, 1)))]
    )
    assert result.capabilities.backend == "injected-cpu"
    assert result.meshes[0].vertices == source.translated((0, 0, 1)).vertices


def test_invalid_oversized_cancelled_and_expired_batches_return_no_result():
    (source,) = UVSphere().mesh(12)
    service = MeshBatchService(PythonMeshTransformKernel())
    with pytest.raises(ValueError):
        service.transform([source], [MeshInstance(1)])
    with pytest.raises(ValueError, match="Output geometry"):
        service.transform(
            [source], [MeshInstance(0)] * 2, MeshBatchBudget(max_vertices=100)
        )
    with pytest.raises(ValueError):
        service.transform([], [])
    event = Event()
    event.set()
    with pytest.raises(MeshTransformStopped):
        service.transform(
            [source], [MeshInstance(0)], MeshBatchBudget(cancellation=event)
        )
    with pytest.raises(MeshTransformStopped):
        service.transform(
            [source], [MeshInstance(0)], MeshBatchBudget(max_seconds=1e-12)
        )


def test_cancellation_is_checked_inside_one_large_source():
    class CountingEvent(Event):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def is_set(self):
            self.calls += 1
            return self.calls >= 5

    (source,) = UVSphere().mesh(128)
    event = CountingEvent()
    with pytest.raises(MeshTransformStopped):
        MeshBatchService(PythonMeshTransformKernel()).transform(
            [source], [MeshInstance(0)], MeshBatchBudget(cancellation=event)
        )
    assert event.calls == 5


@pytest.mark.parametrize(
    "failure",
    ["count", "nonfinite", "exception", "vertexcount", "shape", "capabilities"],
)
def test_malformed_kernel_or_backend_failure_is_not_a_fallback(failure):
    (source,) = UVSphere().mesh(12)

    class BadKernel(PythonMeshTransformKernel):
        def capabilities(self):
            if failure == "capabilities":
                return "not a capability record"
            return super().capabilities()

        def execute(self, request):
            if failure == "exception":
                raise RuntimeError("device unavailable")
            if failure == "count":
                return ()
            if failure == "vertexcount":

                class UnreadableList(list):
                    def __iter__(self):
                        raise AssertionError(
                            "Oversized vertices must be rejected before copying"
                        )

                return (UnreadableList([*source.vertices, (0, 0, 0)]),)
            if failure == "shape":
                return (([1, 2, 3, 4],) * len(source.vertices),)
            return (((float("nan"), 0, 0),) * len(source.vertices),)

    error = RuntimeError if failure == "exception" else ValueError
    with pytest.raises(error):
        MeshBatchService(BadKernel()).transform([source], [MeshInstance(0)])


@pytest.mark.parametrize("growing_field", ["vertices", "triangles"])
def test_source_growth_cannot_exceed_capture_allocation_budget(growing_field):
    from waxworks.mesh import Mesh

    source = Mesh("panel", "clay", [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)])

    class GrowingList(list):
        def __iter__(self):
            yield from super().__iter__()
            yield self[0]
            raise AssertionError("Capture must stop at the declared budget")

    setattr(source, growing_field, GrowingList(getattr(source, growing_field)))
    budget = MeshBatchBudget(max_vertices=3, max_triangles=1)
    with pytest.raises(ValueError, match="capture budget"):
        MeshBatchService(PythonMeshTransformKernel()).transform(
            [source], [MeshInstance(0)], budget
        )


def test_metadata_is_scalar_and_capabilities_are_fetched_once_inside_budget():
    (source,) = UVSphere().mesh(12)

    class OnceKernel(PythonMeshTransformKernel):
        def __init__(self):
            self.calls = 0

        def capabilities(self):
            self.calls += 1
            assert self.calls == 1
            return super().capabilities()

    kernel = OnceKernel()
    service = MeshBatchService(kernel)
    service.transform([source], [MeshInstance(0)])
    assert kernel.calls == 1
    source.name = []
    with pytest.raises(ValueError):
        MeshBatchService(PythonMeshTransformKernel()).transform(
            [source], [MeshInstance(0)]
        )


@pytest.mark.parametrize("field", ["vertices", "triangles"])
def test_batch_rejects_unsized_geometry(field):
    (source,) = UVSphere().mesh(12)
    setattr(source, field, None)
    with pytest.raises(ValueError):
        MeshBatchService(PythonMeshTransformKernel()).transform(
            [source], [MeshInstance(0)]
        )
