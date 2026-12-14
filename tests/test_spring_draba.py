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
    centres = spent["raceme0/seeds"].reshape(48, -1, 3).mean(axis=1)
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


@pytest.mark.parametrize(("sparse", "count"), [(True, 24), (False, 48)])
def test_each_seed_fits_inside_its_closed_valve(sparse, count):
    parts = {
        name: p
        for name, p, *_ in d.silicle("", np.zeros(3), *np.eye(3), 8, 1, sparse=sparse)
    }
    seeds = parts["seeds"].reshape(count, -1, 3)
    attachments = parts["funicles"].reshape(count, -1, 3)
    np.testing.assert_allclose(
        attachments[:, -2:].mean(axis=1), seeds.mean(axis=1), atol=1e-6
    )
    for sign in (1, -1):
        # Interpolate the closed wall in the plane of the septum.
        wall = parts[f"valve{sign}"]
        a, b, c = wall.transpose(1, 0, 2)
        inverse = np.linalg.inv(np.stack([b - a, c - a], axis=2)[:, [0, 2], :])
        for seed in seeds:
            if sign * seed[0, 1] < 0:
                continue
            vertices = np.unique(seed, axis=0)
            offsets = (vertices[None, :, :] - a[:, None, :])[:, :, [0, 2]]
            uv = np.einsum("nij,nkj->nki", inverse, offsets)
            weights = np.concatenate([1 - uv.sum(axis=2, keepdims=True), uv], axis=2)
            inside = weights.min(axis=2) >= -1e-7
            assert inside.any(axis=0).all()
            height = (weights * wall[:, None, :, 1]).sum(axis=2)
            assert (sign * (height - vertices[None, :, 1]))[inside].min() > 0


def test_hairs_are_rooted_in_the_rosette_and_upper_fruits_linger():
    for t in (3, 6, 16):
        sample = plant(t)
        blade = sample["rosette0"]
        roots = sample["leaf_hairs0"].reshape(3, -1, 3, 3)[0, :, :2].mean(axis=1)
        indices, weights, *_ = d.hair_bindings(0)
        faces = d.grid(d.BLADE_ROWS + 1, d.BLADE_COLS + 1, False)
        vertices = np.empty(((d.BLADE_ROWS + 1) * (d.BLADE_COLS + 1), 3))
        vertices[faces.ravel()] = blade
        np.testing.assert_allclose(
            roots, (vertices[indices] * weights[:, :, None]).sum(axis=1), atol=1e-8
        )
    late = plant(21)
    assert late["raceme0/seeds"][:, 2].max() < 1
    assert late["raceme6/seeds"][:, 2].min() > 40


def test_sepals_fall_separately_and_leave_the_pedicel_bare():
    flower, shedding, ripe = map(plant, [9.2, 11.08, 16])

    def height(stage, k):
        return stage[f"raceme0/sepal{k}"][:, 2].min()

    assert all(height(flower, k) > 35 for k in range(4))
    assert height(shedding, 0) < height(shedding, 3) - 0.5
    for k in range(4):
        assert height(ripe, k) == pytest.approx(0.41)
        assert ripe[f"raceme0/trichomes{k}"][:, 2].max() < 4
    assert ripe["raceme0/pedicel"][:, 2].max() > 40


def test_only_septa_transmit_and_only_rosettes_use_the_blade_shader():
    textures = pytest.importorskip("waxworks.environment.plant_textures")
    parts = list(d.draba(np.random.default_rng(97), 53, 18))
    name, p, *_ = next(patch.neighbours(18))
    uv = textures.blade_coordinates(((name, len(p)),))
    membranes = np.concatenate([v for n, v, *_ in parts if n.endswith("/septum")])
    blades = np.concatenate([v for n, v, *_ in parts if n.startswith("rosette")])
    origin = np.array([-36, 5, -0.32])
    np.testing.assert_allclose(p[uv[:, 2] == 1], membranes + origin)
    np.testing.assert_allclose(p[np.abs(uv[:, 2]) == 32], blades + origin)
    assert np.count_nonzero(uv[:, 2]) == len(membranes) + len(blades)
