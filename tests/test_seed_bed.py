"""LIVE-08. Persistent grains and bounded storm response."""

import numpy as np

from waxworks.environment.grassland import Grassland
from waxworks.environment.seed_bed import GrainBed, mesh_weight, moisture


def test_grains_are_stable_and_seated():
    patch = Grassland().crevice()
    bed = GrainBed.scatter(patch)
    assert np.array_equal(bed.vertices, GrainBed.scatter(patch).vertices)
    assert len(bed.centers) > 500
    x, y, z = bed.centers.T
    assert np.allclose(patch.sample(x, y)[0], z)
    assert np.all(np.hypot(x + 0.00024, y) > 0.00081)
    assert np.all(bed.vertices[:, :, 2].min(1) < z)
    assert np.all(bed.vertices[:, :, 2].max(1) > z)


def test_contact_and_detail_transition():
    weights = mesh_weight(np.linspace(30e-6, 5e-6, 200))
    assert weights[0] == 0 and weights[-1] == 1
    assert np.all((0 <= np.diff(weights)) & (np.diff(weights) < 0.02))
    assert moisture(0, 1, 0.0004) == (0, 0)
    wet, wash = moisture(np.linspace(0, 5, 40), 0.5, 0)
    for samples in (wet, wash):
        assert np.all(np.diff(samples) > 0)
        assert samples[-1] <= 1
