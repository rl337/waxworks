"""Cross-object attachment and coat continuity controls."""

import numpy as np

from scripts.bench_seed import _grid_sample, coat_pattern
from waxworks.environment.pimpernel import _coat_points


def test_grain_roots_follow_actual_diagonal_even_at_wrapped_seam():
    # A nonplanar cell distinguishes either diagonal from a bilinear surface.
    z = np.array([[0.0, 0.0], [0.0, 1.0]])[..., None]
    i = np.zeros(4, int)
    j = np.array([0, 0, 0, 1])
    a = np.array([0.2, 0.7, 0.5, 0.75])
    b = np.array([0.8, 0.3, 0.5, 0.25])
    np.testing.assert_allclose(_grid_sample(z, i, j, a, b)[:, 0], [0.2, 0.3, 0.5, 0.5])


def test_split_coat_nested_pattern_and_rigid_released_halves():
    for sign in (-1, 1):
        for low, high in zip(
            coat_pattern(113, 89, sign), coat_pattern(225, 177, sign), strict=True
        ):
            np.testing.assert_allclose(low, high[::2, ::2], atol=1e-12)
        shell, _ = _coat_points(2.5, sign)
        other, _ = _coat_points(2.5, -sign)
        np.testing.assert_allclose(shell[:, [0, -1]], other[:, [0, -1]], atol=1e-12)
        for axis in (0, 1):

            def lengths(t):
                points, _ = _coat_points(t, sign)
                return np.linalg.norm(np.diff(points, axis=axis), axis=-1)

            np.testing.assert_allclose(lengths(7.6), lengths(8), atol=1e-12)
