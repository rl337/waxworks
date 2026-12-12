"""Internal portable surface baking: linear metallic/roughness PNGs and box UVs.

Tiles contain eight grain cycles; UV scale is cycles/metre divided by eight.
No lighting, colour transfer function or normal perturbation is baked. Red and
blue are unity; green modulates authored roughness. PNG uses RGB8 with no gamma
metadata (glTF metallic/roughness textures are linear data).
"""
from __future__ import annotations

import math
import struct
import zlib

SIZE = 64


def roughness_pixels(parameters: dict, texture: dict) -> bytes:
    """Bake deterministic periodic grain; bump controls roughness contrast only."""
    strength = parameters['bump']
    metallic = parameters['metallic']
    detail = texture['detail'] / 8 * texture['noise_roughness']
    pixels = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            u, v = x / SIZE, y / SIZE
            isotropic = math.sin(2 * math.pi * 8 * u) * math.sin(2 * math.pi * 8 * v)
            brushed = math.sin(2 * math.pi * 16 * v)
            grain = (1 - metallic) * isotropic + metallic * brushed
            grain = (grain + detail * math.cos(2 * math.pi * (13 * u + 11 * v))) / (1 + detail)
            value = round(255 * (1 - strength * (grain + 1) / 2))
            pixels.extend((255, value, 255))
    return bytes(pixels)


def png_bytes(pixels: bytes) -> bytes:
    """Encode a fixed-size RGB tile without dependencies or timestamps."""
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

    rows = b''.join(b'\0' + pixels[y * SIZE * 3:(y + 1) * SIZE * 3] for y in range(SIZE))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def triangle_uvs(vertices, triangles, scale):
    """Return per-corner box-projected UVs in source Z-up metres.

    Dominant face-normal projection avoids collapsed cap UVs. Delivery splits
    vertices at chart boundaries while preserving source smooth normals. Chart
    seams are intentional; this is not a hand-unwrapped decal atlas.
    """
    result = []
    for face in triangles:
        a, b, c = [vertices[i] for i in face]
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
        axis = max(range(3), key=lambda i: abs(n[i]))
        axes = [(1, 2), (0, 2), (0, 1)][axis]
        result.extend([(vertices[i][axes[0]] * scale / 8, vertices[i][axes[1]] * scale / 8) for i in face])
    return result
