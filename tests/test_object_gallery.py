"""Public gallery coverage and actual preview/source artifacts."""

import json
import xml.etree.ElementTree as ET

from scripts.build_gallery import build_gallery
from waxworks.assets import builtin_catalog


def test_every_public_catalog_object_has_preview_and_definition(tmp_path):
    catalog = builtin_catalog()
    assert build_gallery(tmp_path) == {a.asset_id for a in catalog.assets}
    page = (tmp_path / "gallery.rst").read_text()
    media = tmp_path / "gallery-static/gallery-media"
    for asset in catalog.assets:
        key = asset.asset_id.split(".")[-1]
        assert f"gallery-media/{key}.svg" in page
        root = ET.parse(media / f"{key}.svg").getroot()
        assert root.findall("{http://www.w3.org/2000/svg}polygon")
        definition = json.loads((media / f"{key}.json").read_text())
        assert definition["asset_id"] == asset.asset_id
    assert len(list(media.glob("*.html"))) == 6
    assert "blockout" in page and "Rig demonstrations" in page
    assert "local-assets/" not in page
    assert "productions/002-reed-bed" in page
    assert (media / "bumblebee.glb").read_bytes()[:4] == b"glTF"
    for image in ("001200", "002856", "003480", "004824", "005088"):
        location = f"_static/productions/002-reed-bed/{image}.jpg"
        assert location in page and (tmp_path / location).is_file()


def test_production_inspectors(tmp_path):
    """Verify scored placements, reverse bindings and opt-in animation."""
    from PIL import Image

    from waxworks.actions import OperatorActions
    from waxworks.di import build_injector
    from waxworks.production.manager import ProductionManager

    host = build_injector()
    host.inject(OperatorActions).gallery(tmp_path)
    assert (
        'data-default="production:riverbed-resonance"'
        in (tmp_path / "gallery.rst").read_text()
    )
    folder = tmp_path / "gallery-static/library"
    records = {p.stem: json.loads(p.read_text()) for p in folder.glob("*.json")}
    score = host.inject(ProductionManager).source(
        "riverbed-resonance", "handoff-v4/waxworks-scene.json"
    )
    for placement in json.loads(score.read_text())["placements"]:
        record = records["river." + placement["placement_id"]]
        assert record["parameters"] == placement["parameters"]
        assert record["source"] == placement["asset_id"]
        assert len([d for d in record["requires"] if d.startswith("decal.")]) == 1
    for key, record in records.items():
        for dep in record["requires"]:
            if not dep.startswith("decal."):
                assert key in records[dep]["used_by"]
    for key in ("bumblebee", "first.lamp", "first.desk", "first.bottle"):
        for paths in records[key]["frames"].values():
            with Image.open(folder / (paths[0] + ".gif")) as loop:
                assert loop.n_frames > 1
            assert all((folder / p).is_file() for p in paths)
    assert (
        "first.laminate" in records["first.waxworks.scene001.desktop_grain"]["used_by"]
    )
    assert "first.laminate" in records["first.waxworks.scene001.grain"]["compatible"]

    for key in ("first.desk", "first.lamp", "river.glass_50"):
        record = records[key]
        assert record["finishes"]
        for finish, views in record["finishes"].items():
            assert key in records[finish]["compatible"]
            assert views.keys() == record["frames"].keys()
            for view, paths in views.items():
                original = record["frames"][view]
                assert len(paths) == len(original)
                assert all((folder / name).exists() for name in paths)
                assert (folder / paths[0]).read_bytes() != (
                    folder / original[0]
                ).read_bytes()
    assert set(records["reed.dust"]["frames"]) == {"Albedo", "Roughness", "Height"}
    assert "reed.soil" in records["reed.dust"]["used_by"]
    assert records["reed.grains"]["requires"] == ["reed.aggregate"]
    assert "Macro · mineral grains" in records["reed.grains"]["frames"]
    for paths in records["reed.grains"]["frames"].values():
        assert len({(folder / path).read_bytes() for path in paths}) == 5
