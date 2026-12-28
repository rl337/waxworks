from types import SimpleNamespace

import numpy as np

from waxworks.environment.meadow_macro import litter_tint


def test_only_remaining_leaf_tissue_transmits_backlight():
    spans = [(name, 2) for name in ("membrane", "leaf", "twig", "root")]
    points = np.tile(np.array([[0.0, 0, 0], [1.0, 0, 0], [0.0, 1, 0]]), (8, 1, 1))
    points[1::2] = points[1::2, ::-1].copy()
    colors = np.full((8, 3), 0.4)

    def tint(wet, sun, density=100):
        view = SimpleNamespace(
            eye=(0, 0, 3), sun=(0, 0, sun), wet=wet, detail_density=density
        )
        return litter_tint(spans, np.ones(8, bool), points, colors, view, 1)

    dry, wet, front = tint(0, -1), tint(1, -1), tint(1, 1)
    assert np.all(wet[:2] > dry[:2])
    assert np.all(dry[:2] > front[:2])
    np.testing.assert_array_equal(wet[2:], front[2:])
    np.testing.assert_allclose(wet[0], wet[1])
    np.testing.assert_array_equal(tint(1, -1, 0), colors)


def test_membrane_corners_share_light_only_at_full_weight():
    from waxworks.environment.meadow_macro import tissue_light

    view = SimpleNamespace(eye=(0, 0, 3), sun=(0, 0, 1), wet=0.7)
    points = np.array(
        [[[0.0, 0, 0], [1, 0, 0], [0, 1, 0]], [[1, 0, 0], [1, 1, 0], [0, 1, 0]]]
    )
    rgb = np.array([[0.1] * 3, [0.6] * 3])
    flat, half, smooth = [tissue_light(points, rgb, view, w) for w in (0, 0.5, 1)]
    assert np.all(flat[0, 1] < flat[1, 0])
    np.testing.assert_array_equal(smooth[0, 1], smooth[1, 0])
    np.testing.assert_array_equal(smooth[0, 2], smooth[1, 2])
    np.testing.assert_allclose(half, (flat + smooth) / 2)
    np.testing.assert_allclose(smooth[0, 0], flat[0, 0])
