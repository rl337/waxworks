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


def test_stone_clearance_includes_tillers_and_gusts():
    mesh = np.array([[[[-10, -5, 0], [10, 0, 4], [0, 5, 0]]]])
    sites = np.array(
        [
            [x, 0, 0, kind, 0, 0, 1.0, 1.0]
            for x, kind in [(25, 2), (0, 3), (-25, 3), (100, 2), (5, 0)]
        ]
    )
    kept = clear_stones(sites, stone_bounds(mesh))
    assert list(kept[:, 0]) == [25, -25, 100]
    for x, _, _, kind, _, _, scale, _ in kept:
        length = (11 if kind == 2 else 8.5) * 1.46 * scale
        assert 2 * length <= abs(x) - 10 + 1e-5
    assert kept[-1, 6] == 1
