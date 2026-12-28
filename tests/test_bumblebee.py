"""LIVE-05. Seeded mesh, portable interchange, poses and contact constraints."""

import json
import struct

import pytest

from waxworks.actions import AssetActions
from waxworks.assets.bumblebee_definition import SPECIES
from waxworks.di import WaxworksConfig, build_injector

np = pytest.importorskip("numpy")
model = pytest.importorskip("waxworks.environment.bumblebee")
support = pytest.importorskip("waxworks.environment.flower_load")


@pytest.fixture
def assets():
    return build_injector(WaxworksConfig()).inject(AssetActions)


@pytest.mark.acceptance
def test_peter_builds_variants_and_exports_static_meshes(assets, tmp_path):
    assert "waxworks.bumblebee" in assets.list()["assets"]
    variants = set()
    for species in SPECIES:
        bee = assets.bumblebee(species=species, density=0.04)
        p = {part.name: part for part in bee.mesh()}
        assert all(
            np.isfinite(o.triangles).all()
            and len(o.colors) == len(o.triangles)
            and o.normals.shape == o.triangles.shape
            for o in p.values()
        )
        assert len([n for n in p if n.endswith("coxa")]) == 6
        assert len([n for n in p if "/claw" in n]) == 12
        assert len([n for n in p if n.endswith("/eye")]) == 2
        assert len([n for n in p if "ocellus" in n]) == 3
        assert len([n for n in p if "flagellomere" in n]) == 20
        assert sum(o.material == "wing" for o in p.values()) == 4
        assert sum(o.material == "pollen" for o in p.values()) == 2
        variants.add(
            tuple(p[n + "/pile"].colors.tobytes() for n in ("thorax", "abdomen"))
        )
    assert len(variants) == len(SPECIES)
    params = dict(seed=73, density=0.035, caste="queen", length_m=0.021)
    data = assets.export_bee(tmp_path / "queen.glb", params).read_bytes()
    assert data == assets.export_bee(tmp_path / "copy.glb", params).read_bytes()
    assert struct.unpack_from("<4sII", data) == (b"glTF", 2, len(data))
    size, kind = struct.unpack_from("<I4s", data, 12)
    assert kind == b"JSON"
    doc = json.loads(data[20 : 20 + size])
    assert doc["extras"]["parameters"]["length_m"] == 0.021
    assert doc["extras"]["license"] == "CC BY 4.0"
    assert struct.unpack_from("<I4s", data, 20 + size) == (
        len(data) - 28 - size,
        b"BIN\0",
    )
    assert any(m["alphaMode"] == "BLEND" for m in doc["materials"])
    assert all(
        set(m["primitives"][0]["attributes"]) == {"POSITION", "NORMAL", "COLOR_0"}
        for m in doc["meshes"]
    )
    for record in doc["bufferViews"]:
        assert record["byteOffset"] % 4 == 0
        assert (
            record["byteOffset"] + record["byteLength"]
            <= doc["buffers"][0]["byteLength"]
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"species": "unknown"},
        {"seed": -1},
        {"length_m": 0.04},
        {"girth": float("nan")},
        {"pollen": 2},
        {"density": -1},
        {"caste": "male"},
        {"bad": 1},
    ],
)
def test_bad_overrides_leave_no_export(assets, tmp_path, changes):
    path = tmp_path / "bee.glb"
    with pytest.raises(ValueError):
        assets.export_bee(path, changes)
    assert not path.exists()


def test_seed_length_and_pose_are_independent(assets):
    def geometry(pose=model.BeePose(), **kw):
        return {p.name: p for p in assets.bumblebee(density=0.05, **kw).mesh(pose)}

    still = geometry()
    moving = geometry(model.BeePose(spread=0.92, stroke=0.72, gather=0.55, probe=0.95))
    large = geometry(length_m=0.024)
    other = geometry(seed=114, pollen=0)
    queen = geometry(caste="queen")
    for name, p in still.items():
        np.testing.assert_allclose(
            large[name].triangles, p.triangles * 1.5, atol=1.0e-12
        )
    for n in ("head/pile", "thorax/pile", "abdomen/pile"):
        np.testing.assert_array_equal(still[n].triangles, moving[n].triangles)
        assert not np.array_equal(still[n].triangles, other[n].triangles)
    assert not np.array_equal(
        still["abdomen/pile"].colors, queen["abdomen/pile"].colors
    )
    for n in ("forewing1", "hind-1/tarsus4", "proboscis"):
        assert not np.array_equal(still[n].triangles, moving[n].triangles)
    assert "hind1/pollen" not in other
    with pytest.raises(ValueError):
        model.BeePose(feet=((0, 0, 0),))


def test_stalk_keeps_length_and_releases_the_ground_stop():
    light = support.FlowerLoad(0.000105)
    heavy = support.FlowerLoad(0.00026)
    assert 0 < light.history.max() < heavy.stop
    assert heavy.history.max() == heavy.stop
    assert support.FlowerLoad(0.00026, stiffness_n_m=0.5).history.max() < heavy.stop
    for load in (light, heavy):
        assert abs(load.history[-1]) < 1.0e-7
        for t in (0, 1.25, 1.35, 1.55, 2.4, 3.76, 4.2, 5.4):
            x = load.displacement(t)
            path = load.stalk(x)
            assert np.linalg.norm(np.diff(path, axis=0), axis=1).sum() == pytest.approx(
                load.stalk_m
            )
            assert path[-1, 2] == pytest.approx(load.rest_height - x)
            assert min(p.triangles[:, :, 2].min() for p in load.flower(t)) >= -1.0e-9
    first = min(heavy.flower(2), key=lambda p: p.triangles[:, :, 2].min())
    assert "sepal" in first.name
    assert first.triangles[:, :, 2].min() == pytest.approx(0, abs=1.0e-9)


def test_claws_follow_six_petal_sites_during_load_transfer(assets):
    load = support.FlowerLoad()
    bee = assets.bumblebee(density=0.05)
    for t in (1.25, 1.4, 1.6, 2.45, 3.65):
        parts = list(load.visitor(t, bee))
        assert min(p.triangles[:, :, 2].min() for p in parts) > 0
        claws = [p.triangles.reshape(-1, 3)[-1] for p in parts if "/claw" in p.name]
        centres = np.array(claws).reshape(6, 2, 3).mean(axis=1)
        drop = load.displacement(t)
        targets = load.foot_sites(t) @ load.rotation(drop) + load.stalk(drop)[-1]
        assert np.linalg.norm(centres - targets, axis=1).max() < 0.000033


def strands(part):
    triangles = part.triangles.reshape(-1, 3, 3, 3)
    roots = triangles[:, 0, :2].mean(1)
    tips = triangles[:, 2, 2]
    return roots, tips - roots


def test_dorsal_comb_and_fine_taper(assets):
    parts = {p.name: p for p in assets.bumblebee(density=0.25).mesh()}
    fur = parts["thorax/pile"]
    roots, hairs = strands(fur)
    upper = roots[:, 2] > 0.0076
    lower = roots[:, 2] < 0.0029
    assert (hairs[upper, 0] < 0).mean() > 0.90
    assert (
        np.linalg.norm(hairs[upper], axis=1).mean()
        > 1.5 * np.linalg.norm(hairs[lower], axis=1).mean()
    )
    tri = fur.triangles.reshape(-1, 3, 3, 3)
    width = np.linalg.norm(tri[:, :, 1] - tri[:, :, 0], axis=2)
    assert (width[:, 2] < 0.4 * width[:, 0]).all()
    assert 0.000023 < width[:, 0].max() <= 0.000024
    head = parts["head"].triangles.reshape(-1, 3)
    assert np.ptp(head[head[:, 2] < 0.0034, 1]) < 0.7 * np.ptp(
        head[head[:, 2] > 0.005, 1]
    )


def test_tibial_setae_shorten_toward_ankle(assets):
    bee = assets.bumblebee(density=0.45)
    for pose in (model.BeePose(), model.BeePose(gather=0.8)):
        parts = {p.name: p for p in bee.mesh(pose)}
        for name in ("fore1/", "middle-1/", "hind1/"):
            roots, hairs = strands(parts[name + "setae1"])
            lengths = np.linalg.norm(hairs, axis=1)
            assert (
                lengths[roots[:, 2] > np.quantile(roots[:, 2], 0.75)].mean()
                > 1.7 * lengths[roots[:, 2] < np.quantile(roots[:, 2], 0.25)].mean()
            )
            assert (hairs[:, 2] < 0).mean() > 0.95
            assert (
                np.linalg.norm(strands(parts[name + "setae0"])[1], axis=1).mean()
                > lengths.mean()
            )


def test_pollen_scale_preserves_leg_and_fill(assets):
    def mesh(scale):
        return {
            p.name: p.triangles
            for p in assets.bumblebee(density=0, pollen=0.45, pollen_scale=scale).mesh()
        }

    empty, small, large = map(mesh, [0, 0.5, 1])
    for side in ("hind1/", "hind-1/"):
        name = side + "pollen"
        assert name not in empty
        np.testing.assert_allclose(
            np.ptp(large[name], axis=(0, 1)), 2 * np.ptp(small[name], axis=(0, 1))
        )
        np.testing.assert_array_equal(large[side + "tibia"], empty[side + "tibia"])
    with pytest.raises(ValueError):
        mesh(1.51)


@pytest.mark.parametrize("girth", [0.83, 1.0, 1.17])
def test_hunched_thorax_and_curved_tail(assets, girth):
    bee = assets.bumblebee(girth=girth, density=0)
    parts = {p.name: p.triangles.reshape(-1, 3) * 1000 for p in bee.mesh()}
    thorax, abdomen = parts["thorax"], parts["abdomen"]
    assert thorax[:, 2].max() > abdomen[:, 2].max() + 1
    assert thorax[:, 2].max() > parts["head"][:, 2].max() + 2
    high = abdomen[abdomen[:, 2].argmax()]
    assert -6 < high[0] < -4
    tip = abdomen[abdomen[:, 2] < 1.25]
    assert len(tip) and tip[:, 0].max() < -9.5
    assert np.ptp(tip[:, 1]) < 0.12 * np.ptp(abdomen[:, 1])
    assert abdomen[abdomen[:, 0] > -6, 2].min() > 2.3
    assert abdomen[:, 2].min() > 0


def test_coat_has_longer_flanks_and_rear_leg_fringe(assets):
    parts = {p.name: p for p in assets.bumblebee(density=0.35).mesh()}
    roots, hairs = strands(parts["thorax/pile"])
    flank = abs(roots[:, 1]) > 0.00285
    lengths = np.linalg.norm(hairs[flank], axis=1) * 1000
    assert lengths.mean() > 1.0
    assert np.percentile(lengths, 90) > 1.6 * np.percentile(lengths, 10)
    # Compare the two sides of the same tibia at similar distances from the knee.
    roots, hairs = strands(parts["middle1/setae1"])
    knee = parts["middle1/knee"].triangles.mean((0, 1))
    axis = model.unit(parts["middle1/tibia"].triangles.mean((0, 1)) - knee)
    radial = roots - knee - ((roots - knee) @ axis)[:, None] * axis
    lengths = np.linalg.norm(hairs, axis=1)
    assert (
        lengths[radial[:, 0] < -0.00012].mean()
        > 1.2 * lengths[radial[:, 0] > 0.00012].mean()
    )


def test_rim_and_anther_targets_are_on_real_surfaces():
    load = support.FlowerLoad()
    radius = np.linalg.norm(load.landing_sites[:, :2], axis=1)
    assert np.all(radius[[2, 5]] > 0.004)
    assert np.all((load.landing_sites @ support.HEADING.T)[:, 0] < 0)
    assert not np.array_equal(load.anthers[0], load.anthers[1])
    for t in np.linspace(support.TOUCH, support.LIFT, 61):
        fixed = [1, 2, 4, 5]
        np.testing.assert_array_equal(
            load.foot_sites(t)[fixed], load.landing_sites[fixed]
        )
    np.testing.assert_allclose(load.foot_sites(2.65)[[0, 3]], load.anthers)
    np.testing.assert_allclose(load.foot_sites(support.LIFT), load.landing_sites)


@pytest.mark.parametrize("mass,length", [(105, 12), (260, 16)])
def test_brake_grip_curl_and_release(assets, mass, length):
    load = support.FlowerLoad(mass * 1e-6)
    bee = assets.bumblebee(length_m=length / 1000, density=0.03)
    transit, hover, grip, visit, exit_pose = [
        load.placement(t, bee)[0] for t in (0.1, 1.08, 1.25, 2.65, 5.3)
    ]
    assert transit.curl < 0 < hover.curl <= grip.curl < visit.curl
    assert visit.nod > grip.nod and exit_pose.curl == transit.curl

    def local(t):
        drop = load.displacement(t)
        origin = load.stalk(drop)[-1]
        return {
            p.name: (p.triangles - origin) @ load.rotation(drop).T
            for p in load.visitor(t, bee)
        }

    first, lean = local(1.25), local(2.65)
    assert first["abdomen"][..., 2].min() < 0
    assert lean["abdomen"][..., 2].min() < 0
    assert lean["head"][..., 2].mean() < first["head"][..., 2].mean() - 0.001
    assert np.linalg.norm(lean["proboscis"][..., :2], axis=-1).min() < 0.0017
    for bad in (dict(curl=1.4), dict(nod=float("nan"))):
        with pytest.raises(ValueError):
            model.BeePose(**bad)


def test_body_joints_move_coat_and_mouthparts_rigidly(assets):
    bee = assets.bumblebee(density=0.04)
    neutral = {p.name: p.triangles for p in bee.mesh()}
    curled = {p.name: p.triangles for p in bee.mesh(model.BeePose(curl=0.7, nod=0.32))}
    for names, angle, pivot in [
        (("abdomen", "abdomen/pile"), -0.7, [-2.5, 0, 5.1]),
        (("head", "head/pile", "head/1/eye", "proboscis"), 0.32, [2.48, 0, 4.99]),
    ]:
        joint = np.array(pivot) * 0.001
        for name in names:
            np.testing.assert_allclose(
                curled[name],
                (neutral[name] - joint) @ model.pitch(angle) + joint,
                atol=1e-12,
            )
    np.testing.assert_array_equal(curled["thorax"], neutral["thorax"])


def test_arch_transports_bloom_and_rebounds_after_impact():
    visit = support.ArchedVisit()
    for t in (0, visit.touch, 3.6, 3.85, 5.3, 7.5, visit.duration):
        stem, rotation = visit.frame(t)
        chords = np.diff(stem, axis=0)
        lengths = np.linalg.norm(chords, axis=1)
        assert lengths.sum() == pytest.approx(visit.stalk_m)
        assert rotation[2] == pytest.approx(chords[-1] / lengths[-1])
    assert visit.rest_height > 0.08
    assert visit.bend(visit.touch) == 0
    assert visit.history.max() > visit.bend(5.3) + 0.08
    assert visit.bend(4.3) < visit.bend(5.3)
    assert visit.history.min() < 0
    assert abs(visit.bend(visit.duration)) < 0.0001


def test_orbit_and_inverted_grip(assets):
    visit = support.ArchedVisit()
    bee = assets.bumblebee(length_m=0.016, density=0.05)

    def centre(t):
        _, body, origin = visit.placement(t, bee)
        return origin + 0.0055 * body[2] - visit.frame(t)[0][-1]

    assert centre(1)[0] < 0 < centre(3)[0]
    assert centre(1.85)[1] > 0.008
    assert visit.placement(5.3, bee)[1][2, 2] < -0.55
    for t in (visit.touch, 3.55, 3.85, 5.3, visit.lift):
        stem, rotation = visit.frame(t)
        parts = list(visit.visitor(t, bee))
        assert min(p.triangles[:, :, 2].min() for p in parts) > 0
        claws = [p.triangles.reshape(-1, 3)[-1] for p in parts if "/claw" in p.name]
        centres = np.array(claws).reshape(6, 2, 3).mean(axis=1)
        targets = visit.foot_sites(visit.clock(t)) @ rotation + stem[-1]
        assert np.linalg.norm(centres - targets, axis=1).max() < 0.000033


def test_worker_brakes_and_corrects_before_gripping(assets):
    visit = support.ArchedVisit()
    bee = assets.bumblebee(length_m=0.016, density=0.05)

    def offset(t):
        _, body, origin = visit.placement(t, bee)
        return origin + 0.0055 * body[2] - visit.frame(t)[0][-1]

    assert offset(1.0)[0] > offset(1.4)[0] + 0.005
    assert offset(2.55)[0] > offset(2.2)[0] + 0.008
    assert offset(2.55)[1] < 0 < offset(2.95)[1]
    assert offset(2.55)[0] > offset(visit.touch)[0] + 0.016


def test_pimpernel_side_shoots_share_the_load_and_recover():
    visit = support.ArchedVisit()

    def centres(t):
        return {p.name: p.triangles.mean(axis=(0, 1)) for p in visit.flower(t)}

    rest, loaded, released = map(centres, (0, 5.3, visit.duration))
    assert visit.frame(0)[0][0] == pytest.approx(visit.frame(5.3)[0][0])
    for name in (
        "lateral0/stem",
        "lateral1/stem",
        "lateral2/stem",
        "lateral3/stem",
        "bud0-lobe0",
        "bud2-lobe0",
        "bud3-lobe0",
        "shoot-tip",
    ):
        assert np.linalg.norm(rest[name] - loaded[name]) > 0.0002
        assert released[name] == pytest.approx(rest[name], abs=1e-6)
    assert np.linalg.norm(loaded["shoot-tip"] - rest["shoot-tip"]) > 0.02


def test_brace_tracks_swing_speed_and_relaxes_for_pollen(assets):
    visit = support.ArchedVisit()
    light = support.ArchedVisit(mass_kg=0.00006)
    bee = assets.bumblebee(length_m=0.016, density=0.05)
    fast = 87 / 24
    reversal = 94 / 24
    settled = 128 / 24
    assert visit.brace(fast) > 0.95
    assert light.brace(fast) < 0.2
    assert 0.3 < visit.brace(reversal) < 0.6
    assert visit.brace(settled) < 0.01
    assert visit.brace(visit.lift + 0.3) == 0
    tucked, relaxed = (visit.placement(t, bee)[0] for t in (fast, settled))
    assert tucked.curl > relaxed.curl + 0.35
    assert tucked.nod > relaxed.nod
    assert tucked.probe < relaxed.probe
    assert abs(tucked.antenna_sweep) < 0.01
    assert visit.foot_sites(visit.clock(fast)) == pytest.approx(visit.landing_sites)


def test_inspection_grip_release_and_inward_reach(assets):
    bee = assets.bumblebee(length_m=0.016, density=0.05)
    visit = support.ArchedVisit()

    def thorax(t):
        stem, rotation = visit.frame(t)
        _, body, origin = visit.placement(t, bee)
        return (origin + 0.0055 * body[2] - stem[-1]) @ rotation.T

    assert thorax(1.7)[2] > thorax(1.0)[2] + 0.008
    assert thorax(3.35)[2] < thorax(visit.touch)[2] - 0.0018
    assert thorax(4.25)[2] > thorax(3.35)[2] + 0.0015
    assert thorax(5.3)[0] < thorax(4.25)[0] - 0.001
    assert visit.placement(3.35, bee)[0].flex > 0.95
    assert visit.placement(3.35, bee)[0].spread > 0.7
    assert visit.placement(3.48, bee)[0].spread < 0.2
    stable = support.ArchedVisit(stiffness_n_m=1.0, mass_kg=0.00006)
    assert max(stable.brace(t) for t in np.arange(3.25, 5, 0.01)) == 0
    for load, touch in [(support.FlowerLoad(), support.TOUCH), (stable, stable.touch)]:
        assert load.placement(touch + 0.1, bee)[0].flex <= 0.22
        assert load.placement(touch + 1.4, bee)[0].probe > 0.1


def test_six_knees_fold_at_fixed_femur_length(assets):
    bee = assets.bumblebee(length_m=0.016, density=0.05)
    visit = support.ArchedVisit()

    def joints(t):
        pose = visit.placement(t, bee)[0]
        return {
            p.name: p.triangles.mean(axis=(0, 1))
            for p in bee.mesh(pose)
            if p.name.endswith(("/trochanter", "/knee"))
        }

    start, folded = joints(visit.touch), joints(3.35)
    knees = [name for name in start if name.endswith("/knee")]
    assert len(knees) == 6
    for name in knees:
        joint = name.replace("/knee", "/trochanter")
        assert folded[name][2] > start[name][2] + 0.0006
        assert np.linalg.norm(folded[name] - folded[joint]) == pytest.approx(
            np.linalg.norm(start[name] - start[joint]), abs=0.000005
        )


def test_swing_pose_contrasts_reach_hold_and_follow_through(assets):
    bee = assets.bumblebee(length_m=0.016, density=0.05)
    visit = support.ArchedVisit()

    def sample(t):
        stem, rotation = visit.frame(t)
        pose, body, origin = visit.placement(t, bee)
        height = (origin + 0.0055 * body[2] - stem[-1]) @ rotation[2]
        return pose.curl, height

    reach, high = sample(visit.touch)
    for t in (3.375, 3.625, 3.75):
        curl, low = sample(t)
        assert curl - reach > 1.0
        assert high - low > 0.0038
    recoil, open_height = sample(4.18)
    feeding, working_height = sample(5.3)
    assert recoil < feeding - 0.15
    assert open_height > working_height + 0.0008
    quiet = support.ArchedVisit(stiffness_n_m=1.0, mass_kg=0.00006)
    assert quiet.placement(quiet.touch, bee)[0].curl == pytest.approx(0.35)


def test_wing_modifier_partitions_entire_mesh(assets):
    bee = assets.bumblebee(density=0.04)
    pose = model.BeePose(stroke=0.8)
    parts = {p.name: p for p in bee.mesh(pose)}
    rest = {p.name for p in bee.mesh(pose, include_wings=False)}
    sweep = {p.name: p for p in bee.wing_mesh(pose)}
    assert rest.isdisjoint(sweep)
    assert rest | sweep.keys() == parts.keys()
    for name, part in sweep.items():
        np.testing.assert_array_equal(part.triangles, parts[name].triangles)


@pytest.mark.parametrize("side", [-1, 1])
def test_basket_load_is_seated_and_widens_distally(side):
    for fill in (0.1, 0.5, 1.0, 1.5):
        part = model.basket_load(
            "hind", np.zeros(3), 4 * model.Z, model.X, model.Y, model.Z, fill, side
        )
        x, y, z = part.triangles.reshape(-1, 3).T
        assert 0.12 < y.min() < 0.18 < y.max()
        assert np.ptp(x[z > 2.38]) > np.ptp(x[z < 2.38])
        assert z.min() > 0 and z.max() <= 4.1


def test_vein_radius_leaves_membranes_and_articulation_unchanged(assets):
    def wing(radius):
        bee = assets.bumblebee(vein_radius=radius, seed=41)
        return {p.name: p.triangles for p in bee.wing_mesh()}

    thin, thick = wing(0.6), wing(1.4)
    assert thin.keys() == thick.keys()
    assert any("/vein" in name for name in thin)
    for name, tri in thin.items():
        assert tri.shape == thick[name].shape
        assert np.array_equal(tri, thick[name]) == ("/vein" not in name)


def test_each_fork_follows_the_arched_corolla(assets):
    visit = support.ArchedVisit()
    bee = assets.bumblebee(length_m=0.016, density=0.05)
    assert visit.placement(visit.touch - 0.1, bee)[0].claw_offsets is None
    assert visit.placement(visit.lift + 0.1, bee)[0].claw_offsets is None
    assert np.all(np.linalg.norm(np.diff(visit.fork_sites, axis=1), axis=2) > 0.0001)
    for t in (visit.touch, visit.touch + 0.125, visit.touch + 0.25):
        stem, rotation = visit.frame(t)
        tips = np.array(
            [
                part.triangles[-16::2, 2].mean(0)
                for part in visit.visitor(t, bee)
                if "/claw" in part.name
            ]
        )
        np.testing.assert_allclose(
            tips.reshape(6, 2, 3), visit.fork_sites @ rotation + stem[-1], atol=1e-10
        )
