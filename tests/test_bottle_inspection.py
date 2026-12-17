"""Dace inspects one authored specimen without changing the pack."""

import base64
import json
import pydoc
import zipfile
from dataclasses import dataclass
from typing import Annotated

import pytest

from waxworks.actions import AssetActions, OperatorActions
from waxworks.assets.container_catalog import container_shapes
from waxworks.di import build_injector
from waxworks.models.containers.weathering import BottleStudy
from waxworks.models.exhibition import Control, controls


@pytest.mark.acceptance
def test_same_public_declaration_drives_gallery_pydoc_and_pack(tmp_path):
    host = build_injector()
    pack = host.inject(AssetActions).build_pack(tmp_path / "objects.zip", segments=12)
    before = pack.read_bytes()
    site = tmp_path / "gallery"
    host.inject(OperatorActions).gallery(site)
    with zipfile.ZipFile(pack) as archive:
        for shape in container_shapes():
            metadata = json.loads(archive.read(f"sources/{shape.key}.json"))[
                "inspection"
            ]
            folder = site / "gallery-static/objects"
            assert metadata == json.loads((folder / f"{shape.key}.json").read_text())
            page = (folder / f"{shape.key}.html").read_text()
            assert f"objects/{shape.key}.html" in (site / "gallery.rst").read_text()
            assert shape.label in page
            doc = pydoc.render_doc(shape.model_class, renderer=pydoc.plaintext)
            assert "Source packs: containers" in doc
            for field in metadata["controls"]:
                assert field["name"] in doc
                assert f'data-name="{field["name"]}"' in page
            if metadata["study"]:
                assert any(a["temporal"] for a in metadata["controls"])
                assert "Reset study" in page
    assert before == pack.read_bytes()


def test_stable_weathering_and_macro():
    bottle = next(
        s for s in container_shapes() if s.key == "bottle_longneck_330"
    ).model()
    pristine = bottle.mesh()
    first = bottle.at(5)
    later = bottle.at(10)
    exposed = set(later.label.cells())
    assert exposed < set(first.label.cells()) < set(bottle.at(0).label.cells())
    assert first.roughness < later.roughness
    assert not bottle.at(20).label.mesh()
    assert bottle.at(20, exposure=0).mesh() == bottle.at(0).mesh()
    assert later.mesh() == bottle.at(10).mesh()
    assert exposed != set(bottle.at(10, seed=43).label.cells())
    macro = bottle.at(10, detail="macro")
    assert set(macro.label.cells()) == exposed
    assert list(macro.pits()) == list(later.pits())
    assert len(macro.mesh()[0].vertices) > len(pristine[0].vertices)
    assert bottle.mesh() == pristine


@pytest.mark.parametrize(
    "kwargs",
    [
        {"age_years": -1},
        {"exposure": 1.1},
        {"exposure": float("nan")},
        {"detail": "fake"},
        {"seed": True},
    ],
)
def test_invalid_samples(kwargs):
    with pytest.raises(ValueError):
        BottleStudy(**kwargs)


def test_reject_unselectable_default():
    @dataclass
    class InvalidStudy:
        age: Annotated[int, Control("Age", (0, 5))] = 1

    with pytest.raises(ValueError, match="age"):
        controls(InvalidStudy)


@pytest.mark.acceptance
def test_decal_objects_and_choices_agree(tmp_path):
    from waxworks.models.decals import BottleLabel, production_decals
    from waxworks.production.manager import ProductionManager

    host = build_injector()
    host.inject(OperatorActions).gallery(tmp_path)
    manager = host.inject(ProductionManager)
    root = tmp_path / "gallery-static"
    sheets = root / "decals"
    gallery = (sheets / "index.html").read_text()
    assert "decals/index.html" in (tmp_path / "gallery.rst").read_text()
    assert "Applies to: Bottle" in pydoc.getdoc(BottleLabel)
    assert len(list(sheets.glob("*.svg"))) == 9
    for decal in production_decals():
        assert (sheets / f"{decal.key}.svg").read_bytes() == manager.source(
            decal.production, decal.source
        ).read_bytes()
        record = json.loads((sheets / f"{decal.key}.json").read_text())
        assert record["asset_id"] == "decal." + decal.key
        assert record["license"] == "CC-BY-4.0"
        for shape in container_shapes():
            page = (root / "objects" / f"{shape.key}.html").read_text()
            eligible = (
                shape.key.startswith("tin_")
                if decal.source.startswith("tins/")
                else shape.key.startswith("bottle_")
            )
            payload = json.loads(page.split('id="samples">')[1].split("</script>")[0])
            assert (decal.key in payload["prints"]) == eligible
            if eligible:
                uri = payload["prints"][decal.key]
                assert uri.startswith("data:image/svg+xml;base64,")
                assert (
                    base64.b64decode(uri.split(",")[1])
                    == (sheets / f"{decal.key}.svg").read_bytes()
                )
            assert (shape.asset_id in record["applies_to"]) == eligible
            assert (f'{shape.key}.html?decal={decal.key}"' in gallery) == eligible
            assert (f'<option value="{decal.key}">' in page) == eligible
            assert ('id="decal"' in page) == (not shape.key.startswith("can_"))


def test_texture_compatibility_is_opt_in():
    from waxworks.assets.meta_object import Texture
    from waxworks.models.containers.container import Bottle, Can, SwingTopBottle
    from waxworks.models.exhibition import Exhibit

    @Exhibit(applies_to=(Bottle,))
    class Frost(Texture):
        """Test procedural finish."""

    assert Frost.__exhibit__.matches(SwingTopBottle)
    assert not Frost.__exhibit__.matches(Can)
    assert not Exhibit().matches(Bottle)
    assert not Exhibit(gallery=False, applies_to=(Bottle,)).matches(Bottle)
