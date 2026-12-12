"""Public gallery coverage and actual preview/source artifacts."""
import json
import xml.etree.ElementTree as ET

from scripts.build_gallery import build_gallery
from waxworks.assets import builtin_catalog


def test_every_public_catalog_object_has_preview_and_definition(tmp_path):
    catalog = builtin_catalog()
    assert build_gallery(tmp_path) == {a.asset_id for a in catalog.assets}
    page = (tmp_path / 'gallery.rst').read_text()
    media = tmp_path / 'gallery-static/gallery-media'
    for asset in catalog.assets:
        key = asset.asset_id.split('.')[-1]
        assert f'gallery-media/{key}.svg' in page
        root = ET.parse(media / f'{key}.svg').getroot()
        assert root.findall('{http://www.w3.org/2000/svg}polygon')
        definition = json.loads((media / f'{key}.json').read_text())
        assert definition['asset_id'] == asset.asset_id
    assert len(list(media.glob('*.html'))) == 6
    assert 'blockout' in page and 'No rigged objects' in page
    assert 'local-assets/' not in page
