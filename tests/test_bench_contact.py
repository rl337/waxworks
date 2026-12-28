"""Surface support and playback of the pimpernel shell study."""

import numpy as np

from scripts.bench_contact import Bed, Shell, weather
from waxworks.environment import pimpernel
from waxworks.environment.grassland import Grassland


def test_drainage_and_fractures():
    x, y = np.meshgrid(np.arange(-240.0, 240.0, 0.75), np.arange(-240.0, 240.0, 0.75))
    z = np.zeros_like(x)
    shade, pool_weight = weather(x, y, z, np.full_like(x, 0.75))
    assert np.all(pool_weight[np.hypot(x, y) < 122] == 0)
    assert pool_weight[0, 0] == 1
    for region in np.split(shade, 2):
        assert np.count_nonzero(region < 0.8) > 500
    assert np.count_nonzero(z < -1) > 100


def test_seed_in_silt_and_rigid_release():
    axis = np.linspace(-4, 4, 401)
    x, y = np.meshgrid(axis, axis)
    z = Grassland().height(x * 0.001, y * 0.001) * 1000 + 13
    weather(x, y, z, np.full_like(z, 0.02))
    bed = Bed(np.dstack((x, y, z)))
    c, s = np.cos(0.37), np.sin(0.37)

    def coat(t, sign):
        return pimpernel.coat(t, sign)[1] @ np.array(
            [[c, s, 0], [-s, c, 0], [0, 0, 1]]
        ) - [0, 0, 0.195]

    for sign in (-1, 1):
        start = coat(0, sign).reshape(-1, 3)
        covered = start[:, 2] < bed.floor(start[:, :2])
        assert 0.02 < covered.mean() < 0.45
        tri = coat(6.93 + 0.14 * sign, sign)
        shell = Shell(tri, sign, bed)
        assert np.allclose(shell.sample(0), tri)
        assert abs(shell.clearance) < 1e-7
        assert np.allclose(shell.sample(2), shell.sample(1))
        # Free fall acceleration before the first impact.
        centers = np.array([p for p, _ in shell.states[:12]])
        assert np.allclose(np.diff(centers[:, 2], n=2) / shell.dt**2, -9810)
        assert not np.allclose(shell.states[-1][1], np.eye(3))
        assert np.allclose(shell.sample(0), tri)
        assert np.allclose(
            np.linalg.norm(np.diff(tri, axis=1), axis=2),
            np.linalg.norm(np.diff(shell.sample(1), axis=1), axis=2),
        )
