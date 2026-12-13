"""Named fields work across regions without duplicating vertices."""

import pytest

np = pytest.importorskip("numpy")
WeightedMesh = pytest.importorskip("waxworks.mesh_preview.weighted_mesh").WeightedMesh


def test_overlapping_masks_drive_different_operations():
    mesh = WeightedMesh(
        [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]],
        [[0, 1, 2], [2, 1, 3]],
        {"anchor": [1, 0.5, 0.5, 0], "bend": [0, 0.5, 0.5, 1], "fleck": [0, 1, 0, 0]},
        face_regions={"a": (0, 1), "b": (1, 2)},
    )
    moved = mesh.displace("bend", [0, 0, 1]).displace("fleck", [0, 0, 0.2])
    assert np.allclose(moved.vertices[:, 2], [0, 0.7, 0.5, 1])
    assert np.array_equal(mesh.faces, moved.faces)
    assert moved.face_regions == mesh.face_regions
    assert not mesh.vertices[:, 2].any()
    assert np.allclose(np.linalg.norm(moved.vertex_normals(), axis=1), 1)
    assert np.allclose(moved.blend({"anchor": [1, 0], "bend": [0, 1]})[1], [0.5, 0.5])
    assert np.allclose(
        moved.blend({"anchor": mesh.vertices, "bend": moved.vertices})[:, 2],
        [0, 0.35, 0.25, 1],
    )
    with pytest.raises(ValueError):
        mesh.blend({"fleck": [1, 0, 0]})


@pytest.mark.parametrize(
    "values", [[0, 1], [1, 1, 2], [0, -0.1, 0.1], [0, float("nan"), 0.5]]
)
def test_invalid_vertex_weights(values):
    with pytest.raises(ValueError):
        WeightedMesh(np.eye(3), [[0, 1, 2]], {"mask": values})


def test_curve_deformer_preserves_sections_and_replays_out_of_order():
    binding = pytest.importorskip("waxworks.mesh_preview.curve_deformer").CurveDeformer
    ring = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]])
    mesh = WeightedMesh(
        np.vstack([ring + [0, 0, i] for i in range(4)]),
        [[0, 1, 4], [4, 5, 8], [8, 9, 12]],
        {"mask": np.linspace(0, 1, 16)},
    )
    bind = binding(mesh, anchor=1)
    straight = np.column_stack([np.zeros((4, 2)), np.arange(4)])
    assert np.allclose(bind.deform(straight).vertices, mesh.vertices)
    curve = np.array(
        [[0.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.5, 1.0, 2.0], [0.5, 2.0, 2.0]]
    )
    size = np.array([1.0, 0.8, 0.6, 0.3])
    result = bind.deform(curve, size)
    sections = result.vertices.reshape(4, 4, 3)
    assert np.allclose(sections.mean(1), curve)
    assert np.allclose(np.linalg.norm(sections - curve[:, None], axis=2), size[:, None])
    x, y, t = bind.parallel_transport_frames(curve)
    assert np.allclose(np.cross(x, y), t)
    assert np.array_equal(mesh.vertex_weights["mask"], result.vertex_weights["mask"])
    bind.deform(straight)
    assert np.array_equal(bind.deform(curve, size).vertices, result.vertices)
    with pytest.raises(ValueError):
        bind.deform(curve[:-1])
    with pytest.raises(ValueError):
        bind.deform(straight * 0)
    with pytest.raises(ValueError):
        bind.deform(curve, -1)
