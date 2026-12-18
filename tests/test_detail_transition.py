"""Matched exposure and detail-switch regression checks."""

from types import SimpleNamespace

import numpy as np
import pytest

from waxworks.environment.meadow_macro import SEED_GRID, litter_tint, split_grid
from waxworks.rendering.detail_transition import compare_transition
from waxworks.rendering.macro_surface import SurfaceFootprint


def test_motion_control_and_local_pop():
    a = np.zeros((321, 257, 3), np.uint8)
    a[50:80, :30] = 230
    b = np.roll(a, 14, axis=1)
    assert compare_transition(a, b, a, b).passes()
    c = b.copy()
    c[255:258, 125:128] = 29
    error = compare_transition(a, c, a, b)
    assert not error.passes() and error.peak == 29
    assert not compare_transition(c, a, b, a).passes()
    with pytest.raises(ValueError):
        compare_transition(a, c, b, b[:5])


def test_centered_zoom_can_hide_detail_even_at_fixed_centroid():
    view = SimpleNamespace(
        front=[0, 0, -1],
        up=[0, 1, 0],
        right=[1, 0, 0],
        w=4000,
        h=2000,
        f=4000,
        focus=10,
        pupil=1,
    )
    eye = np.array([0, 0, 10])
    points = np.array([[-1, 0, 0], [1, 0, 0]])
    assert SEED_GRID.weight(SurfaceFootprint.project(points, eye, view, 1)) == 1
    view.shutter_pose = (eye, np.zeros(3), np.array(view.up), 1.1)
    assert SEED_GRID.weight(SurfaceFootprint.project(points, eye, view, 1)) == 0


def test_refinement_retains_both_triangles_and_colour():
    a, b, c, d = np.arange(24, dtype=float).reshape(4, 6)
    parent = np.array([[a, b, c], [a, c, d]])
    children = split_grid(parent, 1)
    assert children.shape == (8, 3, 6)
    np.testing.assert_array_equal(children[0], [a, (a + b) / 2, (a + c) / 2])
    np.testing.assert_array_equal(children[-1], [(a + c) / 2, c, (c + d) / 2])


def test_litter_is_stable_across_visibility_changes():
    points = np.zeros((4, 3, 3))
    tint = np.ones((4, 3))
    spans = [("root", 2), ("leaf", 2)]
    view = SimpleNamespace(eye=np.zeros(3), detail_density=200)
    both = litter_tint(spans, np.ones(4, bool), points, tint, view, 2)
    one = litter_tint(
        spans, np.array([False, False, True, True]), points[2:], tint, view, 2
    )
    np.testing.assert_array_equal(one, both[2:])
    assert not np.array_equal(both, tint)
    view.detail_density = 0
    np.testing.assert_array_equal(
        litter_tint(spans, np.ones(4, bool), points, tint, view, 2), tint
    )
