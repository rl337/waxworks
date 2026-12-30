"""Independent local accommodation geometry/intent tests; no optimizer dependency."""

import numpy as np
import pytest

from tests.test_mesh_surface import actions, triangles
from waxworks.models._brush_accommodation import _AccommodationProblem


def accommodation_fixture():
    source = triangles().scaled((0.05, 0.001, 0.04))
    edges = sorted(
        {tuple(sorted((a, b))) for f in source.faces for a, b in zip(f, f[1:] + f[:1])}
    )
    split = actions().split_mesh_edges(source, edges)
    fine = split.materialize()
    v = np.array(fine.vertices)
    core = next(
        i for i, p in enumerate(v) if np.allclose(p, (0, 0, 0.04), atol=1e-14, rtol=0)
    )
    neighbor = next(
        i
        for i, p in enumerate(v)
        if np.allclose(p, (0, -0.001, 0.04), atol=1e-14, rtol=0)
    )
    good = v.copy()
    good[core, 2] += 0.00015
    requested = good.copy()
    requested[neighbor, 1] += 0.0015
    caps = np.zeros(len(v))
    caps[len(source.vertices) :] = 0.0025
    f = np.array(fine.faces)
    owners = {}
    for i, face in enumerate(f):
        for a, b in zip(face, np.roll(face, -1)):
            owners.setdefault(tuple(sorted((int(a), int(b)))), []).append(i)
    t = v[f]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    features = [e for e, pair in owners.items() if n[pair[0]] @ n[pair[1]] < 0.5]
    weights = np.ones((1, len(v))) / len(v)
    problem = _AccommodationProblem(
        v,
        requested,
        f,
        caps,
        core_ids=[core],
        protected_ids=list(range(8)),
        response_weights=weights,
        response_tolerance_m=0.0001,
        intentional_edges=features,
    )
    witness = ((good - requested)[problem.free] / problem.scale).ravel()
    return problem, witness, neighbor, core


def test_frozen_quality_reference_rejects_a_modest_increment_that_ratchets_past_limit():
    f = [[0, 1, 2], [1, 0, 3]]

    def points(angle):
        return np.array(
            [
                [0.0, 0, 0],
                [1.0, 0, 0],
                [0, 1.0, 0],
                [0, -1.0, np.tan(np.radians(angle))],
            ]
        )

    source, current, requested = points(0), points(24), points(26)
    reset = _AccommodationProblem(
        current, requested, f, np.zeros(4), maximum_motion_m=0.1
    )
    cumulative = _AccommodationProblem(
        current,
        requested,
        f,
        np.zeros(4),
        quality_reference=source,
        maximum_motion_m=0.1,
    )
    assert reset.assess(np.zeros(0))["feasible"]
    assert not cumulative.assess(np.zeros(0))["feasible"]
    np.testing.assert_array_equal(cumulative.original, reset.original)
    np.testing.assert_array_equal(cumulative.requested, reset.requested)
    np.testing.assert_array_equal(cumulative.motion_origin, reset.motion_origin)


def test_quality_motion_and_current_protected_targets_are_distinct_copied_references():
    p, _, _, _ = accommodation_fixture()
    reference = p.original.copy()
    current = reference + np.array([0.001, 0, 0])
    weights = p.weights.copy()
    q = _AccommodationProblem(
        current,
        current,
        p.faces,
        np.zeros(len(current)),
        protected_ids=[0],
        response_weights=weights,
        quality_reference=reference,
        motion_origin=reference,
        maximum_motion_m=0.002,
        intentional_edges=[
            tuple(e)
            for e in (
                {
                    tuple(sorted((int(a), int(b))))
                    for face in p.faces
                    for a, b in zip(face, np.roll(face, -1))
                }
                - set(map(tuple, p.edges))
            )
        ],
    )
    assert (
        q.assess(np.zeros(0))["feasible"] and q.assess(np.zeros(0))["protected_exact"]
    )
    assert q.requested[0, 0] != q.quality_reference[0, 0]
    assert q.assess(np.zeros(0))["maximum_motion_m"] == pytest.approx(0.001)
    np.testing.assert_array_equal(q.weights, weights)
    reference[:] = 999
    current[:] = 998
    assert np.max(abs(q.quality_reference)) < 1 and np.max(abs(q.motion_origin)) < 1


@pytest.mark.parametrize("reverse_faces", [False, True])
def test_edge_limits_use_actual_canonical_keys_independent_of_face_order(reverse_faces):
    v = np.array([[0.0, 0, 0], [1.0, 0, 0], [0, 1.0, 0], [0, -1.0, 0]])
    q = v.copy()
    q[3, 2] = np.tan(np.radians(26))
    f = [[0, 1, 2], [1, 0, 3]]
    if reverse_faces:
        f = f[::-1]
    p = _AccommodationProblem(
        v, q, f, np.zeros(4), maximum_motion_m=1, edge_turn_limits=[(1, 0, 27.0)]
    )
    assert p.assess(np.zeros(0))["feasible"]
    for invalid in [[(2, 3, 27.0)], [(0, 1, 27.0), (1, 0, 28.0)]]:
        with pytest.raises(ValueError, match="edge turn limit"):
            _AccommodationProblem(v, q, f, np.zeros(4), edge_turn_limits=invalid)


def test_constructive_witness_retains_requested_core_and_repairs_invalid_neighbor():
    p, z, neighbor, core = accommodation_fixture()
    assert not p.assess(np.zeros(p.dimension))["feasible"]
    q = p.positions(z)
    r = p.assess(z)
    assert r["feasible"], r
    assert r["maximum_core_error_m"] == 0 and r["maximum_correction_m"] <= 0.0025
    assert r["protected_exact"] and r["outside_correction_exact"]
    np.testing.assert_array_equal(q[core], p.requested[core])
    assert np.linalg.norm(q[neighbor] - p.requested[neighbor]) > 0.001


@pytest.mark.parametrize("where", ["requested", "witness"])
def test_analytic_geometry_and_objective_derivatives_match_central_differences(where):
    p, witness, _, _ = accommodation_fixture()
    z = np.zeros(p.dimension) if where == "requested" else 0.8 * witness
    values, J = p.evaluate(z, jacobian=True)
    epsilon = 1e-5
    for k in range(p.dimension):
        d = np.zeros(p.dimension)
        d[k] = epsilon
        numerical = (p.evaluate(z + d) - p.evaluate(z - d)) / (2 * epsilon)
        np.testing.assert_allclose(J[:, k], numerical, atol=3e-5, rtol=3e-5)
    direction = np.linspace(-0.3, 0.2, p.dimension)
    numerical = (
        p.objective(z + epsilon * direction) - p.objective(z - epsilon * direction)
    ) / (2 * epsilon)
    assert abs(numerical - p.objective_gradient(z) @ direction) < 1e-9


def test_a_failed_proposal_with_no_accommodation_freedom_stays_failed():
    p, z, _, _ = accommodation_fixture()
    fixed = _AccommodationProblem(
        p.original,
        p.requested,
        p.faces,
        np.zeros(len(p.original)),
        core_ids=list(p.core),
    )
    assert fixed.dimension == 0 and not fixed.assess(np.zeros(0))["feasible"]


def test_holds_and_core_do_not_become_accommodation_variables():
    p, z, _, core = accommodation_fixture()
    q = p.positions(z)
    assert core not in p.free and not set(range(8)) & set(p.free)
    np.testing.assert_array_equal(q[:8], p.original[:8])
    with pytest.raises(ValueError, match="protected"):
        requested = p.requested.copy()
        requested[0, 0] += 0.001
        _AccommodationProblem(p.original, requested, p.faces, p.caps, protected_ids=[0])


def test_correction_and_band_response_limits_are_independent_requirements():
    p, z, _, _ = accommodation_fixture()
    excess = z.copy()
    excess[:3] = [1.1, 0, 0]
    assert not p.assess(excess)["feasible"]
    broad = np.tile([0.2, 0, 0], len(p.free))
    assert p.assess(broad)["maximum_response_error_m"] > p.response_tolerance


def test_capture_and_trial_inputs_are_independent_and_halo_is_required():
    p, z, _, _ = accommodation_fixture()
    original = p.original.copy()
    requested = p.requested.copy()
    copy = _AccommodationProblem(original, requested, p.faces, p.caps)
    original[:] = 999
    requested[:] = 888
    assert np.max(abs(copy.original)) < 1 and np.max(abs(copy.requested)) < 1
    with pytest.raises(ValueError, match="halo"):
        _AccommodationProblem(p.original, p.requested, p.faces[1:], p.caps)


def test_declared_crease_class_changes_only_its_turn_allowance():
    p, z, _, _ = accommodation_fixture()
    strict = _AccommodationProblem(
        p.original, p.requested, p.faces, p.caps, core_ids=list(p.core)
    )
    assert len(strict.edges) > len(p.edges)
    assert (
        strict.orientation_floor == p.orientation_floor
        and strict.quality_floor == p.quality_floor
    )


def test_accommodation_geometry_is_covariant_under_a_rigid_frame_change():
    p, z, _, _ = accommodation_fixture()
    rotation, _ = np.linalg.qr(
        np.array([[0.3, 0.8, 0.1], [-0.2, 0.4, 0.7], [0.6, 0.1, -0.3]])
    )
    if np.linalg.det(rotation) < 0:
        rotation[:, 0] *= -1
    translation = np.array([0.2, -0.3, 0.4])
    all_edges = {
        tuple(sorted((int(a), int(b))))
        for face in p.faces
        for a, b in zip(face, np.roll(face, -1))
    }
    features = sorted(all_edges - set(map(tuple, p.edges)))
    moved = _AccommodationProblem(
        p.original @ rotation + translation,
        p.requested @ rotation + translation,
        p.faces,
        p.caps,
        core_ids=list(p.core),
        protected_ids=list(p.protected),
        response_weights=p.weights,
        response_tolerance_m=p.response_tolerance,
        intentional_edges=features,
    )
    rotated = (z.reshape(-1, 3) @ rotation).ravel()
    np.testing.assert_allclose(
        moved.positions(rotated),
        p.positions(z) @ rotation + translation,
        atol=1e-15,
        rtol=0,
    )
    assert moved.assess(rotated)["feasible"]
    assert abs(moved.objective(rotated) - p.objective(z)) < 1e-12


@pytest.mark.parametrize("magnitude", [0.0, 1.0, 30.0])
def test_hard_correction_ball_mapping_and_derivative_near_its_boundary(magnitude):
    from waxworks.models._brush_accommodation import _interior_ball_coordinates

    p, _, _, _ = accommodation_fixture()
    u = np.linspace(-1, 1, p.dimension) * magnitude
    z, D = _interior_ball_coordinates(p, u)
    assert np.all(np.linalg.norm(z.reshape(-1, 3) * p.scale, axis=1) < p.caps[p.free])
    epsilon = 1e-5
    for k in range(min(9, p.dimension)):
        step = np.zeros(p.dimension)
        step[k] = epsilon
        a, _ = _interior_ball_coordinates(p, u + step)
        b, _ = _interior_ball_coordinates(p, u - step)
        expected = np.zeros(p.dimension)
        j, c = divmod(k, 3)
        expected[3 * j : 3 * j + 3] = D[j, :, c]
        np.testing.assert_allclose(
            (a - b) / (2 * epsilon), expected, atol=1e-8, rtol=1e-7
        )


def test_explicit_larger_variable_allowance_preserves_default_and_patch_bounds():
    from waxworks.models.mesh_primitives import UVSphere

    mesh = UVSphere(1).mesh(28)[0]
    v = np.array(mesh.vertices)
    f = np.array(mesh.triangles)
    caps = np.full(len(v), 0.001)
    assert 300 < len(v) <= 512
    with pytest.raises(ValueError, match="variable budget"):
        _AccommodationProblem(v, v, f, caps)
    p = _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=512)
    assert p.dimension == 3 * len(v)
    assert p.assess(np.zeros(p.dimension))["feasible"]
    with pytest.raises(ValueError, match="variable allowance"):
        _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=769)


def test_enlarged_allocation_is_explicit_and_does_not_change_the_math(monkeypatch):
    from waxworks.models.mesh_primitives import UVSphere

    mesh = UVSphere(1).mesh(34)[0]
    v, f = np.array(mesh.vertices), np.array(mesh.triangles)
    caps = np.full(len(v), .001)
    assert 512 < len(v) <= 768 and len(f) <= 2048
    with pytest.raises(ValueError, match="variable budget"):
        _AccommodationProblem(v, v, f, caps)
    with pytest.raises(ValueError, match="variable budget"):
        _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=512)
    p = _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=768)
    q = _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=600)
    zero = np.zeros(p.dimension)
    values, jacobian = p.evaluate(zero, jacobian=True)
    other, other_jacobian = q.evaluate(zero, jacobian=True)
    np.testing.assert_array_equal(values, other)
    np.testing.assert_array_equal(jacobian, other_jacobian)
    assert np.isfinite(jacobian).all() and p.assess(zero)==q.assess(zero)
    assert p.allocation['constraint_rows']==len(values)
    assert p.allocation['dense_jacobian_bytes']==jacobian.nbytes
    with pytest.raises(ValueError, match="variable allowance"):
        _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=769)
    with monkeypatch.context() as patch:
        def forbidden_allocation(*args, **kwargs):
            raise AssertionError("Memory preflight must precede dense allocation")

        patch.setattr(np, "eye", forbidden_allocation)
        with pytest.raises(ValueError, match="working memory"):
            _AccommodationProblem(v, v, f, caps, maximum_variable_vertices=768,maximum_working_bytes=1024)


def test_face_quality_floors_are_captured_finite_and_topology_bound():
    source = triangles()
    v = np.array(source.vertices)
    floors = np.full(len(source.faces), 0.9)
    p = _AccommodationProblem(
        v, v, source.faces, np.zeros(len(v)), face_quality_floors=floors
    )
    floors[:] = 0.1
    np.testing.assert_array_equal(p.quality_floors, np.full(len(source.faces), 0.9))
    assert not p.quality_floors.flags.writeable
    assert p.quality_floor == 0.5
    for invalid in [
        [],
        [0.5],
        np.full(len(source.faces), 0),
        np.full(len(source.faces), 1.1),
        np.full(len(source.faces), np.nan),
    ]:
        with pytest.raises(ValueError, match="face quality floors"):
            _AccommodationProblem(
                v, v, source.faces, np.zeros(len(v)), face_quality_floors=invalid
            )
