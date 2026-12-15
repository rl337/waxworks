"""Field coverage and grass clearance in the Reed Bed pullback."""

import numpy as np

from scripts.bench_scree import clear_stones, scatter, stone_bounds


def test_stones_continue_across_old_square_in_all_directions():
    xy, radius = scatter(981)
    again, sizes = scatter(981)
    assert np.array_equal(xy, again)
    assert np.array_equal(radius, sizes)
    for axis in xy.T:
        for sign in [-1, 1]:
            for low, high in [(960, 1500), (1500, 4000), (4000, 8000)]:
                assert np.any((axis * sign > low) & (axis * sign < high) & (radius > 8))


def test_rock_contacts_keep_full_blade_length_and_exclude_buried_roots():
    mesh = np.array([[[[-10, -5, 0], [10, 0, 4], [0, 5, 0]]]])
    sites = np.array(
        [
            [x, 0, 0, kind, 0, 0, 1.0, 1.0]
            for x, kind in [(25, 2), (0, 3), (-25, 3), (100, 2), (5, 0)]
        ]
    )
    kept, contacts = clear_stones(sites, stone_bounds(mesh))
    assert list(kept[:, 0]) == [25, -25, 100]
    assert np.all(kept[:, 6] == 1)
    assert np.array_equal(kept[:, 9], [1, 1, 0])
    assert np.allclose(
        contacts[kept[:2, 8].astype(int)], [[1, 0, 15, 4], [-1, 0, 15, 4]]
    )


def test_cluster_carries_both_faces_after_site_sort():
    sites = np.array([[0, 0, 0, 2, 0, 0, 1, 1], [200, 0, 0, 3, 0, 0, 1, 1]])
    rocks = np.array([[-8, -4, -3, 4, 6], [2, -3, 9, 3, 8]])
    kept, contacts = clear_stones(sites, rocks)
    assert np.array_equal(kept[:, 9], [2, 0])
    assert sorted(map(tuple, contacts)) == [(-1, 0, 2, 8), (1, 0, 3, 6)]
