"""Named membership survives functional geometry, batching and supported delivery."""

import copy
import json
import struct
from threading import Event

import pytest

from waxworks.asset_pack.glb_export import encode_glb
from waxworks.assets.meta_object import Shader, shader_parameters
from waxworks.mesh import (
    Mesh,
    MeshBatchBudget,
    MeshInstance,
    MeshTransform,
    VertexBox,
    VertexIndices,
    VertexSet,
)
from waxworks.mesh_preview.container_mesh import obj_text
from waxworks.models.mesh_batch import MeshBatchService, PythonMeshTransformKernel
from waxworks.models.mesh_transform import MeshSnapshot


def panel(sets=None):
    return Mesh(
        "panel",
        "clay",
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (2, 1, 0)],
        [(0, 1, 2), (0, 3, 4)],
        sets or {},
    )


def test_constructor_snapshot_and_serialization_own_membership():
    values = [3, 1, 3]
    groups = {"z": values, "empty": []}
    mesh = panel(groups)
    saved = mesh.to_dict()
    groups["other"] = [0]
    values.append(4)
    assert mesh.vertex_set_names() == ("empty", "z")
    assert mesh.vertex_set("z").indices == (1, 3)
    snapshot = MeshSnapshot.capture(mesh)
    mesh.vertex_sets["z"] = VertexIndices((0,))
    assert dict(snapshot.vertex_sets)["z"].indices == (1, 3)
    reconstructed = Mesh(**json.loads(json.dumps(saved)))
    assert json.loads(json.dumps(reconstructed.to_dict())) == json.loads(
        json.dumps(saved)
    )
    assert "vertex_sets" not in panel().to_dict()


@pytest.mark.parametrize(
    "groups",
    [
        {"": []},
        {"  ": []},
        {"x" * 129: []},
        {"a": [5]},
        {"a": [True]},
        {"a": [-1]},
        {"a": [0.0]},
        {"a": [0] * 1_000_001},
        {str(i): [] for i in range(1025)},
    ],
)
def test_invalid_metadata_rejected_at_construction(groups):
    with pytest.raises(ValueError):
        panel(groups)


def test_set_algebra_is_immutable_bounded_and_deterministic(monkeypatch):
    a, b = VertexIndices((1, 3)), VertexIndices((3, 4))
    assert (a | b).indices == a.union(b).indices == (1, 3, 4)
    assert (a & b).indices == a.intersection(b).indices == (3,)
    assert (a - b).indices == a.difference(b).indices == (1,)
    assert (a ^ b).indices == a.symmetric_difference(b).indices == (1, 4)
    assert a.indices == (1, 3) and b.indices == (3, 4)
    assert (a & VertexIndices(())).indices == ()
    monkeypatch.setattr(VertexIndices, "MAX_COUNT", 2)
    with pytest.raises(ValueError, match="budget"):
        a | b
    assert (a & b).indices == (3,)


def test_union_removal_missing_empty_and_set_selection_updates():
    source = panel({"g": [1, 3]})
    added = source.with_vertex_set("g", VertexIndices((3, 4)))
    removed = source.with_vertex_set("g", VertexIndices((3, 4)), membership="remove")
    assert added.vertex_set("g").indices == (1, 3, 4)
    assert removed.vertex_set("g").indices == (1,)
    assert source.vertex_set("g").indices == (1, 3)
    assert (
        source.with_vertex_set("new", VertexIndices((1,)), membership="remove")
        .vertex_set("new")
        .indices
        == ()
    )
    assert source.with_vertex_set("whole").vertex_set("whole").indices == tuple(
        range(5)
    )
    assert (
        source.with_vertex_set("g", VertexSet("g"), membership="remove")
        .vertex_set("g")
        .indices
        == ()
    )
    assert (
        source.with_vertex_set(
            "composed", added.vertex_set("g") - source.vertex_set("g")
        )
        .vertex_set("composed")
        .indices
    ) == (4,)


def test_named_reference_resolves_current_membership_while_ids_remain_fixed():
    before = panel({"g": [0]})
    saved = before.vertex_set("g")
    after = before.with_vertex_set("g", VertexIndices((1,)))
    assert after.selected_vertices(VertexSet("g")).indices == (0, 1)
    assert saved.indices == (0,)
    assert after.selected_vertices(saved).indices == (0,)


def test_identity_and_pivot_stationary_edits_capture_selected_members_and_are_independent():
    source = panel({"g": [0]})
    saved = copy.deepcopy(source.to_dict())
    edited = source.scaled(
        (1, 1, 1), vertices=VertexIndices((0, 1)), vertex_set_name="g"
    )
    assert edited.vertices == source.vertices
    assert edited.vertex_set("g").indices == (0, 1)
    stationary = source.rotated(
        (0, 0, 45),
        vertices=VertexIndices((0,)),
        pivot_m=(0, 0, 0),
        vertex_set_name="stationary",
    )
    assert stationary.vertices[0] == source.vertices[0]
    assert stationary.vertex_set("stationary").indices == (0,)
    removed = edited.translated(
        (0, 0, 1), vertices=VertexSet("g"), vertex_set_name="g", membership="remove"
    )
    assert removed.vertex_set("g").indices == ()
    assert removed.vertices[0] == (0, 0, 1) and removed.vertices[1] == (1, 0, 1)
    assert source.to_dict() == saved
    edited.vertex_sets["g"] = VertexIndices(())
    edited.vertices[0] = (99, 99, 99)
    assert source.to_dict() == saved


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(membership="toggle"),
        dict(vertex_set_name=" "),
        dict(vertices=VertexSet("missing")),
    ],
)
def test_invalid_edit_is_atomic_even_without_capture(kwargs):
    source = panel({"g": [1]})
    saved = copy.deepcopy(source.to_dict())
    with pytest.raises(ValueError):
        source.translated((0, 0, 1), **kwargs)
    assert source.to_dict() == saved


def test_deletion_remaps_overlapping_sets_keeps_empty_and_isolated_vertices():
    source = panel({"g": [1, 4], "h": [0, 3], "deleted": [1], "empty": []})
    saved = copy.deepcopy(source.to_dict())
    result = source.deleted_vertices(VertexIndices((1,)), vertex_set_name="operation")
    assert result.vertices == [source.vertices[i] for i in (0, 2, 3, 4)]
    assert result.triangles == [(0, 2, 3)]
    assert result.vertex_set("g").indices == (3,)
    assert result.vertex_set("h").indices == (0, 2)
    assert (
        result.vertex_set("deleted").indices
        == result.vertex_set("empty").indices
        == result.vertex_set("operation").indices
        == ()
    )
    assert result.vertices[1] == source.vertices[2]  # retained isolated survivor
    assert source.to_dict() == saved
    unchanged = source.deleted_vertices(VertexIndices(()))
    assert unchanged.to_dict() == saved and unchanged.vertices is not source.vertices
    with pytest.raises(ValueError, match="Nonempty"):
        source.deleted_vertices(None)
    assert source.to_dict() == saved


def test_batch_named_capture_metadata_is_host_owned_and_source_independent():
    source = panel({"g": [0, 1], "empty": []})
    expected = source.translated(
        (0, 0, 1), vertices=VertexSet("g"), vertex_set_name="g", membership="remove"
    )

    class InspectingKernel(PythonMeshTransformKernel):
        def execute(self, request):
            assert request.sources[0].vertex_sets == ()
            assert request.instances[0].vertex_indices == (0, 1)
            source.vertex_sets["g"] = VertexIndices((4,))
            return super().execute(request)

    result = MeshBatchService(InspectingKernel()).transform(
        [source],
        [
            MeshInstance(
                0,
                MeshTransform((0, 0, 1)),
                VertexSet("g"),
                vertex_set_name="g",
                membership="remove",
            )
        ]
        * 2,
    )
    assert all(m.to_dict() == expected.to_dict() for m in result.meshes)
    assert (
        result.input_vertex_set_memberships == 2
        and result.output_vertex_set_memberships == 0
    )
    result.meshes[0].vertex_sets["g"] = VertexIndices((3,))
    assert result.meshes[1].vertex_set("g").indices == ()


def test_batch_bounds_result_memberships_and_empty_set_entries_before_execution():
    class NeverExecute(PythonMeshTransformKernel):
        def execute(self, request):
            raise AssertionError("Budget must fail before kernel execution")

    source = panel({"g": [0, 1]})
    with pytest.raises(ValueError, match="membership budget"):
        MeshBatchService(NeverExecute()).transform(
            [source],
            [MeshInstance(0, vertex_set_name="g")],
            MeshBatchBudget(max_vertex_set_memberships=6),
        )
    empty_groups = panel({"g": []})
    with pytest.raises(ValueError, match="set count budget"):
        MeshBatchService(NeverExecute()).transform(
            [empty_groups], [MeshInstance(0)] * 2, MeshBatchBudget(max_vertex_sets=2)
        )
    shrinking = MeshBatchService(PythonMeshTransformKernel()).transform(
        [source],
        [MeshInstance(0, vertex_set_name="g", membership="remove")],
        MeshBatchBudget(max_vertex_set_memberships=2),
    )
    assert shrinking.meshes[0].vertex_set("g").indices == ()
    event = Event()
    event.set()
    from waxworks.mesh import MeshTransformStopped

    with pytest.raises(MeshTransformStopped):
        MeshBatchService(PythonMeshTransformKernel()).transform(
            [source], [MeshInstance(0)], MeshBatchBudget(cancellation=event)
        )


def test_unnamed_edits_and_deletion_do_not_register_sets():
    source = panel()
    assert (
        source.translated(
            (0, 0, 1), vertices=VertexBox((0, 0, 0), (0, 0, 0))
        ).vertex_set_names()
        == ()
    )
    assert source.deleted_vertices(VertexIndices((1,))).vertex_set_names() == ()


def test_capture_revalidates_legacy_mapping_and_indices():
    source = panel({"g": [4]})
    source.vertices.pop()
    with pytest.raises(ValueError):
        source.translated((0, 0, 0))
    source = panel()
    source.vertex_sets["bad"] = VertexIndices((99,))
    with pytest.raises(ValueError, match="range"):
        source.translated((0, 0, 0))


def test_glb_preserves_named_sets_and_obj_explicitly_reports_omission():
    source = Mesh(
        "panel",
        "clay",
        [(0, 0, 0), (1, 0, 0), (0, 1, 0)],
        [(0, 1, 2)],
        {"g": [0, 2], "empty": []},
    )
    shader = Shader(
        "waxworks.shader.test",
        "clay",
        "Clay",
        "Test",
        parameters=shader_parameters(color=(0.3, 0.4, 0.5)),
    ).to_dict()
    binary = encode_glb([source], [shader], {"copyright": "Original test"})
    size, kind = struct.unpack_from("<I4s", binary, 12)
    assert kind == b"JSON"
    doc = json.loads(binary[20 : 20 + size])
    assert doc["meshes"][0]["extras"]["waxworks_vertex_sets"] == {
        "empty": [],
        "g": [0, 2],
    }
    assert "Named vertex sets omitted" in obj_text([source])


def test_glb_remaps_membership_after_uv_vertex_splits():
    from waxworks.assets.container_look import container_look

    look = container_look()
    shader = look.shaders[0].to_dict()
    source = Mesh(
        "panel",
        shader["material_name"],
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)],
        [(0, 1, 2), (2, 1, 3)],
        {"shared": [1], "empty": []},
    )
    binary = encode_glb(
        [source],
        [shader],
        {"copyright": "Original"},
        textures=[t.to_dict() for t in look.textures],
    )
    size = struct.unpack_from("<I", binary, 12)[0]
    document = json.loads(binary[20 : 20 + size])
    delivered = document["meshes"][0]
    assert (
        document["accessors"][delivered["primitives"][0]["attributes"]["POSITION"]][
            "count"
        ]
        == 6
    )
    assert delivered["extras"]["waxworks_vertex_sets"] == {
        "empty": [],
        "shared": [1, 4],
    }


def test_metadata_capture_and_bounded_merge_check_cancellation():
    from waxworks.models.mesh_selection import _algebra, _capture_sets

    calls = 0

    def checkpoint():
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("cancelled")

    with pytest.raises(RuntimeError, match="cancelled"):
        _algebra(
            VertexIndices(tuple(range(2000))),
            VertexIndices(()),
            "add",
            checkpoint=checkpoint,
        )
    calls = 0
    with pytest.raises(RuntimeError, match="cancelled"):
        _capture_sets(
            {"a": VertexIndices(()), "b": VertexIndices(())}, 5, checkpoint=checkpoint
        )


def test_capture_rejects_raw_list_values_after_legacy_mapping_mutation():
    source = panel()
    source.vertex_sets["bad"] = [0, 1]
    with pytest.raises(ValueError, match="immutable VertexIndices"):
        source.translated((0, 0, 0))


def test_glb_uses_one_snapshot_for_uvs_geometry_and_membership(monkeypatch):
    import waxworks.asset_pack.glb_export as exporter
    from waxworks.assets.container_look import container_look

    look = container_look()
    shader = look.shaders[0].to_dict()
    source = Mesh(
        "panel",
        shader["material_name"],
        [(0, 0, 0), (1, 0, 0), (0, 1, 0)],
        [(0, 1, 2)],
        {"g": [0]},
    )
    original = exporter.triangle_uvs

    def mutate_after_capture(vertices, faces, scale):
        source.vertices[0] = (100, 100, 100)
        source.triangles[0] = (2, 1, 0)
        source.vertex_sets["g"] = VertexIndices((2,))
        return original(vertices, faces, scale)

    monkeypatch.setattr(exporter, "triangle_uvs", mutate_after_capture)
    binary = encode_glb(
        [source],
        [shader],
        {"copyright": "Original"},
        textures=[t.to_dict() for t in look.textures],
    )
    size = struct.unpack_from("<I", binary, 12)[0]
    document = json.loads(binary[20 : 20 + size])
    assert document["meshes"][0]["extras"]["waxworks_vertex_sets"] == {"g": [0]}
    accessor = document["accessors"][
        document["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    ]
    assert accessor["max"] == [1.0, 0.0, 0.0]
    assert len(document["meshes"][0]["primitives"]) == 1
