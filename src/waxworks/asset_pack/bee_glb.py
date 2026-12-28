"""Static GLB snapshot of the groomed, posed insect with named mesh nodes."""

import json
import struct

import numpy as np

from waxworks.environment.bumblebee import unit


def encode_bee(bee, pose):
    """Pack nonindexed, double-sided triangles with linear vertex colours."""
    data = bytearray()
    doc = {
        "asset": {
            "version": "2.0",
            "generator": "Waxworks",
            "copyright": "Copyright (c) 2026 Richard Lee",
        },
        "extras": {
            "license": "CC BY 4.0",
            "creator": "Richard Lee / Waxworks",
            "parameters": bee.instance.parameters,
            "pose": vars(pose),
        },
        "scene": 0,
        "scenes": [{"nodes": []}],
        "nodes": [],
        "meshes": [],
        "materials": [],
        "accessors": [],
        "bufferViews": [],
        "buffers": [],
    }
    roles = {}

    def attribute(rows, color=False, bounds=False):
        start = len(data)
        data.extend(rows.tobytes())
        doc["bufferViews"].append(
            dict(buffer=0, byteOffset=start, byteLength=len(data) - start, target=34962)
        )
        record = dict(
            bufferView=len(doc["bufferViews"]) - 1,
            count=len(rows),
            type="VEC4" if color else "VEC3",
            componentType=5121 if color else 5126,
        )
        if color:
            record["normalized"] = True
        if bounds:
            record.update(min=rows.min(axis=0).tolist(), max=rows.max(axis=0).tolist())
        doc["accessors"].append(record)
        return len(doc["accessors"]) - 1

    for part in bee.mesh(pose):
        role = part.material
        if role not in roles:
            roles[role] = len(roles)
            doc["materials"].append(
                dict(
                    name=role,
                    doubleSided=True,
                    alphaMode="BLEND" if role == "wing" else "OPAQUE",
                    pbrMetallicRoughness=dict(
                        baseColorFactor=[1, 1, 1, 0.26 if role == "wing" else 1],
                        metallicFactor=0,
                        roughnessFactor={"eye": 0.16, "wing": 0.25, "pile": 0.84}.get(
                            role, 0.53
                        ),
                    ),
                )
            )
        # Rotate Z-up to glTF Y-up. Keep the authored bent strand normals.
        xyz = part.triangles.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1]
        n = unit(part.normals.reshape(-1, 3)[:, [0, 2, 1]].astype(float) * [1, 1, -1])
        n[np.linalg.norm(n, axis=1) < 0.5] = [0, 1, 0]
        rgba = np.full((len(xyz), 4), 255, dtype="u1")
        rgba[:, :3] = np.repeat(np.rint(part.colors.clip(0, 1) * 255), 3, axis=0)
        attrs = dict(
            POSITION=attribute(xyz.astype("<f4"), bounds=True),
            NORMAL=attribute(n.astype("<f4")),
            COLOR_0=attribute(rgba, color=True),
        )
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=part.name, mesh=len(doc["meshes"])))
        doc["meshes"].append(
            dict(
                name=part.name,
                primitives=[dict(attributes=attrs, material=roles[role])],
            )
        )
    doc["buffers"].append(dict(byteLength=len(data)))
    header = json.dumps(
        doc, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    header += b" " * (-len(header) % 4)
    return (
        struct.pack(
            "<4sIII4s", b"glTF", 2, 28 + len(header) + len(data), len(header), b"JSON"
        )
        + header
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )
