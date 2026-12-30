"""Internal fine-first representation mechanics; authoring uses shared actions."""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_surface import actions, triangles
from waxworks.mesh import (
    DrawStroke,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    SurfaceDistance,
)
from waxworks.models._mesh_detail import _MidpointDetailBasis


def prepare(levels=1):
    source = triangles()
    fine = source
    parents = []
    for _ in range(levels):
        edges = sorted(
            {
                tuple(sorted((a, b)))
                for f in fine.faces
                for a, b in zip(f, f[1:] + f[:1])
            }
        )
        result = actions().split_mesh_edges(fine, edges)
        parents.extend(result.edge_parents)
        fine = result.materialize()
    return source, fine, parents


@pytest.mark.parametrize("levels", [1, 2])
def test_identity_and_affine_authored_surface_reconstruct_with_exact_sets(levels):
    source, fine, parents = prepare(levels)
    basis = _MidpointDetailBasis.capture(source, fine, parents)
    for authored in [fine, fine.scaled((1.1, 0.9, 1.2)).translated((0.2, -0.1, 0.3))]:
        before = authored.to_dict()
        field = basis.encode(authored, tolerance_m=1e-12)
        reconstructed = basis.materialize(field)
        np.testing.assert_allclose(
            reconstructed.vertices, authored.vertices, atol=1e-12, rtol=0
        )
        assert (
            reconstructed.faces == authored.faces
            and reconstructed.vertex_sets == authored.vertex_sets
        )
        assert authored.to_dict() == before


def test_fine_only_brush_effect_is_lost_without_residuals_but_retained_by_encoding():
    source, fine, parents = prepare()
    k, a, b = next(p for p in parents if fine.vertices[p[0]] == (0.0, 0.0, 1.0))
    centre = fine.vertices[k]
    authored = (
        actions()
        .sculpt_mesh(
            fine,
            DrawStroke(
                seed_vertex=k,
                centre_m=centre,
                distance_mode=SurfaceDistance.EUCLIDEAN,
                radius_m=0.1,
                strength=1,
                normal_m=(0, 0, 1),
                height_m=0.025,
            ),
        )
        .materialize()
    )
    basis = _MidpointDetailBasis.capture(source, fine, parents)
    field = basis.encode(authored, tolerance_m=1e-12)
    coarse_only = basis.materialize(
        replace(field, residuals_m=tuple((0.0, 0.0, 0.0) for _ in parents))
    )
    assert (
        np.linalg.norm(np.array(coarse_only.vertices[k]) - authored.vertices[k]) > 0.02
    )
    result = basis.materialize(field)
    np.testing.assert_allclose(result.vertices, authored.vertices, atol=1e-12, rtol=0)

    def normals(m):
        t = np.array(m.vertices)[np.array(m.faces)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        return n / np.linalg.norm(n, axis=1)[:, None]

    np.testing.assert_allclose(normals(result), normals(authored), atol=1e-12, rtol=0)


def test_second_level_uses_authored_parent_positions_and_preserves_independent_detail():
    source, fine, parents = prepare(2)
    parent = parents[0][0]
    child = next(i for i, a, b in parents if parent in (a, b))
    delta = np.zeros((len(fine.vertices), 3))
    delta[parent] = (0.004, 0.002, 0.003)
    delta[child] = (-0.002, 0.005, 0.001)
    authored = actions().displace_mesh(fine, delta.tolist())
    basis = _MidpointDetailBasis.capture(source, fine, parents)
    field = basis.encode(authored, tolerance_m=1e-12)
    np.testing.assert_allclose(
        basis.materialize(field).vertices, authored.vertices, atol=1e-12, rtol=0
    )


def test_protected_original_and_generated_coordinates_are_exact_and_inputs_independent():
    source, fine, parents = prepare()
    held = [0, parents[0][0]]
    basis = _MidpointDetailBasis.capture(source, fine, parents, protected_vertices=held)
    saved = fine.to_dict()
    field = basis.encode(fine, tolerance_m=1e-12)
    source.vertices[0] = (999, 999, 999)
    fine.vertices[0] = (888, 888, 888)
    reconstructed = basis.materialize(field)
    assert [reconstructed.vertices[i] for i in held] == [
        tuple(saved["vertices"][i]) for i in held
    ]
    bad = PolygonMesh(**saved)
    bad.vertices[held[1]] = (0.1, 0.2, 0.3)
    with pytest.raises(ValueError, match="Protected"):
        basis.encode(bad, tolerance_m=1e-12)


@pytest.mark.parametrize("kind", ["missing", "duplicate", "forward", "wrong-midpoint"])
def test_incorrect_midpoint_ancestry_is_rejected(kind):
    source, fine, parents = prepare()
    parents = list(parents)
    if kind == "missing":
        parents.pop()
    elif kind == "duplicate":
        parents[1] = parents[0]
    elif kind == "forward":
        i, a, b = parents[0]
        parents[0] = (i, i, b)
    else:
        fine.vertices[parents[0][0]] = (0.1, 0.2, 0.3)
    with pytest.raises(ValueError):
        _MidpointDetailBasis.capture(source, fine, parents)


@pytest.mark.parametrize("kind", ["topology", "sets", "nonfinite", "basis", "count"])
def test_encoding_identity_and_malformed_field_are_rejected(kind):
    source, fine, parents = prepare()
    basis = _MidpointDetailBasis.capture(source, fine, parents)
    field = basis.encode(fine, tolerance_m=1e-12)
    with pytest.raises(ValueError):
        if kind == "topology":
            bad = PolygonMesh(
                fine.name,
                fine.role,
                list(fine.vertices),
                list(reversed(fine.faces)),
                fine.vertex_sets,
            )
            basis.encode(bad, tolerance_m=1e-12)
        elif kind == "sets":
            basis.encode(fine.with_vertex_set("extra"), tolerance_m=1e-12)
        elif kind == "nonfinite":
            basis.materialize(
                replace(
                    field, residuals_m=((float("nan"), 0, 0),) + field.residuals_m[1:]
                )
            )
        elif kind == "basis":
            basis.materialize(replace(field, basis_sha256="0" * 64))
        else:
            basis.materialize(replace(field, coarse_positions_m=()))


def test_budget_and_cancellation_reject_without_mutating_source():
    source, fine, parents = prepare()
    before = fine.to_dict()
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        _MidpointDetailBasis.capture(
            source, fine, parents, budget=MeshTopologyBudget(cancellation=stop)
        )
    with pytest.raises(ValueError, match="budget"):
        _MidpointDetailBasis.capture(
            source, fine, parents, budget=MeshTopologyBudget(max_vertices=8)
        )
    assert fine.to_dict() == before


def test_faithful_encoding_is_not_a_surface_validity_certificate():
    source, fine, parents = prepare()
    k = next(i for i, a, b in parents if fine.vertices[i] == (0.0, 0.0, 1.0))
    bad = PolygonMesh(**fine.to_dict())
    bad.vertices[k] = (3.0, 0.0, 1.0)
    v = np.array(fine.vertices)[np.array(fine.faces)]
    w = np.array(bad.vertices)[np.array(bad.faces)]
    a = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    b = np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])
    assert np.any(np.sum(a * b, axis=1) < 0)
    basis = _MidpointDetailBasis.capture(source, fine, parents)
    rebuilt = basis.materialize(basis.encode(bad, tolerance_m=1e-12))
    np.testing.assert_allclose(rebuilt.vertices, bad.vertices, atol=1e-12, rtol=0)


def test_materialization_obeys_its_own_budget_and_cancellation():
    source, fine, parents = prepare()
    basis = _MidpointDetailBasis.capture(source, fine, parents)
    field = basis.encode(fine, tolerance_m=1e-12)
    with pytest.raises(ValueError, match="budget"):
        basis.materialize(field, budget=MeshTopologyBudget(max_vertices=8))
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        basis.materialize(field, budget=MeshTopologyBudget(cancellation=stop))
