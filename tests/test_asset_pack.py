"""Independently decode delivery bytes and compare with authored geometry/contracts."""
import hashlib
import json
import math
import struct
import zipfile
from pathlib import Path

import pytest

from waxworks.asset_pack.pack_builder import AssetPackBuilder
from waxworks.assets.container_catalog import container_shapes
from waxworks.assets.container_look import container_look
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh_preview.container_mesh import build_container


def decode_glb(raw):
    magic, version, length = struct.unpack_from('<4sII', raw)
    assert (magic, version, length) == (b'glTF', 2, len(raw))
    json_size, chunk_type = struct.unpack_from('<I4s', raw, 12)
    assert chunk_type == b'JSON' and json_size % 4 == 0
    doc = json.loads(raw[20:20 + json_size])
    offset = 20 + json_size
    bin_size, chunk_type = struct.unpack_from('<I4s', raw, offset)
    assert chunk_type == b'BIN\0' and bin_size % 4 == 0
    binary = raw[offset + 8:]
    assert len(binary) == bin_size == doc['buffers'][0]['byteLength']
    assert 'uri' not in doc['buffers'][0]
    return doc, binary


def values(doc, binary, index):
    accessor = doc['accessors'][index]
    view = doc['bufferViews'][accessor['bufferView']]
    width = {'SCALAR': 1, 'VEC3': 3, 'VEC2': 2}[accessor['type']]
    fmt = '<' + {5126: 'f', 5125: 'I'}[accessor['componentType']] * width
    offset = view['byteOffset']
    size = struct.calcsize(fmt)
    assert offset % 4 == 0
    assert accessor['count'] * size == view['byteLength']
    assert offset + view['byteLength'] <= len(binary)
    return [struct.unpack_from(fmt, binary, offset + i*size) for i in range(accessor['count'])]


@pytest.mark.parametrize('include_obj', [False, True])
@pytest.mark.parametrize('segments', [12, 64])
def test_pack_geometry_materials_sources_and_credits(tmp_path, include_obj, segments):
    output = tmp_path / 'pack.zip'
    args = ['assets', 'build-pack', '--output', str(output), '--segments', str(segments)]
    assert main(args + (['--include-obj'] if include_obj else [])) == 0
    with zipfile.ZipFile(output) as pack:
        manifest = json.loads(pack.read('manifest.json'))
        assert len(manifest['assets']) == 6
        assert len([p for p in pack.namelist() if p.endswith('.obj')]) == (6 if include_obj else 0)
        assert set(pack.namelist()) == set(manifest['files']) | {'manifest.json'}
        for name, record in manifest['files'].items():
            data = pack.read(name)
            assert hashlib.sha256(data).hexdigest() == record['sha256']
            assert len(data) == record['bytes']
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
        assert b'CC BY 4.0' in pack.read('ATTRIBUTION.md')
        assert b'Creative Commons Attribution 4.0' in pack.read('LICENSE-ASSETS.md')
        assert b'MIT License' in pack.read('LICENSE')
        look = container_look()
        source_look = json.loads(pack.read('sources/container-look.json'))
        assert source_look['textures'] == [t.to_dict() for t in look.textures]
        for shape, entry in zip(container_shapes(), manifest['assets'], strict=True):
            source = json.loads(pack.read(f'sources/{shape.key}.json'))
            assert source['definition'] == shape.definition().to_dict()
            assert source['shape']['profile'] == [list(p) for p in shape.profile]
            assert entry['dimension_reference'] == shape.source
            doc, binary = decode_glb(pack.read(entry['file']))
            assert doc['extras']['license'] == 'CC-BY-4.0'
            assert doc['extras']['creator'] == 'Richard Lee / Waxworks'
            assert doc['extras']['asset_id'] == shape.asset_id
            assert doc['scene'] == 0 and len(doc['scenes'][0]['nodes']) == entry['parts']
            originals = build_container(shape, source['parameters'], segments)
            assert len(doc['meshes']) == len(originals)
            for material, shader in zip(doc['materials'], look.shaders, strict=True):
                p = shader.bind()
                assert {k: v for k, v in material['pbrMetallicRoughness'].items() if k != 'metallicRoughnessTexture'} == {
                    'baseColorFactor': [p['base_r'], p['base_g'], p['base_b'], 1.0],
                    'metallicFactor': p['metallic'], 'roughnessFactor': p['roughness']}
                assert material['extensions']['KHR_materials_ior']['ior'] == p['ior']
                assert material['alphaMode'] == 'OPAQUE'
            for original, exported in zip(originals, doc['meshes'], strict=True):
                primitive = exported['primitives'][0]
                assert doc['materials'][primitive['material']]['name'] == original.role
                positions = values(doc, binary, primitive['attributes']['POSITION'])
                normals = values(doc, binary, primitive['attributes']['NORMAL'])
                indices = [v[0] for v in values(doc, binary, primitive['indices'])]
                assert indices == list(range(3 * len(original.triangles)))
                corners = [original.vertices[i] for face in original.triangles for i in face]
                assert len(positions) == len(corners)
                for actual, (x, y, z), normal in zip(positions, corners, normals, strict=True):
                    assert actual == pytest.approx((x, z, -y), abs=1e-7)
                    assert math.hypot(*normal) == pytest.approx(1, abs=1e-6)
                a = doc['accessors'][primitive['attributes']['POSITION']]
                assert a['min'] == [min(p[i] for p in positions) for i in range(3)]
                assert a['max'] == [max(p[i] for p in positions) for i in range(3)]
        assert not any('local-assets' in name for name in pack.namelist())


def test_deterministic_build_and_failure_preserves_existing_pack(tmp_path):
    builder = AssetPackBuilder()
    a = builder.build(tmp_path / 'a.zip', segments=12)
    before = a.read_bytes()
    b = builder.build(tmp_path / 'b.zip', segments=12)
    assert before == b.read_bytes()
    for bad in (0, 11, 257, True, 12.5):
        with pytest.raises(ValueError):
            builder.build(a, segments=bad)
        assert a.read_bytes() == before


def test_config_substitutes_pack_builder():
    class CustomBuilder(AssetPackBuilder):
        pass

    class Config(WaxworksConfig):
        def get_asset_pack_builder_class(self):
            return CustomBuilder

    assert type(build_injector(Config()).inject(AssetPackBuilder)) is CustomBuilder
