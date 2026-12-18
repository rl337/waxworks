from types import SimpleNamespace

import numpy as np
import pytest

from waxworks.environment.meadow_scene import MeadowScene
from waxworks.environment.plant_detail import MeadowPlant
from waxworks.models.detail import (
    AdaptableDetailObject,
    DetailContext,
    DetailLevel,
    DetailProfile,
    FullDetailObject,
    SceneRole,
)


def test_projected_detail_is_per_camera():
    with pytest.raises(TypeError):
        AdaptableDetailObject()
    plant = MeadowPlant("draba")
    wide = DetailContext.project(3, 100, 200)
    assert plant.detail_for(wide) == DetailLevel.DISTANT
    assert plant.detail_for(DetailContext.project(3, 10, 200)) == DetailLevel.CLOSE
    assert plant.detail_for(DetailContext.project(3, 100, 2000)) == DetailLevel.CLOSE
    assert plant.detail_for(DetailContext.project(3, 10, 2000)) == DetailLevel.FULL
    assert plant.detail_for(wide, MeadowScene().subject) == DetailLevel.FULL
    assert plant.detail_for(wide, SceneRole.BACKGROUND) == DetailLevel.MEDIUM
    assert plant.detail_for(wide) == DetailLevel.DISTANT
    assert FullDetailObject().detail_for(wide, SceneRole.DISTANT) == DetailLevel.FULL


def test_focus_intersection_and_silhouette_floor():
    assert DetailContext.project(5, 100, 2000, 97, 20).resolved == 100
    assert DetailContext.project(5, 100, 2000, 20, 20).resolved == 20
    with pytest.raises(ValueError):
        DetailContext.project(5, 0, 2000)


@pytest.mark.parametrize("species", ["draba", "pimpernel"])
def test_bloom_levels_preserve_radius_and_are_shared(species):
    plant = MeadowPlant(species)
    previous = 0
    for _, level in plant.detail_profile.levels:
        mesh = plant.bloom(level)
        assert mesh is MeadowPlant(species).bloom(level)
        assert not mesh.flags.writeable and np.isfinite(mesh).all()
        assert len(mesh) > previous
        previous = len(mesh)
        assert np.linalg.norm(mesh[..., :2], axis=-1).max() == pytest.approx(1, abs=0.1)


def test_sparse_macro_falls_back_down():
    profile = DetailProfile(
        ((0, DetailLevel.DISTANT), (20, DetailLevel.CLOSE), (150, DetailLevel.MACRO))
    )
    assert profile.select(DetailContext(200)) == DetailLevel.MACRO
    assert profile.select(DetailContext(200), SceneRole.FOREGROUND) == DetailLevel.CLOSE
    assert (
        profile.select(DetailContext(200), SceneRole.BACKGROUND) == DetailLevel.DISTANT
    )
    assert (
        FullDetailObject().detail_for(DetailContext(200), SceneRole.MACRO)
        == DetailLevel.FULL
    )


def test_macro_stamens_are_repeatable_and_attached():
    from scripts.bench_seed import bloom_surface
    from waxworks.environment.pimpernel_fruit import reproductive

    seen = set()
    for name, tri, pigment, _, _ in reproductive(1, 5, None):
        if name not in ("bud1-anther0", "bud1-filament0"):
            continue
        seen.add(name)
        eye = tri.mean((0, 1)) + [0, 0, 8]
        sun = np.array([0.0, 0.0, 1.0])
        lens = SimpleNamespace(
            front=[0, 0, -1],
            right=[1, 0, 0],
            up=[0, 1, 0],
            w=1600,
            h=900,
            f=1600,
            focus=8,
            pupil=0.16,
        )
        coarse = bloom_surface(name, tri, pigment, eye, sun)
        fine = bloom_surface(name, tri, pigment, eye, sun, view=lens)
        assert np.isfinite(fine).all() and len(fine) > len(coarse)
        for changes in (
            dict(focus=2),
            dict(focus=40, pupil=0.6),
            dict(front=[0, 0, 1]),
        ):
            other = SimpleNamespace(**(vars(lens) | changes))
            np.testing.assert_array_equal(
                bloom_surface(name, tri, pigment, eye, sun, view=other), coarse
            )
        np.testing.assert_array_equal(
            bloom_surface(name, tri + [20, 0, 0], pigment, eye, sun, view=lens),
            bloom_surface(name, tri + [20, 0, 0], pigment, eye, sun),
        )
        np.testing.assert_array_equal(
            bloom_surface(name, tri, pigment, eye, sun, view=lens, samples=4), coarse
        )
        moved = bloom_surface(name, tri + 2, pigment, eye + 2, sun, view=lens)
        np.testing.assert_allclose(moved, fine + [2, 2, 2, 0, 0, 0], atol=1e-7)
    assert seen == {"bud1-anther0", "bud1-filament0"}


def test_unauthored_macro_reuses_full_bloom():
    from waxworks.environment.california_poppy import Poppy

    plant = MeadowPlant("pimpernel")
    assert plant.bloom(DetailLevel.MACRO) is plant.bloom(DetailLevel.FULL)
    poppy = Poppy.sample(41)
    full = list(poppy.flower(detail=DetailLevel.FULL))
    macro = list(poppy.flower(detail=DetailLevel.MACRO))
    assert full and len(full) == len(macro)
    for a, b in zip(full, macro, strict=True):
        np.testing.assert_array_equal(a[1], b[1])
