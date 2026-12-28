"""LIVE-08. Terrain seams, repeatable establishment and focal contact."""

import numpy as np

from waxworks.environment.grassland import Grassland


def test_ground_boundaries_and_winding():
    g = Grassland()
    left, faces = g.mesh(-1, 0)
    right, _ = g.mesh(0, 0)
    assert np.array_equal(left[32::33], right[::33])
    a, b, c = left[faces].transpose(1, 0, 2)
    assert (np.cross(b - a, c - a)[:, 2] > 0).all()
    assert abs(g.height(0.001, -1e-10) - g.height(0.001, 1e-10)) < 1e-8


def test_population_replay():
    g = Grassland()
    first = list(g.plants(0, 0))
    others = list(g.plants(-1, 0))
    assert first == list(g.plants(0, 0))
    assert len({s.identity for s in first + others}) == len(first + others)
    assert {s.species for s in first} == set(g.species)
    assert first[0].identity == "hero"
    x, y, z = np.array([s.xyz for s in first]).T
    assert np.allclose(g.height(x, y), z)
    a, b, rx, ry = g.stone
    assert (((x - a) / rx) ** 2 + ((y - b) / ry) ** 2 > 1).all()
    assert all(s.age(0) < 0 < s.age(7) for s in first)


def test_landmarks():
    g = Grassland()
    stone, shell = g.landmarks()
    x, y, z = shell.reshape(-1, 3).T
    assert abs(np.min(z - g.height(x, y))) < 1e-10
    x, y, z = stone.reshape(-1, 3).T
    gap = z - g.height(x, y)
    assert gap.min() < 0 < gap.max()


def test_crease_contact_and_paint():
    g = Grassland()
    patch = g.crevice()
    assert len(patch.vertices) == len(patch.clay)
    assert np.all((patch.clay >= 0) & (patch.clay <= 1))
    z, w = patch.sample(np.array([0, 0.00075, 0.009]), np.zeros(3))
    assert z[1] - z[0] > 0.0015 and w[1] > 0.9 and w[2] == 0
    tri = patch.faces[::7347]
    points = patch.vertices[tri].mean(1)
    heights, weights = patch.sample(*points[:, :2].T)
    assert np.allclose(heights, points[:, 2])
    assert np.allclose(weights, patch.clay[tri].mean(1))
    _, seed = g.landmarks(patch)
    x, y, z = seed.reshape(-1, 3).T
    assert abs(np.min(z - patch.sample(x, y)[0])) < 1e-10
