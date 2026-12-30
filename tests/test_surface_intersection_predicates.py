"""Geometric predicate regressions for thin shared edges and real intersections."""

import numpy as np
import pytest

from waxworks.models.mesh_union_validation import embedded_check


@pytest.mark.parametrize("scale", [0.001, 1, 1000])
@pytest.mark.parametrize("translation", [(0, 0, 0), (1000, 0.4, -3)])
def test_thin_shared_edge_is_distinct_from_coplanar_overlap_and_crossing(
    scale, translation
):
    # Consistent opposite sides of a shared edge, with distinct support planes.
    xyz = np.array(
        [(0, 0, 0), (1, 0, 0), (0.3, 1e-5, 0), (0.4, -1e-5, 1e-5)], dtype=float
    )
    faces = np.array([(0, 1, 2), (1, 0, 3)])

    def transform(v):
        return v * scale + np.asarray(translation)

    assert embedded_check(transform(xyz), faces, 1e-9 * scale) == 1
    overlap = xyz.copy()
    overlap[3] = (0.4, 5e-6, 0)
    with pytest.raises(ValueError, match="overlap|contact"):
        embedded_check(transform(overlap), faces, 1e-9 * scale)
    crossing = np.array(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0.2, 0.2, -1), (0.2, 0.2, 1), (0.7, 0.2, 0)]
    )
    with pytest.raises(ValueError, match="Intersection|contact"):
        embedded_check(
            transform(crossing), np.array([(0, 1, 2), (3, 4, 5)]), 1e-9 * scale
        )


@pytest.mark.parametrize("scale", [0.001, 1, 1000])
@pytest.mark.parametrize("offset", [(0, 0, 0), (3.2, -2.7, 1.3)])
def test_exact_shared_vertex_proof_refines_fuzzy_near_parallel_rejection(scale, offset):
    from waxworks.models.mesh_union_validation import _exact_shared_feature_separation

    v = (
        np.array(
            [(0, 0, 0), (1, 0, 0), (1, 1e-4, 0), (1, 1.1e-4, 1e-10), (1, 2.1e-4, 2e-9)]
        )
        * scale
        + offset
    )
    f = np.array([(0, 1, 2), (0, 3, 4)])
    stats = {}
    assert _exact_shared_feature_separation(v, *f, statistics=stats)
    assert stats["proved-open-interior-separation"] == 1
    assert embedded_check(v, f, 1e-9 * scale) >= 1


def test_exact_feature_proof_does_not_accept_real_overlap_zero_sign_or_unshared_contacts():
    from waxworks.models.mesh_union_validation import _exact_shared_feature_separation

    first = (0, 1, 2)
    second = (0, 3, 4)
    base = [(0, 0, 0), (2, 0, 0), (0, 2, 0)]
    for extra in [
        [(0.5, 0.5, -1), (0.5, 0.5, 1)],
        [(0.2, 0.2, 0), (0.4, 0.2, 0)],
        [(0.5, 0.5, 0), (0.5, 0.6, 1)],
    ]:
        v = np.array(base + extra, dtype=float)
        assert not _exact_shared_feature_separation(v, first, second)
        with pytest.raises(ValueError):
            embedded_check(v, np.array([first, second]), 1e-9)
    v = np.array(base + [(0, 0, 1e-11), (2, 0, 1e-11), (0, 2, 1e-11)])
    assert not _exact_shared_feature_separation(v, first, (3, 4, 5))
    with pytest.raises(ValueError):
        embedded_check(v, np.array([first, (3, 4, 5)]), 1e-9)
    assert not _exact_shared_feature_separation(v, first, first)
    degenerate = np.array([(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 1), (1, 1, 1)])
    assert not _exact_shared_feature_separation(degenerate, first, second)


def nonshared_near_parallel_pair():
    # Original triangles with a0.1m gap along their local Y axis. Tiny independent
    # heights and an orthogonal frame expose the fuzzy plane-segment ambiguity.
    vertices = np.array(
        [(0, 0, 0), (1, 0, 0), (0.5, 0.3, 0), (0, 0.4, 0), (1, 0.4, 0), (0.5, 0.7, 0)],
        dtype=float,
    )
    vertices[:, 2] = np.array([-0.7, 0.6, 0.1, -0.4, 0.8, 0.2]) * 1e-9
    frame = np.linalg.qr(np.array([[1, 1, 0], [-1, 1, 2], [1, -1, 1.0]]))[0]
    return vertices @ frame.T + [0.6, -0.5, -0.2]


@pytest.mark.parametrize("scale", [0.001, 1, 1000])
@pytest.mark.parametrize("order", [(0, 1, 2), (2, 1, 0), (1, 2, 0)])
def test_separated_near_parallel_nonshared_pair_does_not_block_cleanup(scale, order):
    vertices = nonshared_near_parallel_pair() * scale
    faces = np.array([order, tuple(i + 3 for i in order)])
    assert embedded_check(vertices, faces, 1e-10 * scale) == 1


@pytest.mark.parametrize(
    "gap, certified", [(0, False), (0.0625, False), (0.125, False), (0.25, True)]
)
def test_exact_clearance_certificate_has_strict_metric_threshold(gap, certified):
    from waxworks.models.mesh_union_validation import _exact_clearance_separation

    a = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0)], dtype=float)
    b = a + [0, 0, gap]
    assert _exact_clearance_separation(a, b, 0.125) is certified


def test_clearance_certificate_declines_crossing_overlap_touch_and_degenerate():
    from waxworks.models.mesh_union_validation import _exact_clearance_separation

    a = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0)], dtype=float)
    for b in [
        a,
        a * 0.5,
        a + [1, 0, 0],
        np.array([(0.2, 0.2, -1), (0.2, 0.2, 1), (0.6, 0.2, 0)]),
        np.zeros((3, 3)),
    ]:
        assert not _exact_clearance_separation(a, b, 1e-9)


def test_clearance_fallback_honors_cumulative_checkpoint():
    from waxworks.models.mesh_union_validation import _exact_clearance_separation

    class Stopped(Exception):
        pass

    calls = 0

    def checkpoint():
        nonlocal calls
        calls += 1
        if calls == 3:
            raise Stopped()

    v = nonshared_near_parallel_pair()
    with pytest.raises(Stopped):
        _exact_clearance_separation(v[:3], v[3:], 1e-10, checkpoint=checkpoint)


@pytest.mark.parametrize("scale", [0.001, 1, 1000])
def test_shared_vertex_opposite_rays_need_not_separate_in_either_face_plane(scale):
    from waxworks.models.mesh_union_validation import _exact_shared_feature_separation

    # Each face plane cuts the other triangle, but X=0 separates them with only
    # the canonical shared origin on that boundary. Face-plane signs alone are
    # inconclusive; the actual intersection is exactly the permitted vertex.
    v = (
        np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (-1, 0, 1e-10), (-1, -1, -1e-10)])
        * scale
    )
    assert _exact_shared_feature_separation(v, (0, 1, 2), (0, 3, 4))


def test_shared_support_proof_retains_feature_identity_and_overlap_rejection():
    from waxworks.models.mesh_union_validation import _exact_shared_feature_separation

    v = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0.2, -1, 1e-10)])
    assert _exact_shared_feature_separation(v, (0, 1, 2), (1, 0, 3))
    v[3] = (0.2, 0.2, 0)
    assert not _exact_shared_feature_separation(v, (0, 1, 2), (1, 0, 3))
    # A geometric duplicate ofX with a different ID is not the shared feature.
    v = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 0, 0), (1, -1, 1e-10)])
    assert not _exact_shared_feature_separation(v, (0, 1, 2), (0, 3, 4))
    with pytest.raises(ValueError, match="overlap|contact"):
        embedded_check(v, np.array([(0, 1, 2), (0, 3, 4)]), 1e-9)
    assert not _exact_shared_feature_separation(v, (0, 1, 2), (2, 0, 1))


def test_shared_support_certificate_honors_cumulative_checkpoint():
    from waxworks.models.mesh_union_validation import _exact_shared_feature_separation

    class Stopped(Exception):
        pass

    calls = 0

    def checkpoint():
        nonlocal calls
        calls += 1
        if calls == 4:
            raise Stopped()

    v = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (-1, 0, 1e-10), (-1, -1, -1e-10)])
    with pytest.raises(Stopped):
        _exact_shared_feature_separation(v, (0, 1, 2), (0, 3, 4), checkpoint=checkpoint)
