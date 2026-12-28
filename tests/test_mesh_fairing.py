"""MESH-34: geometric FEM fairing, numerical residual and explicit failure fixtures."""

import numpy as np
import pytest

from tests.test_mesh_surface import actions, triangles
from waxworks.mesh import FairingStroke, MeshTransform, PolygonMesh, VertexIndices
from waxworks.models.mesh_fairing import _system


def obtuse_tetrahedron():
    return PolygonMesh(
        "obtuse",
        "primitive",
        [(0, 0, 0), (2, 0, 0), (0.15, 0.1, 0), (0.4, 0.2, 1)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    )


def test_obtuse_element_assembly_is_symmetric_positive_definite_without_edge_clamp():
    m = obtuse_tetrahedron()
    apply, _, _, meta = _system(
        m.vertices, m.faces, tuple(range(4)), 0.005, lambda: None
    )
    matrix = apply(np.eye(4))
    assert meta["negative_element_weights"] > 0
    np.testing.assert_allclose(matrix, matrix.T, atol=1e-14, rtol=0)
    assert np.linalg.eigvalsh(matrix).min() > 0


def test_fixed_planar_patch_and_protected_positions_are_preserved():
    m = actions().refine_mesh(triangles(), target_edge_m=0.8).materialize()
    centre = next(i for i, p in enumerate(m.vertices) if tuple(p) == (0, 0, 1))
    m.vertices[centre] = (0.11, 0.03, 1)
    protected = VertexIndices(tuple(i for i in range(len(m.vertices)) if i != centre))
    r = actions().sculpt_mesh(
        m,
        FairingStroke(
            seed_vertex=centre,
            radius_m=2,
            strength=1,
            time_step_m2=0.005,
            protected_vertices=protected,
        ),
    )
    out = r.materialize()
    np.testing.assert_allclose(
        out.vertices[centre], m.vertices[centre], atol=1e-12, rtol=0
    )
    for i in protected.indices:
        assert out.vertices[i] == m.vertices[i]
    for report in r.to_dict()["diagnostics"]["solver_history"]:
        assert report["independently_recomputed"]
        assert all(
            a <= b
            for a, b in zip(
                report["absolute_residual_norms"], report["residual_thresholds"]
            )
        )


def test_raw_proposal_residual_and_rigid_scaled_equivariance():
    m = obtuse_tetrahedron()
    args = dict(
        seed_vertex=0,
        radius_m=100,
        strength=1,
        iterations=1,
        max_displacement_m=10,
        time_step_m2=1e-5,
        solver_relative_tolerance=1e-10,
    )
    r = actions().sculpt_mesh(m, FairingStroke(**args))
    out = r.materialize()
    report = r.to_dict()["diagnostics"]
    assert report["line_search_halvings"] == [0]
    apply, rhs, _, _ = _system(
        m.vertices, m.faces, tuple(range(4)), args["time_step_m2"], lambda: None
    )
    residual = np.linalg.norm(
        rhs - apply(np.asarray(out.vertices) - m.vertices), axis=0
    )
    assert np.all(
        residual
        <= np.asarray(report["solver_history"][0]["residual_thresholds"]) * 1.05
    )
    transform = MeshTransform(translation_m=(10, 3, -2), rotation_degrees=(30, -20, 45))
    moved = m.transformed(transform)
    other = actions().sculpt_mesh(moved, FairingStroke(**args)).materialize()
    np.testing.assert_allclose(
        other.vertices, out.transformed(transform).vertices, atol=1e-8, rtol=0
    )
    scaled = (
        actions()
        .sculpt_mesh(
            m.scaled((3, 3, 3)),
            FairingStroke(**dict(args, time_step_m2=9 * args["time_step_m2"])),
        )
        .materialize()
    )
    np.testing.assert_allclose(
        scaled.vertices, np.asarray(out.vertices) * 3, atol=1e-8, rtol=0
    )


@pytest.mark.parametrize("zero", ["time", "strength"])
def test_zero_behavior_and_source_independent_named_capture(zero):
    m = obtuse_tetrahedron().with_vertex_set("existing")
    before = m.to_dict()
    args = dict(
        seed_vertex=0,
        radius_m=100,
        time_step_m2=0 if zero == "time" else 0.005,
        strength=0 if zero == "strength" else 0.5,
    )
    r = actions().sculpt_mesh(m, FairingStroke(**args), vertex_set_name="participants")
    out = r.materialize()
    assert out.vertices == m.vertices and m.to_dict() == before
    assert out.vertex_set("existing").indices == tuple(range(4))
    assert out.vertex_set("participants").indices == tuple(range(4))
    report = r.to_dict()["diagnostics"]["solver_history"][0]
    assert report["identity"] and report["iterations"] == 0
    if zero == "strength":
        assert not report["independently_recomputed"]


def test_solver_nonconvergence_is_atomic_and_limits_are_explicit():
    m = obtuse_tetrahedron()
    saved = m.to_dict()
    with pytest.raises(ValueError, match="converge"):
        actions().sculpt_mesh(
            m,
            FairingStroke(
                seed_vertex=0, radius_m=100, solver_max_iterations=1, time_step_m2=0.005
            ),
            vertex_set_name="failed",
        )
    assert m.to_dict() == saved
    for kwargs in (
        dict(time_step_m2=-1),
        dict(solver_max_iterations=0),
        dict(solver_relative_tolerance=1e-20),
    ):
        with pytest.raises(ValueError):
            FairingStroke(seed_vertex=0, radius_m=1, **kwargs)
