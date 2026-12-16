"""LIVE-02 calibration at the actual inspection renderer boundary."""

import math
from dataclasses import replace

import pytest

from waxworks.assets.meta_object import camera_parameters
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.rendering.macro_lens import LensSample, exposure
from waxworks.rendering.material_study import study_request
from waxworks.rendering.python_renderer import PythonRenderer


def _span(distance, aperture=0, focus=0.05):
    half = 0.00075
    plate = Mesh(
        "target",
        "rubber",
        [(-half, 0, -half), (half, 0, -half), (half, 0, half), (-half, 0, half)],
        [(0, 1, 2), (0, 2, 3)],
    )
    req = study_request()
    camera = replace(
        req.look.camera,
        parameters=camera_parameters(
            location=(0, -distance, 0), target=(0, 0, 0), lens_mm=36
        ),
    )
    req = replace(
        req,
        look=replace(req.look, camera=camera),
        meshes=(plate,),
        width=800,
        height=100,
        lens_sample=LensSample(focus, aperture, 0),
    )
    rgba = PythonRenderer().render(req).rgba
    xs = [i % 800 for i, (r, g) in enumerate(zip(rgba[::4], rgba[1::4])) if r > g]
    return min(xs), max(xs)


def test_continuous_field_change_and_return():
    for i in (*range(11), *reversed(range(10))):
        width = 0.015 * 40 ** (i / 10)
        left, right = _span(width)
        assert abs(right - left + 1 - 800 * 0.0015 / width) <= 1.01


def test_focus_and_parallax():
    assert _span(0.05, -0.001) == _span(0.05, 0.001)
    assert _span(0.03, -0.001) > _span(0.03, 0.001)
    assert _span(0.08, -0.001) < _span(0.08, 0.001)
    with pytest.raises(ValueError, match="near/far"):
        _span(0.0009)


def test_shutter_and_aperture():
    samples = exposure(2, 24, 180, 0.001, 32)
    assert samples == exposure(2, 24, 180, 0.001, 32)
    assert all(abs(t - 2) < 1 / 96 and math.hypot(x, y) < 0.001 for t, x, y in samples)
    assert sum(t for t, _, _ in samples) / 32 == pytest.approx(2)
    assert len({t for t, _, _ in samples}) == 32
    assert set(exposure(2, 24, 0, 0, 32)) == {(2, 0, 0)}
    with pytest.raises(ValueError):
        LensSample(0.0005, 0, 0)
    for args in [
        (0, 0, 0, 0, 1),
        (0, 24, 361, 0, 1),
        (0, 24, 90, -1, 1),
        (0, 24, 90, 1, 1025),
    ]:
        with pytest.raises(ValueError):
            exposure(*args)
