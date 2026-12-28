"""Production close-up geometry after the rigid shell transforms."""

import numpy as np

from scripts.bench_seed import seed_surfaces, shell_layers
from waxworks.environment import pimpernel as plant


def assert_closed(mesh):
    vertices = mesh[..., :3]
    _, ids = np.unique(vertices.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = np.stack([ids, np.roll(ids, 1, axis=1)], axis=-1).reshape(-1, 2)
    _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    assert (counts == 2).all()
    assert np.isfinite(mesh).all()


def test_seed_shell_is_lined_and_sealed_after_detachment():
    for sign in [-1, 1]:
        _, tri, rgb, *_ = plant.coat(7.3, sign)
        outer, inner, lip = shell_layers(tri + [1, -2, 3], rgb, plant.UP, 1)
        thickness = np.linalg.norm(outer[..., :3] - inner[..., :3], axis=-1)
        assert thickness.min() > 0.02 and thickness.max() < 0.035
        assert_closed(np.concatenate([outer, inner, lip]))


def test_lobes_have_closed_tips_and_turn_green_as_the_coat_splits():
    for sign in [-1, 1]:
        colors = []
        for t in (3, 4.5, 6.25, 9):
            organ = plant.cotyledon(t, plant.shoot(t)[1], sign)
            surfaces = seed_surfaces([organ], organ[1], plant.UP, t, 16, np.eye(3))
            mesh = np.concatenate(list(surfaces))
            assert_closed(mesh)
            colors.append(organ[2].mean(0))
            assert np.ptp(mesh[..., 4]) > 0.04
        assert colors[0].sum() > colors[1].sum() > colors[2].sum()
        assert colors[2][1] > 2.5 * colors[2][0]
