"""Explicit region ownership, pivot geometry and injected-backend correctness."""

import copy
import json
import struct
from dataclasses import replace

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import Mesh, MeshInstance, MeshTransform, VertexBox, VertexIndices
from waxworks.models import Cylinder, UVSphere
from waxworks.models.mesh_batch import MeshBatchService, PythonMeshTransformKernel


def panel():
    return Mesh(
        "panel",
        "clay",
        [(0.0, -0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
        [(0, 1, 2)],
    )


def test_box_boundaries_and_canonical_indices():
    source = panel()
    box = VertexBox((0, 0, 0), (1, 0, 0))
    assert source.selected_vertices(box) == VertexIndices((0, 1))
    assert source.selected_vertices() == VertexIndices((0, 1, 2))
    assert source.selected_vertices(VertexBox((2, 2, 2), (3, 3, 3))) == VertexIndices(
        ()
    )
    ids = [1, 0, 1]
    selected = VertexIndices(ids)
    ids[0] = 2
    assert selected.indices == (0, 1)


@pytest.mark.parametrize(
    "indices", [(True,), (-1,), (1.0,), "1", iter([1]), [0] * 1_000_001]
)
def test_invalid_or_oversized_indices_fail(indices):
    with pytest.raises(ValueError):
        VertexIndices(indices)


@pytest.mark.parametrize(
    "bounds",
    [
        ((1, 0, 0), (0, 1, 1)),
        ((0, 0), (1, 1, 1)),
        ((0, 0, 0), (1, float("inf"), 1)),
        ((False, 0, 0), (1, 1, 1)),
    ],
)
def test_invalid_boxes_fail(bounds):
    with pytest.raises(ValueError):
        VertexBox(*bounds)


def test_selected_pivot_trs_preserves_every_unselected_coordinate_and_source():
    source = panel()
    saved = copy.deepcopy(source.to_dict())
    transform = MeshTransform((4, 5, 6), (0, 0, 90), (2, 3, 1))
    edited = source.transformed(
        transform, vertices=VertexIndices((1,)), pivot_m=(1, 1, 0)
    )
    np.testing.assert_allclose(edited.vertices[1], (8, 6, 6), atol=1e-12, rtol=0)
    for i in (0, 2):
        assert struct.pack("ddd", *edited.vertices[i]) == struct.pack(
            "ddd", *source.vertices[i]
        )
    assert (
        edited.triangles == source.triangles
        and edited.name == source.name
        and edited.role == source.role
    )
    assert source.to_dict() == saved
    edited.vertices[0] = (99, 0, 0)
    edited.triangles[0] = (2, 1, 0)
    assert source.to_dict() == saved
    whole = source.rotated((0, 0, 90), pivot_m=(1, 1, 0))
    np.testing.assert_allclose(whole.vertices[1], (2, 1, 0), atol=1e-12)


def test_persistent_ids_and_repeated_box_have_explicit_different_membership():
    source = panel()
    box = VertexBox((0, 0, 0), (0, 0, 0))
    ids = source.selected_vertices(box)
    moved = source.translated((2, 2, 0), vertices=ids)
    assert moved.selected_vertices(box) == VertexIndices(())
    repeated_box = moved.translated((0, 0, 1), vertices=box)
    repeated_ids = moved.translated((0, 0, 1), vertices=ids)
    assert repeated_box.vertices == moved.vertices
    assert repeated_ids.vertices[0] == (2, 2, 1)
    source.vertices[0] = (20, 20, 20)
    assert ids.indices == (0,)
    assert source.translated((0, 0, 1), vertices=ids).vertices[0] == (20, 20, 21)
    with pytest.raises(ValueError, match="range"):
        source.translated((0, 0, 1), vertices=VertexIndices((3,)))


def test_collapsed_cross_boundary_face_and_partial_reflection_fail_without_mutation():
    source = panel()
    saved = copy.deepcopy(source.to_dict())
    with pytest.raises(ValueError, match="Collapsed"):
        source.translated((1, 0, 0), vertices=VertexIndices((0,)))
    with pytest.raises(ValueError, match="Partial"):
        source.scaled((-1, 1, 1), vertices=VertexIndices((1,)))
    assert source.to_dict() == saved
    empty = source.scaled((-1, 1, 1), vertices=VertexIndices(()))
    assert empty.to_dict() == saved and empty.vertices is not source.vertices
    assert empty.triangles is not source.triangles
    full = source.scaled((-1, 1, 1), vertices=source.selected_vertices())
    assert full.to_dict() == source.scaled((-1, 1, 1)).to_dict()
    with pytest.raises(ValueError):
        source.scaled(
            (1, 1, 1), vertices=VertexIndices(()), pivot_m=(float("nan"), 0, 0)
        )


def test_batch_masks_pivots_empty_full_and_source_capture_match_eager():
    (source,) = Cylinder(0.075, 0.18).mesh(12)
    box = VertexBox((-0.1, -0.1, -0.09), (0.1, 0.1, -0.09))
    selectors = [None, VertexIndices(()), box, source.selected_vertices()]
    transform = MeshTransform((0.01, 0.02, 0.03), (5, 3, 8), (0.8, 0.9, 1))
    expected = [
        source.transformed(transform, vertices=s, pivot_m=(0, 0, -0.09))
        for s in selectors
    ]

    class MutatingKernel(PythonMeshTransformKernel):
        def execute(self, request):
            source.vertices[0] = (99, 99, 99)
            return super().execute(request)

    actual = MeshBatchService(MutatingKernel()).transform(
        [source], [MeshInstance(0, transform, s, (0, 0, -0.09)) for s in selectors]
    )
    assert [m.to_dict() for m in actual.meshes] == [m.to_dict() for m in expected]
    assert "selected vertex transforms" in actual.capabilities.operations


def test_unsupported_kernel_declines_before_execution():
    class LegacyKernel(PythonMeshTransformKernel):
        def capabilities(self):
            return replace(
                super().capabilities(), operations=("static mesh transforms",)
            )

        def execute(self, request):
            raise AssertionError("Unsupported request must not execute")

    with pytest.raises(ValueError, match="does not support"):
        MeshBatchService(LegacyKernel()).transform(
            [panel()], [MeshInstance(0, vertices=VertexIndices(()))]
        )


def test_mask_ignoring_kernel_is_rejected_including_signed_zero_changes():
    class IgnoringKernel(PythonMeshTransformKernel):
        def execute(self, request):
            return super().execute(
                replace(
                    request,
                    instances=tuple(
                        replace(i, vertex_indices=None) for i in request.instances
                    ),
                )
            )

    with pytest.raises(ValueError, match="unselected"):
        MeshBatchService(IgnoringKernel()).transform(
            [panel()], [MeshInstance(0, MeshTransform((0, 0, 1)), VertexIndices((1,)))]
        )

    class ZeroKernel(PythonMeshTransformKernel):
        def execute(self, request):
            output = list(super().execute(request)[0])
            output[0] = (0.0, 0.0, 0.0)
            return (output,)

    with pytest.raises(ValueError, match="unselected"):
        MeshBatchService(ZeroKernel()).transform(
            [panel()], [MeshInstance(0, vertices=VertexIndices(()))]
        )


def test_box_resolution_has_cooperative_checkpoints():
    from waxworks.models.mesh_selection import _resolve
    from waxworks.models.mesh_transform import MeshSnapshot

    (source,) = UVSphere().mesh(64)
    calls = 0

    def checkpoint():
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("cancelled during box scan")

    with pytest.raises(RuntimeError, match="cancelled"):
        _resolve(
            VertexBox((-1, -1, -1), (1, 1, 1)), MeshSnapshot.capture(source), checkpoint
        )


def test_cli_region_and_pivot_use_shared_batch_action(tmp_path, capsys):
    source = panel()
    instances = [
        dict(
            source_index=0,
            vertices=dict(indices=[1]),
            pivot_m=[1, 1, 0],
            transform=dict(
                scale=[2, 3, 1], rotation_degrees=[0, 0, 90], translation_m=[4, 5, 6]
            ),
        ),
        dict(source_index=0, vertices=dict(minimum_m=[2, 2, 2], maximum_m=[3, 3, 3])),
    ]
    path = tmp_path / "regions.json"
    path.write_text(json.dumps(dict(sources=[source.to_dict()], instances=instances)))
    config = WaxworksConfig(workspace=tmp_path)
    assert (
        main(["assets", "transform-meshes", "--input", str(path)], config=config) == 0
    )
    actual = json.loads(capsys.readouterr().out)
    action = build_injector(config).inject(AssetActions)
    expected = action.transform_meshes(
        [source],
        [
            MeshInstance(
                0,
                MeshTransform((4, 5, 6), (0, 0, 90), (2, 3, 1)),
                VertexIndices((1,)),
                (1, 1, 0),
            ),
            MeshInstance(0, vertices=VertexIndices(())),
        ],
    )
    assert actual["meshes"] == json.loads(
        json.dumps([m.to_dict() for m in expected.meshes])
    )
    instances[0]["vertices"] = {"indices": [99]}
    path.write_text(json.dumps(dict(sources=[source.to_dict()], instances=instances)))
    assert (
        main(["assets", "transform-meshes", "--input", str(path)], config=config) == 1
    )
    assert "range" in capsys.readouterr().err


def test_non_plain_or_growing_index_container_is_rejected_before_iteration():
    class Growing(list):
        def __iter__(self):
            raise AssertionError("Do not iterate unbounded subclass")

    with pytest.raises(ValueError):
        VertexIndices(Growing([0]))


def test_full_index_result_is_bounded_and_empty_mesh_remains_invalid(monkeypatch):
    monkeypatch.setattr(VertexIndices, "MAX_COUNT", 2)
    with pytest.raises(ValueError, match="index budget"):
        panel().selected_vertices()
    with pytest.raises(ValueError, match="Nonempty"):
        Mesh("empty", "clay").selected_vertices(VertexIndices(()))
