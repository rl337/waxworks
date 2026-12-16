import numpy as np
import pytest

from scripts.poppy_stand import batches, stand
from waxworks.environment.grassland import Grassland
from waxworks.environment.plant_age import Plant


@pytest.mark.parametrize("species", ["aira", "poa", "pimpernel", "draba", "poppy"])
def test_random_access(species):
    specimen = Plant(species, 12.5, 7)
    assert specimen.at(-1).parts() == ()
    young = specimen.parts(detail=False)
    old = specimen.at(140).parts(detail=False)
    assert young and old
    assert all(np.isfinite(o[1]).all() for o in old)
    assert max(o[1][..., 2].max() for o in old) > max(o[1][..., 2].max() for o in young)
    again = specimen.at(140).at(12.5).parts(detail=False)
    assert len(again) == len(young)
    for a, b in zip(young, again):
        np.testing.assert_array_equal(a[1], b[1])


def test_standing_stems():
    def count(age):
        return [o.name for o in Plant("poppy", age).parts(detail=False)]

    assert count(137).count("leaf") > count(162).count("leaf") > 0
    late = count(180)
    assert "leaf" not in late and "stem" in late and "branch" in late


def test_map_drives_poppy_recruitment():
    land = Grassland()
    roots, vectors = stand(np.hypot, land)
    np.testing.assert_array_equal(roots, stand(np.hypot, land)[0])
    f = land.fertility(*(roots[:, :2].T / 1000))
    assert len(roots) > 100 and np.max(f) < 0.43 and np.median(f) < 0.3
    assert len(stand(np.hypot, Grassland(seed=8))[0]) != len(roots)
    layout = (roots[:60], vectors[:60])
    assert not list(batches(layout, 4, 1))
    assert len(list(batches(layout, 195, 1))) < len(list(batches(layout, 141, 1)))
