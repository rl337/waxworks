import numpy as np
import pytest

from waxworks.environment.meadow_scene import MeadowScene
from waxworks.environment.plant_detail import MeadowPlant
from waxworks.models.detail import (
    AdaptableDetailObject,
    DetailContext,
    DetailLevel,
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
    for level in DetailLevel:
        mesh = plant.bloom(level)
        assert mesh is MeadowPlant(species).bloom(level)
        assert not mesh.flags.writeable and np.isfinite(mesh).all()
        assert len(mesh) > previous
        previous = len(mesh)
        assert np.linalg.norm(mesh[..., :2], axis=-1).max() == pytest.approx(1, abs=.1)
