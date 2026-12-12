"""Continuous profile behavior, independent of tessellation density."""

import math

import pytest

from waxworks.models.containers import Bottle
from waxworks.models.lathe_profile import BezierProfile


def test_curve_slope_matches_finite_difference():
    curve = BezierProfile(
        ((0.0, 0.5, 1.0, 1.0, 0.8, 0.8), (0.5, 1.0, 0.8, 0.8, 0.4, 0.4))
    )
    for height in (0.1, 0.49, 0.5, 0.51, 0.9):
        radius, slope = curve.evaluate(height)
        numerical = (
            curve.evaluate(height + 1e-6)[0] - curve.evaluate(height - 1e-6)[0]
        ) / 2e-6
        assert 0.4 <= radius <= 1
        assert slope == pytest.approx(numerical, abs=1e-5)
    assert curve.evaluate(0.5) == pytest.approx((0.8, 0.0))


@pytest.mark.parametrize(
    "spans",
    [
        (),
        ((0.0, 0.9, 1.0, 1.0, 1.0, 1.0),),
        ((0.0, 1.0, 1.0, float("nan"), 1.0, 1.0),),
        ((0.0, 0.5, 1.0, 1.0, 0.8, 0.8), (0.5, 1.0, 0.8, 0.7, 0.4, 0.4)),
    ],
)
def test_invalid_or_kinked_profiles_are_rejected(spans):
    with pytest.raises(ValueError):
        BezierProfile(spans)


@pytest.mark.parametrize("height", [-0.1, 1.1, float("nan")])
def test_invalid_height_rejected(height):
    with pytest.raises(ValueError):
        BezierProfile(((0.0, 1.0, 1.0, 1.0, 1.0, 1.0),)).evaluate(height)


def test_injected_profile_controls_exported_shell():
    curve = BezierProfile(((0.0, 1.0, 1.0, 1.0, 0.5, 0.5),))
    bottle = Bottle(
        0.08, 0.2, 0.002, ((0.0, 1.0), (1.0, 1.0)), "glass", radial_profile=curve
    )
    for segments in (12, 64):
        mesh = bottle.mesh(segments)[0]
        radii = [math.hypot(x, y) for x, y, z in mesh.vertices if abs(z - 0.1) < 1e-10]
        assert max(radii) == pytest.approx(0.03)
        assert min(radii) == pytest.approx(0.028)
