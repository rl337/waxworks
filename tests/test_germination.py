"""LIVE-03 seed contact, initial direction and gravity response."""

import pytest

np = pytest.importorskip("numpy")
growth = pytest.importorskip("waxworks.environment.germination")
patch = pytest.importorskip("waxworks.environment.plant_patch")
scarlet = pytest.importorskip("waxworks.environment.pimpernel")


@pytest.mark.parametrize("pitch", [-0.19, 0, 0.18])
def test_grain_contacts_sloping_bed(pitch):
    seed = growth.Grain(pitch=pitch).shell()[1]
    terrain = np.array([[[-3, -2, 1.4], [3, -2, 2.6], [0, 4, 2]]])
    height = growth.seating_height(terrain, seed)
    gap = height + seed[..., 2] - 2 - 0.2 * seed[..., 0]
    assert gap.min() == pytest.approx(0, abs=1e-10)
    with pytest.raises(ValueError):
        growth.seating_height(terrain + 10, seed)


def rings(part):
    return part[1][::2, 0].reshape(-1, 16, 3)


@pytest.mark.parametrize("species", ["draba", "aira", "poa"])
@pytest.mark.parametrize("index", [0, 1, 2])
def test_local_exit_then_vertical_growth(species, index):
    seed = patch.patch_seed(species, index)

    def axes(t):
        parts, _ = seed.growth(t, grass=species != "draba")
        return [rings(p) for p in parts]

    a, b = axes(0)
    np.testing.assert_allclose(a[0].mean(0), b[0].mean(0), atol=1e-12)
    for part in (a, b):
        path = part.mean(1)
        delta = path[-1] - path[0]
        assert delta @ seed.axis > 0.98 * np.linalg.norm(delta)
        assert np.linalg.norm(part - path[:, None], axis=2).max() < 0.2 * seed.depth
    root, shoot = axes(2.5)
    for part, sign in [(root, -1), (shoot, 1)]:
        delta = part[-1].mean(0) - part[-2].mean(0)
        assert sign * delta[2] > 0.97 * np.linalg.norm(delta)
    # Compare the middle of the final root to the earlier growing tip
    # at equal distance along the growth guide.
    early = axes((0.09 + 2.35) / 2)[0].mean(1)
    np.testing.assert_allclose(early[::2], root.mean(1)[:16], atol=0.004)


def test_pimpernel_pitch_couples_seed_and_root_without_changing_plant_size():
    tips = []
    for pitch in (-0.15, 0.15):
        parts = scarlet.pose(0, pitch=pitch)
        coat = np.vstack([part[1] for part in parts[1:3]])
        assert coat[..., 2].min() == pytest.approx(-0.105)
        tips.append(scarlet.root(4, 1, pitch=pitch))
        assert scarlet.axis_radii(4).max() < scarlet.axis_radii(10).max() / 2
        mesh, node, *_ = scarlet.plant_axis(15, pitch=pitch)
        np.testing.assert_allclose(node, scarlet.shoot(15)[1])
        assert np.isfinite(mesh.vertices).all()
    assert tips[0][2] > tips[1][2]


@pytest.mark.parametrize("species", ["aira", "poa"])
def test_fanning_sheaths_remain_inside_the_coleoptile_at_the_base(species):
    seed = patch.patch_seed(species, 0)
    for t in (0, 1.3, 2.1, 3.2, 6, 15):
        parts, crown = seed.growth(t, grass=True)
        aperture = np.linalg.norm(
            parts[1][1][-32:].reshape(-1, 3) - crown, axis=1
        ).max()
        for _, triangles, *_ in patch.grass(
            np.random.default_rng(97), species == "poa", t, crown=crown
        ):
            foot = triangles[:20:2, 0]
            assert np.linalg.norm(foot - crown, axis=1).max() < aperture
