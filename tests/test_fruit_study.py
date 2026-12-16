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
    # The remaining capsules continue to dry. Their equators stay joined.
    for j in range(4):
        for shot in (closed, opening):
            lid = shot[f"bud{j}-lid"][-127::2, 2]
            bowl = shot[f"bud{j}-bowl"][:128:2, 0]
            if j == 1 and shot is opening:
                assert np.linalg.norm(lid.mean(0) - bowl.mean(0)) > 4
            else:
                np.testing.assert_array_equal(lid, bowl)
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


def test_folded_lobes_open_in_place_and_the_spent_corolla_falls():
    def sample(t):
        return {n: p for n, p, *_ in fruit.reproductive(1, t, np.zeros(12))}

    folded, early, open_flower, spent, released, fallen = map(
        sample, (0, 1e-6, 6, 10.8, 10.800001, 11.8)
    )
    assert not any(name.endswith("-corolla") for name in folded)
    # Verify each whole stamen travels with the corolla, even its hairs.
    for part in ("filament", "hair", "anther"):
        names = [n for n in spent if n.startswith("bud1-" + part)]
        assert len(names) == (25 if part == "hair" else 5)
        for n in names:
            assert np.ptp(spent[n], axis=(0, 1)).max() > 0.05
            np.testing.assert_allclose(spent[n], released[n], atol=0.00005)
            assert fallen[n][:, :, 2].max() < spent[n][:, :, 2].min() - 8

            def distance_to_ring(pose):
                return np.linalg.norm(
                    pose[n].mean((0, 1)) - pose["bud1-lobe0"].mean((0, 1))
                )

            assert distance_to_ring(fallen) == pytest.approx(distance_to_ring(spent))
    for n in ("style", "stigma", "lid", "bowl", *(f"sepal{i}" for i in range(5))):
        assert (
            fallen["bud1-" + n][:, :, 2].min() > fallen["bud1-anther0"][:, :, 2].max()
        )

    for j in range(5):
        name = f"bud1-lobe{j}"
        np.testing.assert_allclose(folded[name], early[name], atol=1e-8)
        assert folded[name].shape == open_flower[name].shape == fallen[name].shape
        assert (
            np.linalg.norm(folded[name].mean((0, 1)) - open_flower[name].mean((0, 1)))
            > 1
        )
        np.testing.assert_allclose(spent[name], released[name], atol=0.00005)
        assert fallen[name][:, :, 2].max() < spent[name][:, :, 2].min() - 8
        np.testing.assert_allclose(
            np.linalg.norm(np.diff(spent[name], axis=1), axis=-1),
            np.linalg.norm(np.diff(fallen[name], axis=1), axis=-1),
            atol=1e-10,
        )


def test_ovary_swells_at_flower_base_then_dries_with_an_unbroken_skin():
    def profile(t):
        parts = {o[0]: o for o in fruit.reproductive(1, t, np.zeros(12))}
        cap, bowl = parts["bud1-lid"], parts["bud1-bowl"]
        for field in (1, 3):
            np.testing.assert_array_equal(
                cap[field][-127::2, 2], bowl[field][:128:2, 0]
            )
        path, x, _, axis = fruit.flower_frame(1, t)
        points = np.concatenate([cap[1], bowl[1]]).reshape(-1, 3) - path[-1]
        assert abs((points @ axis).min()) < 0.001
        return np.ptp(points @ axis), np.ptp(points @ x)

    bloom, young, green, dry = map(profile, (6, 12.2, 15.25, 18.59))
    for t in (fruit.ABSCISSION, fruit.FRUIT_SET):
        np.testing.assert_allclose(profile(t), bloom)
        np.testing.assert_allclose(
            fruit.flower_frame(1, t)[0], fruit.flower_frame(1, fruit.ABSCISSION)[0]
        )
    assert bloom[0] < young[0] < green[0]
    assert young[0] > 1.4 * young[1]
    assert abs(green[0] - green[1]) < 0.1
    assert dry[0] < green[0] and dry[1] < green[1]


@pytest.mark.parametrize("blue", [False, True])
def test_grass_blade_opens_above_a_persistent_sheath(blue):
    def blade(t):
        return next(patch.grass(np.random.default_rng(97), blue, t))[1]

    young, adult = blade(0), blade(9)

    def margin_gap(triangles, row):
        strip = triangles[20 * row : 20 * (row + 1)]
        return np.linalg.norm(strip[0, 0] - strip[-2, 1])

    # The basal sheath starts rolled inside the grain. Its footprint
    # stabilises only after the first blades have spread.
    established = blade(6)
    assert np.ptp(young[..., 0]) < 0.01
    np.testing.assert_array_equal(established[:20:2, 0], adult[:20:2, 0])
    assert margin_gap(adult, 6) == pytest.approx(margin_gap(established, 6))
    assert margin_gap(adult, 6) > margin_gap(young, 6)
    assert margin_gap(adult, 12) > 6 * margin_gap(young, 12)
    assert adult[:, :, 2].max() > 4 * young[:, :, 2].max()


@pytest.mark.parametrize("index", range(4))
def test_nodding_flower_releases_ring_from_rest_under_gravity(index):
    release = fruit.ABSCISSION
    upright, _, _, before = fruit.flower_frame(index, 7)
    lowered, _, _, axis = fruit.flower_frame(index, release)
    assert before[2] > 0 > axis[2]
    assert lowered[-1, 2] < upright[-1, 2]
    tangent = lowered[-1] - lowered[-2]
    assert tangent @ axis > 0.98 * np.linalg.norm(tangent)

    # The five equally spaced collar anchors recover the centre of the ring
    # independent of its spin, even as individual petals pass edge-on.
    def collar(elapsed):
        lobes = [
            p[0, 0]
            for n, p, *_ in fruit.fallen_corolla(index, release + elapsed)
            if "-lobe" in n
        ]
        return np.mean(lobes, axis=0)

    dt = 1 / 24
    samples = np.stack([collar(k * dt) for k in range(23)])
    assert np.all(np.diff(samples[:, 2]) < 0)
    np.testing.assert_allclose(
        samples[1] - samples[0],
        -0.5 * fruit.GRAVITY * axis[2] * axis * dt**2,
        atol=1e-9,
    )
    # Once clear, only gravity accelerates the centre. No sideways kick.
    acceleration = np.diff(samples[10:], n=2, axis=0) / dt**2
    np.testing.assert_allclose(
        acceleration,
        np.broadcast_to(-fruit.GRAVITY * fruit.UP, acceleration.shape),
        atol=1.0e-8,
    )


@pytest.mark.parametrize("index", range(4))
def test_drying_starts_at_free_ends_and_preserves_green_sepal_bases(index):
    def colors(t):
        return {
            n.split("-", 1)[1]: rgb
            for n, _, rgb, *_ in fruit.reproductive(index, t, np.zeros(12))
        }

    green, turning, open_pod = map(colors, (13, 16, 19.6))
    for j in range(5):
        name = f"sepal{j}"
        # Each row of the sepal grid contains twelve triangles.
        np.testing.assert_allclose(turning[name][:12], green[name][:12])
        assert turning[name][-12:, 0].mean() > turning[name][-12:, 1].mean()
        assert open_pod[name][:12, 1].mean() > open_pod[name][:12, 0].mean()
    assert turning["lid"][:128, 0].mean() > turning["bowl"][-128:, 0].mean() + 0.12
    np.testing.assert_allclose(turning["pedicel"], green["pedicel"])
    assert np.ptp([turning[f"sepal{j}"][:, 0].mean() for j in range(5)]) > 0.01


def test_seed_profiles_are_dark_tapered_and_vary_with_packing_position():
    profiles = []
    for index in range(12):
        local, rgb = fruit.seed_mesh(index)
        assert 1.0 < np.ptp(local[:, :, 2]) < 1.5
        assert np.ptp(local[6, :, 0]) < np.ptp(local[-7, :, 0])
        assert rgb.mean((0, 1)).max() < 0.05
        assert np.ptp(rgb[:, :, 0]) > 0.02
        # Count prominent ridges in the central cross section.
        r = np.linalg.norm(local[12, :, :2] / [0.394, 0.343], axis=1)
        profiles.append(np.abs(np.fft.rfft(r))[1:].argmax() + 1)
    assert set(profiles) == {3, 4, 5}


def test_capsule_blush_and_style_travel_with_lid():
    def sample(t):
        return {
            name: (p, rgb)
            for name, p, rgb, *_ in fruit.reproductive(1, t, np.zeros(12))
        }

    pale = sample(15.4)
    amber = sample(18.5)
    assert pale["bud1-lid"][1][:, 2].mean() > 0.25
    assert amber["bud1-lid"][1][:, 2].mean() < 0.1
    assert pale["bud1-lid"][1][:, 1].mean() > 2 * pale["bud1-bowl"][1][:, 1].mean()
    for t in (15.4, 18.5, 19.4, 19.65, 20.1):
        parts = sample(t)
        pole = parts["bud1-lid"][0][:128:2, 0].mean(0)
        style = parts["bud1-style"][0]
        base = style[:32:2, 0].mean(0)
        end = style[-32::2, 2].mean(0)
        np.testing.assert_allclose(base, pole, atol=0.0001)
        assert np.linalg.norm(end - pole) > 0.6
        np.testing.assert_allclose(
            parts["bud1-stigma"][0].mean((0, 1)), end, atol=0.0001
        )
