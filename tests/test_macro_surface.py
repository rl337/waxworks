"""Lens, tissue, receiver and botanical material regression checks."""

from types import SimpleNamespace

import numpy as np
import pytest

from scripts.bench_seed import bloom_surface, capsule_surface
from waxworks.environment.pimpernel_fruit import reproductive
from waxworks.rendering.dielectric import DielectricMaterial
from waxworks.rendering.macro_surface import (
    SurfaceFootprint,
    ThinSurface,
    transmitted_irradiance,
)


def camera(eye):
    return SimpleNamespace(
        eye=eye,
        front=[0, 0, -1],
        right=[1, 0, 0],
        up=[0, 1, 0],
        w=1600,
        h=900,
        f=1600,
        focus=8,
        pupil=0.15,
        sun=[0, 0, 1],
    )


def test_optical_and_geometry_transitions_are_independent():
    p = np.zeros((1, 3, 3))
    eye = np.array([0, 0, 8])
    lens = camera(eye)
    footprint = SurfaceFootprint.project(p, eye, lens, 2)
    assert footprint.weight(0.025) == 1
    assert footprint.weight(0.015) == pytest.approx(0.5)
    assert footprint.weight(0.009) == 0
    lens.shutter_pose = (
        eye + [1, 0, 0],
        np.array([1.0, 0, 0]),
        np.array([0, 1.0, 0]),
        1.0,
    )
    assert SurfaceFootprint.project(p, eye, lens, 2).weight(0.025) == 0
    with pytest.raises(ValueError):
        SurfaceFootprint.project(p, eye, lens, 0)


def test_backlighting_diffuses_but_does_not_wrap_open_edges():
    y, x = np.indices((7, 7))
    p = np.stack([x, y, 0 * x], axis=-1) * 0.01
    n = np.broadcast_to([0.0, 0, 1], p.shape)
    color = np.zeros_like(p)
    color[3, 0] = 1
    tissue = ThinSurface(DielectricMaterial(1.4, (4000, 6000, 9000)), 0.1, 0.05, 0.6)

    def render(thickness):
        return tissue.shade(
            p, n, color, [0, 0, 3], np.array([0, 0, -1]), x * 0.0, thickness
        )

    a, b = render(1), render(2)
    assert a[3, 1, 0] > a[3, 1, 2] > 0
    assert a[3, 1, 0] > b[3, 1, 0]
    assert not a[:, -1].any()
    assert np.isfinite(a).all()


def test_clear_interface_focus_and_energy():
    y, x = np.indices((41, 41))
    glass = DielectricMaterial(1.5, (0, 0, 0))
    flat = transmitted_irradiance(np.ones(x.shape), 0.05, glass)
    dome = transmitted_irradiance(
        1.5 - 0.001 * ((x - 20) ** 2 + (y - 20) ** 2), 0.05, glass
    )
    assert flat[20, 20, 0] == pytest.approx(0.96)
    assert dome[20, 20, 0] > 1.5
    assert dome.sum() <= x.size * 3
    with pytest.raises(ValueError):
        transmitted_irradiance(x, 0.05, glass, samples=9)


def test_petal_margin_and_capsule_share_anchors():
    seen = set()
    for name, tri, rgb, n, _ in reproductive(1, 15, np.zeros(12)):
        if name.endswith(("-lid", "-bowl")):
            view = camera(tri.mean((0, 1)) + [0, 0, 8])
            mesh = capsule_surface(name, tri, rgb, -n / 127.0, view, 0.7)
            np.testing.assert_allclose(mesh[..., :3], tri, atol=1e-5)
            assert np.isfinite(mesh).all()
            seen.add(name)
    assert len(seen) == 2
    name, tri, rgb, *_ = next(o for o in reproductive(1, 5, None) if "-lobe" in o[0])
    eye = tri.mean((0, 1)) + [0, 0, 8]
    view = camera(eye)
    coarse = bloom_surface(name, tri, rgb, eye, np.array(view.sun))
    fine = bloom_surface(name, tri, rgb, eye, np.array(view.sun), view=view)
    assert len(fine) > len(coarse)
    np.testing.assert_allclose(fine[: len(coarse), :, :3], coarse[..., :3])


def test_close_pollen_refines_without_changing_attachment_sites():
    from scripts.bench_seed import _powder

    v = np.arange(16) * np.pi / 8
    n = np.broadcast_to(np.stack([np.cos(v), np.sin(v), 0 * v], axis=1), (11, 16, 3))
    p = n.copy()
    p[..., 2] = np.arange(11)[:, None]

    def grains(rounding):
        return _powder(
            p, n, np.array([0, 0, 1]), np.random.default_rng(24), 1, rounding
        )

    low, high = grains(0), grains(1)
    assert np.isfinite(high).all()
    assert len(high) > len(low)
    for data in (low, high):
        centres = data[..., :3].reshape(440, -1, 3).mean(1)
        assert np.unique(centres[:, 2]).size == 440
    # The centre of mass of an asymmetric furrow varies with tessellation.
    # Compare both retained poles of every grain instead.
    for pole in (0, 4):
        np.testing.assert_allclose(
            low.reshape(440, 8, 3, 6)[:, pole, 0, :3],
            high.reshape(440, 8, -1, 3, 6)[:, pole, 0, 0, :3],
            atol=1e-10,
        )
