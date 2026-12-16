"""Measure the optical footprint after raster resolution and lens reconstruction."""

from pathlib import Path

import numpy as np
import pytest

from scripts.reed_lens import defocus, lens_sigma, resolve_depth


@pytest.fixture(scope="module")
def lens():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        from bench_take import native

        yield native()


@pytest.mark.parametrize(
    "w,h", [(91, 129), (577, 325), (993, 447), (1024, 1536), (1920, 1080), (3840, 2160)]
)
def test_optical_edge_width(lens, w, h):
    # The derivative of a step response measures the actual blur kernel.
    depth = np.full((h, w), 1000, "f")
    rgb = np.zeros((h, w, 3), "f")
    rgb[:, w // 2 :] = 1
    result = defocus(lens, rgb, depth, 100, w * 1.12)
    line = result[h // 2, :, 0]
    second_moment = np.diff(line) @ ((np.arange(w - 1) + 1 - w // 2) ** 2)
    assert np.sqrt(second_moment) == pytest.approx(w * 1.12 * 0.008 * 0.9, abs=0.01)


def test_near_far_separation_and_focus(lens):
    depth = np.repeat(np.array([[50.0, 100.0, 1000.0]], "f"), 101, axis=1)
    rgb = np.repeat(np.eye(3, dtype="f")[None], 101, axis=1)
    result = defocus(lens, rgb, depth, 100, 400)
    np.testing.assert_allclose(result, rgb, atol=1e-6)
    np.testing.assert_array_equal(result[:, 101:202], rgb[:, 101:202])
    np.testing.assert_array_equal(defocus(lens, rgb, depth, 100, 400, pupil=0), rgb)


def test_projected_circle_and_resolution():
    depth = np.array([[50, 100, 200]], "f")
    np.testing.assert_allclose(lens_sigma(depth, 100, 800, pupil=1), [[-4, 0, 2]])
    # Pin the actual projection, independent of the render supersampling.
    samples = np.repeat(np.repeat(depth, 2, axis=1), 2, axis=0)
    samples[1, 3] = 70
    np.testing.assert_equal(resolve_depth(samples, (3, 1)), [[50, 70, 200]])
    assert resolve_depth(np.ones((7, 9), "f"), (4, 3)).shape == (3, 4)
    for invalid in (0, -1, np.inf, np.nan):
        with pytest.raises(ValueError):
            lens_sigma(depth, invalid, 800)
