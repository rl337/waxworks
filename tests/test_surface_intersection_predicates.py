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
