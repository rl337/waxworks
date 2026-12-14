"""Geometry checks at the developmental transitions in the mixed planting."""

import pytest

np = pytest.importorskip("numpy")
d = pytest.importorskip("waxworks.environment.spring_draba")
patch = pytest.importorskip("waxworks.environment.plant_patch")


def plant(t):
    return {
        name: p.reshape(-1, 3)
        for name, p, *_ in d.draba(np.random.default_rng(97), 53, t)
    }


def test_rosette_precedes_bolting_and_flowering_moves_up_the_stalk():
    seed, low, bloom, dry = map(plant, [0, 4, 11, 23])
    for stage in (low, bloom, dry):
        assert stage.keys() == seed.keys()
        for name, points in stage.items():
            assert points.shape == seed[name].shape
            assert np.isfinite(points).all()
    assert np.ptp(seed["rosette0"][:, 0]) < 0.1
    assert np.ptp(low["rosette0"][:, 0]) > 8
    assert np.ptp(low["scape"][:, 2]) < 1
    assert np.ptp(bloom["scape"][:, 2]) > 48
    assert (
        np.ptp(bloom["raceme0/septum"][:, 2])
        > np.ptp(bloom["raceme6/septum"][:, 2]) * 2
    )
    assert sum(k.startswith("raceme4/petal") for k in bloom) == 4
    assert sum(k.startswith("raceme4/anther") for k in bloom) == 6


def test_valves_part_before_grains_fall_leaving_the_partition():
    closed, opening, spent = map(plant, [16, 17, 19.2])

    def gap(stage):
        return np.linalg.norm(
            (stage["raceme0/valve1"] - stage["raceme0/valve-1"]).mean(axis=0)
        )

    assert gap(opening) > gap(closed) + 1
    np.testing.assert_allclose(closed["raceme0/septum"], spent["raceme0/septum"])
    np.testing.assert_allclose(closed["raceme0/seeds"], opening["raceme0/seeds"])
    centres = spent["raceme0/seeds"].reshape(24, -1, 3).mean(axis=1)
    np.testing.assert_allclose(centres[:, 2], 0.49, atol=0.001)
    assert spent["raceme6/seeds"][:, 2].min() > 40


@pytest.mark.parametrize("blue", [True, False])
def test_grass_blades_emerge_in_turn_and_old_tips_age(blue):
    def tuft(t):
        return list(patch.grass(np.random.default_rng(9), blue, t))

    early, full, late = map(tuft, [3, 13, 23])
    assert early[0][1][..., 2].max() > 2
    assert early[-1][1][..., 2].max() < 0.1
    assert all(
        name.startswith("blade") and p[..., 2].max() < 32 for name, p, *_ in full
    )
    assert late[0][1][..., 2].max() < full[0][1][..., 2].max()
    assert late[0][2][..., 0].mean() > full[0][2][..., 0].mean()
