"""Reed Bed 2.3. Check the physical controls independently of shot staging."""

import ctypes as ct
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def weather(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import storm_study

    return storm_study


def test_surface_storage_and_sediment_are_replayable(weather):
    basin = np.array([[0, 0.4, 1]], "f")
    rain = np.array([[1.4, 0, 0]], "f")
    free, stored, deposit = weather.rain_partition(rain, basin)
    assert stored[0, 0] == pytest.approx(0.064)
    assert free.sum() + stored.sum() == pytest.approx(rain.sum())
    assert deposit.min() < 0 < deposit.max()
    assert deposit.sum() == pytest.approx(0, abs=1e-8)
    for layer in weather.rain_partition(rain * 0, basin):
        assert not layer.any()
    for a, b in zip(
        (free, stored, deposit), weather.rain_partition(rain, basin), strict=True
    ):
        np.testing.assert_array_equal(a, b)


def test_wide_and_near_bed_agree_in_linear_light(weather):
    from bench_take import native

    near = native().soil_reflectance
    near.argtypes = [ct.c_float]
    near.restype = ct.c_float
    values = np.linspace(-0.1, 1.1, 25)
    np.testing.assert_allclose(
        [near(w) for w in values], weather.soil_reflectance(values), atol=1e-7
    )


def test_flash_receiver_controls_spill_without_changing_timing(weather):
    from PIL import Image

    frame = Image.new("RGB", (240, 135))
    flash = next(f for f in weather.OPENING_FLASHES if not f.grounded)

    def peak(energy, value):
        mask = Image.new("L", frame.size, value)
        return np.asarray(
            weather.strike_light(frame, flash, energy, receiver=mask)
        ).max()

    assert peak(0, 255) == 0
    assert 0 < peak(1, 0) < peak(1, 255)


@pytest.mark.parametrize("edge", [9, 42, 155])
def test_corolla_focus_transition_preserves_radiance(weather, edge):
    from bench_take import V, View, native

    n = native()
    points = np.array([[0, 0, -25], [0, 0, 0]], "f")
    w = 768
    dist = w * 6 / (edge * 2)
    sun = V(0, 0, 1)

    def sample(scale):
        rgb = np.zeros((w, w, 3), "f")
        depth = np.full((w, w), 1e8, "f")
        view = View(
            w,
            w,
            V(0, 0, dist),
            V(1, 0, 0),
            V(0, 1, 0),
            V(0, 0, -1),
            sun,
            sun,
            w,
            1,
            0,
            0,
            0,
            0,
            rgb.ctypes.data,
            depth.ctypes.data,
        )
        view.pupil = 2
        view.focus = 1 / (1 / (dist - 6) + 2 / scale / w)
        n.wildflowers(ct.byref(view), 1, points.ctypes.data, 1, 0)
        return rgb[:, :, 0]

    a, b = sample(0.9999), sample(1.0001)
    assert a.sum() > 0
    assert np.abs(a - b).sum() / a.sum() < 0.001
