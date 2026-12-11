"""Pure Python glTF 2.0 mesh delivery; no renderer or external application."""
from __future__ import annotations

import json
import math
import struct

from waxworks.mesh_preview.container_mesh import Mesh


def encode_glb(meshes: list[Mesh], shaders: list[dict], attribution: dict) -> bytes:
    """Encode triangulated geometry and bound PBR surfaces into one GLB.

    Source coordinates are metres, right-handed Z up; output uses glTF Y up
    via (x, z, -y). Area-weighted normals match the preview's smoothing scheme.
    IOR uses KHR_materials_ior. Procedural grain remains source metadata, not a
    baked image or executable shader. No image textures are claimed.

    Args:
        meshes: Named mesh parts with material roles and triangle indices.
        shaders: Bound Shader documents, keyed by material_name.
        attribution: JSON-compatible asset credit and license details.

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
    roles = {}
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
                       'procedural_texture_rendering': 'not baked; see source definitions'}})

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
    for mesh in meshes:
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
        primitive = {'attributes': {
            'POSITION': accessor(vertices, 'VEC3', 5126, 34962),
            'NORMAL': accessor(normals, 'VEC3', 5126, 34962)},
            'indices': accessor([(i,) for face in mesh.triangles for i in face], 'SCALAR', 5125, 34963),
            'material': roles[mesh.role], 'mode': 4}
        index = len(doc['meshes'])
        doc['meshes'].append({'name': mesh.name, 'primitives': [primitive]})
        doc['nodes'].append({'name': mesh.name, 'mesh': index})
        doc['scenes'][0]['nodes'].append(index)
    doc['buffers'] = [{'byteLength': len(binary)}]
    metadata = json.dumps(doc, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    metadata += b' ' * (-len(metadata) % 4)
    binary.extend(b'\0' * (-len(binary) % 4))
    total = 12 + 8 + len(metadata) + 8 + len(binary)
    return (struct.pack('<4sII', b'glTF', 2, total)
            + struct.pack('<I4s', len(metadata), b'JSON') + metadata
            + struct.pack('<I4s', len(binary), b'BIN\0') + binary)
