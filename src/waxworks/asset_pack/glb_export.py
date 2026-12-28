"""Pure Python glTF 2.0 mesh delivery; no renderer or external application."""
from __future__ import annotations

import json
import math
import struct

from waxworks.asset_pack.material_bake import png_bytes, roughness_pixels, triangle_uvs
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.corner_normal_mesh import CornerNormalMesh
from waxworks.models.mesh_transform import MeshSnapshot


def encode_glb(meshes: list[Mesh | CornerNormalMesh], shaders: list[dict], attribution: dict, *, textures: list[dict] | None = None) -> bytes:
    """Encode triangulated geometry and bound PBR surfaces into one GLB.

    Source coordinates are metres, right-handed Z up; output uses glTF Y up
    via (x, z, -y). Area-weighted normals match the preview's smoothing scheme.
    Transmission uses KHR_materials_transmission with OPAQUE alpha coverage;
    consumers without the extension fall back to opaque surfaces.
    IOR uses KHR_materials_ior. Optional linear roughness PNGs use box UVs.
    Delivery vertices split at face boundaries, preserving smooth normals and
    geometric triangles. No normal map or displacement is baked.
    Explicit CornerNormalMesh inputs retain their supplied face-corner normals;
    all corners split and extras.waxworks_canonical_vertex_ids maps delivery IDs
    back to the captured canonical mesh. Plain Mesh normal behavior is unchanged.
    Named vertex sets are preserved in each mesh's extras.waxworks_vertex_sets,
    with IDs remapped to delivered vertices after any UV splits. This is Waxworks
    metadata; third-party editors need explicit support to restore the sets.

    Args:
        meshes: Named mesh parts with material roles and triangle indices.
        shaders: Bound Shader documents, keyed by material_name.
        attribution: JSON-compatible asset credit and license details.
        textures: Bound texture documents; omit for constant PBR materials.

    Returns:
        Complete GLB bytes with embedded vertex/index buffers and no external URI.

    Raises:
        ValueError: Empty/nonfinite geometry, bad triangles, or unknown materials.
    """
    binary = bytearray()
    doc = {'asset': {'version': '2.0', 'generator': 'Waxworks',
                     'copyright': attribution['copyright']},
           'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [],
           'materials': [], 'accessors': [], 'bufferViews': [],
           'extensionsUsed': ['KHR_materials_ior'], 'extras': attribution}
    texture_by_id = {t['texture_id']: t['parameters'] for t in (textures or [])}
    roles = {}
    scales = {}
    for shader in shaders:
        p = shader['parameters']
        roles[shader['material_name']] = len(doc['materials'])
        doc['materials'].append({
            'name': shader['material_name'],
            'pbrMetallicRoughness': {
                'baseColorFactor': [p['base_r'], p['base_g'], p['base_b'], 1.0],
                'metallicFactor': p['metallic'], 'roughnessFactor': p['roughness']},
            'alphaMode': 'OPAQUE', 'doubleSided': False,
            'extensions': {'KHR_materials_ior': {'ior': p['ior']}},
            'extras': {'waxworks_shader': shader,
                       'surface_detail': 'roughness texture only; no normal perturbation'}})
        if p.get('transmission', 0) > 0:
            extension = 'KHR_materials_transmission'
            if extension not in doc['extensionsUsed']:
                doc['extensionsUsed'].append(extension)
            doc['materials'][-1]['extensions'][extension] = {'transmissionFactor': p['transmission']}
        if textures is not None and shader.get('texture_id'):
            texture = texture_by_id[shader['texture_id']]
            if texture['distortion'] != 0:
                raise ValueError('Portable baking does not support texture distortion')
            scales[shader['material_name']] = texture['scale']
            image = png_bytes(roughness_pixels(p, texture))
            binary.extend(b'\0' * (-len(binary) % 4))
            view = len(doc['bufferViews'])
            doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(image)})
            binary.extend(image)
            index = len(doc.setdefault('images', []))
            doc['images'].append({'bufferView': view, 'mimeType': 'image/png'})
            doc.setdefault('textures', []).append({'source': index, 'sampler': 0})
            doc['samplers'] = [{'magFilter': 9729, 'minFilter': 9729, 'wrapS': 10497, 'wrapT': 10497}]
            doc['materials'][-1]['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': index, 'texCoord': 0}

    def accessor(rows, kind, component, target):
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        fmt = '<' + ('f' if component == 5126 else 'I') * len(rows[0])
        for row in rows:
            binary.extend(struct.pack(fmt, *row))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': offset,
                                  'byteLength': len(binary) - offset, 'target': target})
        index = len(doc['accessors'])
        item = {'bufferView': view, 'componentType': component,
                'count': len(rows), 'type': kind}
        if kind == 'VEC3':
            # Bounds reflect the encoded float32 representation.
            encoded = [struct.unpack('<fff', struct.pack('<fff', *row)) for row in rows]
            item.update(min=[min(r[i] for r in encoded) for i in range(3)],
                        max=[max(r[i] for r in encoded) for i in range(3)])
        doc['accessors'].append(item)
        return index

    if not meshes:
        raise ValueError('No mesh parts supplied')
    for source in meshes:
        explicit_normals = source.corner_normals if type(source) is CornerNormalMesh else None
        mesh = source._snapshot if type(source) is CornerNormalMesh else MeshSnapshot.capture(source)
        if mesh.role not in roles or not mesh.vertices or not mesh.triangles:
            raise ValueError('Mesh must have geometry and a known material')
        vertices = [(float(x), float(z), -float(y)) for x, y, z in mesh.vertices]
        if not all(math.isfinite(v) for row in vertices for v in row):
            raise ValueError('Nonfinite vertex')
        normals = [[0.0, 0.0, 0.0] for _ in vertices]
        for face in mesh.triangles:
            if len(face) != 3 or any(not isinstance(i, int) or i < 0 or i >= len(vertices) for i in face):
                raise ValueError('Invalid triangle indices')
            a, b, c = [vertices[i] for i in face]
            u, v = ([b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)])
            n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
            if math.hypot(*n) == 0:
                raise ValueError('Degenerate triangle')
            for i in face:
                for k in range(3):
                    normals[i][k] += n[k]
        if any(math.hypot(*n) == 0 for n in normals):
            raise ValueError('Undefined vertex normal')
        normals = [[v / math.hypot(*n) for v in n] for n in normals]
        if explicit_normals is not None:
            normals = [(float(x), float(z), -float(y)) for x,y,z in explicit_normals]
        uv = None
        faces = mesh.triangles
        if mesh.role in scales:
            uv = triangle_uvs(mesh.vertices, faces, scales[mesh.role])
        if uv is not None or explicit_normals is not None:
            vertices = [vertices[i] for face in faces for i in face]
            if explicit_normals is None:
                normals = [normals[i] for face in faces for i in face]
            faces = [tuple(range(i, i + 3)) for i in range(0, len(vertices), 3)]
        primitive = {'attributes': {
            'POSITION': accessor(vertices, 'VEC3', 5126, 34962),
            'NORMAL': accessor(normals, 'VEC3', 5126, 34962)},
            'indices': accessor([(i,) for face in faces for i in face], 'SCALAR', 5125, 34963),
            'material': roles[mesh.role], 'mode': 4}
        if uv is not None:
            primitive['attributes']['TEXCOORD_0'] = accessor(uv, 'VEC2', 5126, 34962)
        index = len(doc['meshes'])
        mesh_document = {'name': mesh.name, 'primitives': [primitive]}
        if mesh.vertex_sets:
            delivered_ids = [i for face in mesh.triangles for i in face] if uv is not None or explicit_normals is not None else range(len(mesh.vertices))
            groups = {}
            memberships = 0
            for name, ids in mesh.vertex_sets:
                source_members = set(ids.indices)
                remapped = []
                for output_id, source_id in enumerate(delivered_ids):
                    if source_id in source_members:
                        if memberships >= 1_000_000:
                            raise ValueError('GLB vertex membership budget exceeded')
                        remapped.append(output_id)
                        memberships += 1
                groups[name] = remapped
            mesh_document['extras'] = {'waxworks_vertex_sets': groups}
        if explicit_normals is not None:
            mesh_document.setdefault('extras', {})['waxworks_canonical_vertex_ids'] = [i for face in mesh.triangles for i in face]
        doc['meshes'].append(mesh_document)
        doc['nodes'].append({'name': mesh.name, 'mesh': index})
        doc['scenes'][0]['nodes'].append(index)
    binary.extend(b'\0' * (-len(binary) % 4))
    doc['buffers'] = [{'byteLength': len(binary)}]
    metadata = json.dumps(doc, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    metadata += b' ' * (-len(metadata) % 4)
    binary.extend(b'\0' * (-len(binary) % 4))
    total = 12 + 8 + len(metadata) + 8 + len(binary)
    return (struct.pack('<4sII', b'glTF', 2, total)
            + struct.pack('<I4s', len(metadata), b'JSON') + metadata
            + struct.pack('<I4s', len(binary), b'BIN\0') + binary)
