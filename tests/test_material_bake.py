"""Portable material evidence: decoded PNG channels, UV area and gallery delivery."""
import json
import math
import re
import struct
import zlib

import pytest

from scripts.build_gallery import build_gallery
from tests.test_asset_pack import decode_glb, values
from waxworks.asset_pack.glb_export import encode_glb
from waxworks.asset_pack.material_bake import roughness_pixels
from waxworks.assets.container_look import container_look
from waxworks.mesh_preview.container_mesh import lathe


def decode_png(raw):
    assert raw[:8] == b'\x89PNG\r\n\x1a\n'
    offset, payload, kinds = 8, b'', []
    while offset < len(raw):
        length = struct.unpack_from('>I', raw, offset)[0]
        kind, data = raw[offset+4:offset+8], raw[offset+8:offset+8+length]
        assert zlib.crc32(kind + data) == struct.unpack_from('>I', raw, offset+8+length)[0]
        if kind == b'IHDR':
            assert struct.unpack('>IIBBBBB', data) == (64, 64, 8, 2, 0, 0, 0)
        if kind == b'IDAT':
            payload += data
        kinds.append(kind)
        offset += length + 12
    assert kinds == [b'IHDR', b'IDAT', b'IEND']
    rows = zlib.decompress(payload)
    assert len(rows) == 64 * 193
    assert all(rows[y * 193] == 0 for y in range(64))
    return b''.join(rows[y*193+1:(y+1)*193] for y in range(64))


def test_gallery_export_preview_and_source_have_identical_materials(tmp_path):
    build_gallery(tmp_path)
    page = (tmp_path / 'materials.rst').read_text()
    look = container_look()
    preview = json.loads((tmp_path / 'gallery-static/gallery-media/containers/container_meshes.json').read_text())
    swatches = json.loads(re.search(r'<script id="material-data" type="application/json">(.*?)</script>', page, re.S)[1])
    assert len(swatches['assets']) == len(look.shaders) == 8
    for shader, preview_shader, swatch in zip(look.shaders, preview['look']['shaders'], swatches['assets'], strict=True):
        role, p = shader.material_name, shader.bind()
        root = tmp_path / 'gallery-static/material-media'
        assert f'data-material="{role}"' in page
        pixels = decode_png((root / f'{role}.png').read_bytes())
        assert pixels == bytes(preview_shader['baked_roughness']['pixels'])
        assert set(pixels[0::3]) == set(pixels[2::3]) == {255}
        assert len(set(pixels[1::3])) > 1
        assert min(pixels[1::3]) / 255 >= 1 - p['bump'] - 1/255
        assert max(pixels[1::3]) <= 255
        source = json.loads((root / f'{role}.json').read_text())
        assert source['attribution']['license'] == 'CC-BY-4.0'
        doc, binary = decode_glb((root / f'{role}.glb').read_bytes())
        extensions = doc['materials'][0]['extensions']
        if role in ('glass', 'amber'):
            assert 0 < p['transmission'] < 1
            assert extensions['KHR_materials_transmission']['transmissionFactor'] == p['transmission']
            assert 'KHR_materials_transmission' in doc['extensionsUsed']
            assert preview_shader['parameters']['transmission'] == p['transmission']
        else:
            assert p['transmission'] == 0
            assert 'KHR_materials_transmission' not in extensions
        material = doc['materials'][0]['pbrMetallicRoughness']
        assert material['roughnessFactor'] == p['roughness']
        texture = doc['textures'][material['metallicRoughnessTexture']['index']]
        image = doc['images'][texture['source']]
        assert image['mimeType'] == 'image/png' and 'uri' not in image
        view = doc['bufferViews'][image['bufferView']]
        assert decode_png(binary[view['byteOffset']:view['byteOffset']+view['byteLength']]) == pixels
        primitive = doc['meshes'][0]['primitives'][0]
        uv = values(doc, binary, primitive['attributes']['TEXCOORD_0'])
        for actual, expected in zip(uv, swatch['meshes'][0]['uvs'], strict=True):
            assert actual == pytest.approx(expected, abs=1e-6)
        for a, b, c in zip(uv[0::3], uv[1::3], uv[2::3], strict=True):
            assert all(math.isfinite(v) for point in (a, b, c) for v in point)
            assert abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])) > 1e-10
    assert 'opaque' in page and 'normal maps' in page


def test_zero_contrast_is_uniform_and_distortion_fails_explicitly():
    look = container_look()
    p, texture = look.shaders[0].bind(), look.textures[0].bind()
    assert set(roughness_pixels({**p, 'bump': 0}, texture)) == {255}
    mesh = lathe('test', 'aluminium', [(0, 0), (.05, 0), (.05, .1), (0, .1)], 12)
    shader = {'material_name': 'aluminium', 'parameters': p, 'texture_id': look.textures[0].texture_id}
    with pytest.raises(ValueError, match='distortion'):
        encode_glb([mesh], [shader], {'copyright': 'test'}, textures=[{'texture_id': shader['texture_id'], 'parameters': {**texture, 'distortion': 1}}])
    doc, _ = decode_glb(encode_glb([mesh], [shader], {'copyright': 'test'}))
    assert 'images' not in doc
    assert 'TEXCOORD_0' not in doc['meshes'][0]['primitives'][0]['attributes']
