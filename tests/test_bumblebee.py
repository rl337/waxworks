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
        targets = load.landing_sites @ load.rotation(drop) + load.stalk(drop)[-1]
        assert np.linalg.norm(centres - targets, axis=1).max() < 0.000033
