"""Geometric continuity and composition checks for the paired studies."""

import pytest

np = pytest.importorskip("numpy")
fruit = pytest.importorskip("waxworks.environment.pimpernel_fruit")
patch = pytest.importorskip("waxworks.environment.plant_patch")


def organs(t, **kwargs):
    samples = fruit.pose(t, **kwargs)
    shapes = {name: p for name, p, *_ in samples}
    assert len(samples) == len(shapes)
    assert all(np.isfinite(p).all() for p in shapes.values())
    return shapes


def test_reproductive_handoff_and_flower_identity():
    attributes = []
    previous = fruit.juvenile(24 - 1 / 24, corner_attributes=attributes)
    current = []
    start = organs(0, corner_attributes=current)
    np.testing.assert_array_equal(attributes[0], current[0])
    for name, vertices, *_ in previous:
        np.testing.assert_array_equal(vertices, start[name])
    bloom = organs(6)
    for i in range(4):
        prefix = f"bud{i}-"
        for part in ("lobe", "sepal", "anther"):
            assert sum(name.startswith(prefix + part) for name in bloom) == 5
        for t in [0, 4, 10, 15, 22]:
            path, *_ = fruit.flower_frame(i, t)
            np.testing.assert_allclose(path[0], fruit.attachment(i)[0])
        assert fruit.flower_frame(i, 6)[-1][2] > 0
        assert fruit.flower_frame(i, 15)[-1][2] < 0
    with pytest.raises(ValueError):
        fruit.pose(-1)


def test_capsule_packing_and_slowed_release():
    closed = organs(18.5)
    path, _, _, axis = fruit.flower_frame(1, 18.5)
    centre = path[-1] + axis * 2.1
    seeds = [closed[f"seed-{j}"] for j in range(12)]
    centres = np.array([p.mean(axis=(0, 1)) for p in seeds])
    radii = np.array(
        [np.max(np.linalg.norm(p - c, axis=-1)) for p, c in zip(seeds, centres)]
    )
    assert np.all(np.linalg.norm(centres - centre, axis=1) + radii < 2.07)
    distances = np.linalg.norm(centres[:, None] - centres, axis=2)
    assert np.all((distances > radii[:, None] + radii) | np.eye(12, dtype=bool))
    opening = organs(19.55)
    for j in range(4):
        for part in ["bowl", "lid"]:
            key = f"bud{j}-{part}"
            if j == 1 and part == "lid":
                assert (
                    np.linalg.norm(opening[key].mean((0, 1)) - closed[key].mean((0, 1)))
                    > 4
                )
            else:
                # Compare after all four capsules have reached full size.
                np.testing.assert_allclose(opening[key], closed[key], atol=1e-10)
    falling = organs(fruit.RELEASE + 0.32)
    drop = centres[0, 2] - falling["seed-0"][:, :, 2].mean()
    assert drop == pytest.approx(0.5 * fruit.GRAVITY * 0.32**2, abs=0.01)
    heights = np.linspace(0.3, 1.2, 12)
    resting = organs(24, heights=heights)
    replay = organs(22, heights=heights)
    for j, z in enumerate(heights):
        p = resting[f"seed-{j}"]
        assert p[:, :, 2].mean() == pytest.approx(z, abs=0.01)
        np.testing.assert_array_equal(p, replay[f"seed-{j}"])


def test_patch_species_ground_cover_and_replay():
    early = list(patch.neighbours(0))
    full = list(patch.neighbours(9))
    replay = list(patch.neighbours(0))
    for kind, count in [("draba", 5), ("aira", 7), ("poa", 3)]:
        assert sum(o[0].startswith(kind + "-") for o in full) == count
    for a, b, c in zip(early, full, replay):
        name, p, rgb, normals, _ = b
        assert a[0] == name == c[0]
        assert p.shape == a[1].shape == normals.shape
        assert len(p) == len(rgb)
        assert np.isfinite(p).all()
        assert p[:, :, 2].max() > a[1][:, :, 2].max()
        if name.startswith("draba"):
            assert p[:, :, 2].max() > 48
        else:
            assert p[:, :, 2].max() < 30
        np.testing.assert_array_equal(a[1], c[1])
