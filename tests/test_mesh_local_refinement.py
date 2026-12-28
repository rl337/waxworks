"""MESH-31/criterion52: selected refinement and nonlinear-map representation.

Original synthetic geometry; no course mesh or Blender runtime is required.
"""

import json
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_surface import actions, triangles, volume
from waxworks.cli import main
from waxworks.mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    VertexIndices,
)


def thin_prism(width=0.012):
    points = [
        (0, 0, 0),
        (1, 0, 0),
        (0.4, width, 0),
        (0.45, -width * (0.025 / 0.012), 0),
    ]
    points += [(x, y, -0.1) for x, y, z in points]
    faces = [(0, 1, 2), (1, 0, 3), (4, 6, 5), (5, 7, 4)]
    ring = [0, 3, 1, 2]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.extend([(a, a + 4, b + 4), (a, b + 4, b)])
    return (
        PolygonMesh("thin-strip", "primitive", points, faces)
        .with_vertex_set("corner", VertexIndices([0, 1, 2, 3]))
        .with_vertex_set("fixed", VertexIndices([4, 5, 6, 7]))
    )


def assert_closed(mesh):
    edges = {}
    for face in mesh.faces:
        for a, b in zip(face, face[1:] + face[:1]):
            edges[a, b] = edges.get((a, b), 0) + 1
    assert all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items())
    assert len(mesh.vertices) - len(edges) // 2 + len(mesh.faces) == 2


def test_selected_shared_edge_and_midpoint_eligibility_preserve_surface_sets():
    source = triangles()
    saved = source.to_dict()
    result = actions().refine_mesh(
        source,
        target_edge_m=0.55,
        vertices=VertexIndices([0, 1]),
        vertex_set_name="new",
    )
    out = result.materialize()
    record = result.to_dict()
    report = record["diagnostics"]
    assert (
        source.to_dict() == saved
        and out.vertices[: len(source.vertices)] == source.vertices
    )
    assert out.vertex_set("original").indices == source.vertex_set("original").indices
    eligible = {0, 1}
    for i, a, b in result.edge_parents:
        assert a in eligible and b in eligible
        eligible.add(i)
        np.testing.assert_array_equal(
            out.vertices[i], (np.asarray(out.vertices[a]) + out.vertices[b]) / 2
        )
    assert len(result.edge_parents) == 3
    assert out.vertex_set("new").indices == tuple(
        range(len(source.vertices), len(out.vertices))
    )
    assert volume(out) == pytest.approx(volume(source))
    assert_closed(out)
    assert report["selection"] == "both-endpoints" and report["closure_midpoints"] == 0
    assert (
        report["eligible_overlong_edges_remaining"] == 0
        and report["maximum_eligible_edge_m"] <= 0.55
    )
    assert report["after"]["max_edge_m"] > 0.55
    assert len(set(result.face_sources)) == len(source.faces)


@pytest.mark.parametrize("selection", [VertexIndices([]), VertexIndices([0])])
def test_no_eligible_edge_is_identity_without_automatic_membership(selection):
    source = triangles()
    out = (
        actions()
        .refine_mesh(source, target_edge_m=0.001, vertices=selection)
        .materialize()
    )
    assert out.to_dict() == source.to_dict()


def test_omitted_selection_matches_explicit_all_and_cli(tmp_path, capsys):
    source = triangles()
    global_result = actions().refine_mesh(source, target_edge_m=1)
    selected = actions().refine_mesh(
        source,
        target_edge_m=1,
        vertices=VertexIndices(list(range(len(source.vertices)))),
    )
    assert selected.materialize().to_dict() == global_result.materialize().to_dict()
    path = tmp_path / "mesh.json"
    path.write_text(json.dumps(source.to_dict()))
    assert (
        main(
            [
                "assets",
                "refine-mesh",
                "--input",
                str(path),
                "--target-edge-m",
                "1.1",
                "--vertices",
                "0",
                "1",
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["diagnostics"]["generated_vertices"] == 1


@pytest.mark.parametrize("selection", [[0, 1], VertexIndices([999])])
def test_bad_selection_is_atomic(selection):
    mesh = triangles()
    saved = mesh.to_dict()
    with pytest.raises(ValueError, match="selection|range"):
        actions().refine_mesh(mesh, target_edge_m=1, vertices=selection)
    assert mesh.to_dict() == saved


def test_local_refinement_limits_and_cancellation_are_atomic():
    mesh = triangles()
    saved = mesh.to_dict()
    ids = VertexIndices([0, 1])
    with pytest.raises(ValueError, match="depth"):
        actions().refine_mesh(mesh, target_edge_m=0.1, vertices=ids, max_passes=0)
    with pytest.raises(ValueError, match="budget"):
        actions().refine_mesh(
            mesh,
            target_edge_m=0.1,
            vertices=ids,
            budget=MeshTopologyBudget(max_vertices=len(mesh.vertices)),
        )
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        actions().refine_mesh(
            mesh,
            target_edge_m=0.1,
            vertices=ids,
            budget=MeshTopologyBudget(cancellation=stop),
        )
    assert mesh.to_dict() == saved


def map_and_error(mesh):
    points = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.faces)
    top = np.all(points[faces][:, :, 2] == 0, axis=1)
    delta = np.zeros_like(points)
    delta[points[:, 2] == 0, 2] = 0.6 * points[points[:, 2] == 0, 0] ** 2
    out = actions().displace_mesh(
        mesh,
        delta.tolist(),
        vertices=VertexIndices(np.flatnonzero(np.any(delta != 0, axis=1)).tolist()),
    )
    t = np.asarray(out.vertices)[faces[top]]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    c = points[faces[top]].mean(1)
    exact = np.column_stack([-1.2 * c[:, 0], np.zeros(len(c)), np.ones(len(c))])
    exact /= np.linalg.norm(exact, axis=1)[:, None]
    error = np.degrees(np.arccos(np.clip(np.sum(n * exact, axis=1), -1, 1)))
    height_error = abs(t[:, :, 2].mean(1) - 0.6 * c[:, 0] ** 2)
    return out, float(error.max()), float(error.mean()), float(height_error.max())


def test_reevaluation_converges_to_analytic_surface_and_keeps_feature_landmarks():
    original = thin_prism()
    mapped, old_max, old_mean, old_height = map_and_error(original)
    errors = []
    for target in [0.12, 0.06, 0.03]:
        result = actions().refine_mesh(
            original, target_edge_m=target, vertices=VertexIndices([0, 1, 2, 3])
        )
        out, maximum, mean, height = map_and_error(result.materialize())
        errors.append((maximum, mean, height))
        assert_closed(out)
        assert out.vertices[: len(original.vertices)] == mapped.vertices
        assert out.vertex_set("corner").indices == (0, 1, 2, 3)
        assert out.vertex_set("fixed").indices == (4, 5, 6, 7)
    assert old_max > 80 and errors[-1][0] < 25
    assert errors[-1][1] < old_mean / 10 and errors[-1][2] < old_height / 100
    assert all(b[0] < a[0] and b[2] < a[2] for a, b in zip(errors, errors[1:]))
    # Subdividing the already wrong triangles preserves their normals/surface.
    frozen_result = actions().refine_mesh(
        mapped, target_edge_m=0.03, vertices=VertexIndices([0, 1, 2, 3])
    )
    frozen = frozen_result.materialize()
    source_faces = np.asarray(mapped.faces)[:2]
    t = np.asarray(mapped.vertices)[source_faces]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    after = np.asarray(frozen.vertices)[np.asarray(frozen.faces)]
    nn = np.cross(after[:, 1] - after[:, 0], after[:, 2] - after[:, 0])
    nn /= np.linalg.norm(nn, axis=1)[:, None]
    owners = np.asarray(frozen_result.face_sources)
    top = owners < 2
    np.testing.assert_allclose(
        np.sum(nn[top] * n[owners[top]], axis=1), 1, atol=1e-10, rtol=0
    )


def test_regular_control_has_much_smaller_sampling_error():
    _, _, thin_mean, _ = map_and_error(thin_prism())
    _, _, regular_mean, _ = map_and_error(thin_prism(width=0.4))
    assert regular_mean < thin_mean / 2
