"""Dace can scrub real, reproducible Reed Bed specimen portraits."""

import json

import pytest
from PIL import Image

from waxworks.actions import OperatorActions
from waxworks.di import build_injector


@pytest.mark.acceptance
def test_plant_inspectors(tmp_path):
    build_injector().inject(OperatorActions).gallery(tmp_path)
    page = (tmp_path / "gallery.rst").read_text()
    folder = tmp_path / "gallery-static/plants"
    for name in ("draba", "pimpernel", "poppy", "poa", "aira"):
        assert f"plants/{name}.html" in page
        inspector = (folder / f"{name}.html").read_text()
        spec = json.loads((folder / f"{name}.json").read_text())
        assert spec["control"]["temporal"] and spec["control"]["unit"] == "days"
        assert [s["day"] for s in spec["stages"]] == spec["control"]["samples"]
        assert 'type="range"' in inspector and spec["latin"] in inspector
        assert spec["seed"] == 1
        hashes = set()
        for stage in spec["stages"]:
            assert ("detail" in stage) == (
                name in ("draba", "pimpernel", "poppy") and stage["day"] >= 132
            )
            assert "overhead" in stage and stage["overhead"] != stage["whole"]
            for view in ("whole", "detail", "overhead"):
                if view not in stage:
                    continue
                frame = stage[view]
                assert frame["span_mm"] > 0 and frame["image"] in inspector
                with Image.open(folder / frame["image"]) as photo:
                    assert photo.size == (720, 720)
                    assert photo.getbbox() and any(
                        high - low > 20 for low, high in photo.getextrema()
                    )
                    hashes.add(photo.resize((24, 24)).tobytes())
        assert len(hashes) >= 5


@pytest.mark.acceptance
def test_gallery_builds(tmp_path):
    from urllib.parse import urlsplit
    from zipfile import ZipFile

    from scripts.check_documentation import Targets
    from waxworks.actions import AssetActions

    host = build_injector()
    operator = host.inject(OperatorActions)

    def build(name):
        folder = tmp_path / name.replace(":", "-")
        ids = operator.gallery(folder, build=name)
        assert set(json.loads((folder / "manifest.json").read_text())["objects"]) == ids
        for page in folder.rglob("*.html"):
            parsed = Targets()
            parsed.feed(page.read_text())
            for url in map(urlsplit, parsed.links):
                if not url.scheme:
                    assert (page.parent / url.path).exists(), url
        return ids

    plants = build("collection:plants")
    assert len(plants) == 5 and build("production:reed-bed") == plants | {
        "bumblebee",
        "reed.coat",
        "reed.soil",
        "reed.stone",
        "reed.foothill",
        "reed.grains",
        "reed.aggregate",
        "reed.dust",
    }
    assert build("collection:grasses") == {"plant.poa", "plant.aira"}
    assert not list((tmp_path / "collection-grasses").rglob("poppy*"))
    assert build("production:first-light") >= {
        "decal.issues",
        "decal.concern",
        "first.desk",
        "first.lamp",
        "first.bottle",
    }
    assert len(build("collection:decals")) == 9
    assert len(build("collection:bottles")) == 3
    with ZipFile(
        host.inject(AssetActions).build_pack(tmp_path / "containers.zip", segments=12)
    ) as archive:
        ids = {
            json.loads(archive.read(n))["inspection"]["asset"]
            for n in archive.namelist()
            if n.startswith("sources/")
            and n.endswith(".json")
            and "inspection" in json.loads(archive.read(n))
        }
    assert build("pack:containers") == ids and len(ids) == 6
    with pytest.raises(ValueError):
        operator.gallery(tmp_path / "invalid", build="pack:unknown")
    assert not (tmp_path / "invalid").exists()
    with pytest.raises(FileExistsError):
        build("pack:containers")


def test_inherited_views_and_implicit_builds():
    from waxworks.models.containers.container import Bottle, SwingTopBottle
    from waxworks.models.exhibition import Exhibit, NativeView

    assert "pack:containers" in Bottle.__exhibit__.builds()
    assert SwingTopBottle.__exhibit__.views == Bottle.__exhibit__.views
    assert Exhibit(packs=("future",)).builds() == ("pack:future",)
    assert not Exhibit(gallery=False, packs=("future",)).builds()
    other = Exhibit(productions=("another-film",), collections=("plants",))
    assert "collection:plants" in other.builds()
    with pytest.raises(ValueError):
        Exhibit(views=(NativeView("invalid", "Wrong order", minimum_day=3),))
    with pytest.raises(ValueError):
        Exhibit(views=(NativeView("a", "One"), NativeView("a", "Two")))
