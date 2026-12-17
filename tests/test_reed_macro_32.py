"""Regression coverage for visit corollas and posed pollen clusters."""

from pathlib import Path

import numpy as np
import pytest

from waxworks.rendering.detail_transition import compare_transition


def test_clustered_grains_follow_a_rigid_basket():
    from scripts.bench_seed import _powder

    theta = np.arange(32) * np.pi / 16
    normal = np.broadcast_to(
        np.stack([np.cos(theta), np.sin(theta), theta * 0], -1), (17, 32, 3)
    )
    patch = normal.copy()
    patch[..., 2] = np.arange(17)[:, None] * 0.1

    def render(offset):
        return _powder(
            patch + offset,
            normal,
            np.array([0, 0, 1]),
            np.random.default_rng(97),
            1,
            0.5,
            packed=True,
        )

    a = render(0)
    b = render([1, -2, 3])
    bed = (len(patch) - 5) * patch.shape[1]
    assert (640 + bed) * 32 <= len(a) <= (2240 + bed) * 32
    np.testing.assert_allclose(a[..., :3] + [1, -2, 3], b[..., :3], atol=1e-10)
    np.testing.assert_array_equal(a[..., 3:], b[..., 3:])


@pytest.mark.parametrize("samples", [1, 2])
def test_background_corolla_keeps_both_depths_at_midpoint(monkeypatch, samples):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import cv2
    from bench_take import V, View, native
    from reed_lens import defocus, field_flowers, resolve_depth, tone_map

    n = native()
    w = 512 * samples
    distance = w * 6 / 84
    sun = V(0, 0, 1)
    xyz = np.array([[[0, 0, -25], [0, 0, 0]]], "f")

    def shot(scale, hold):
        rgb = np.full((w, w, 3), 0.04, "f")
        depth = np.full((w, w), 1e8, "f")
        v = View(
            w,
            w,
            V(0, 0, distance),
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

        def focus(x):
            return 1 / (1 / (distance - 6) + 2 / x / w)

        v.focus = focus(hold)
        v.pupil = 2
        field_flowers(n, v, xyz, 1, 0, samples=samples)
        assert len(v.lens_layers) == 1
        if samples == 2:
            rgb = cv2.resize(rgb, (512, 512), interpolation=cv2.INTER_AREA)
            depth = resolve_depth(depth, (512, 512))
        return tone_map(defocus(n, rgb, depth, focus(scale), 512, pupil=2, view=v))

    a, b = shot(0.815, 0.815), shot(0.825, 0.825)
    assert compare_transition(a, b, a, shot(0.825, 0.815)).passes()
    assert compare_transition(b, a, b, shot(0.815, 0.825)).passes()
