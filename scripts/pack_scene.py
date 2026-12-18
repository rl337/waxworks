"""Public scene recipes. Run each in a fresh working directory, without audio."""

import hashlib
import json
import math
import runpy
import struct
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np

from waxworks.asset_pack.production_payload import canonical_json, inspect_payload
from waxworks.models.decals import Decal, label_bindings
from waxworks.models.exhibition import dependencies
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace

ROOT = Path(__file__).resolve().parents[1]
CREDIT = "Copyright (c) 2026 Richard Lee / Waxworks, CC BY 4.0"


def glb(doc, binary):
    meta = canonical_json(doc)
    meta += b" " * (-len(meta) % 4)
    return (
        struct.pack(
            "<4sII I4s", b"glTF", 2, 28 + len(meta) + len(binary), len(meta), b"JSON"
        )
        + meta
        + struct.pack("<I4s", len(binary), b"BIN\0")
        + binary
    )


def unpack(blob):
    magic, version, total, n, kind = struct.unpack_from("<4sIII4s", blob)
    if (magic, version, total, kind) != (
        b"glTF",
        2,
        len(blob),
        b"JSON",
    ) or struct.unpack_from("<I4s", blob, 20 + n) != (len(blob) - 28 - n, b"BIN\0"):
        raise ValueError("Invalid GLB")
    return json.loads(blob[20 : 20 + n]), memoryview(blob)[28 + n :]


def validate(blob, meshes):
    """Read back positions, topology, normals, UVs, material roles and node bindings."""
    doc, raw = unpack(blob)
    if any("uri" in obj for obj in doc["buffers"] + doc.get("images", [])):
        raise ValueError("External GLB reference")

    def read(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        width = {"VEC3": 3, "VEC4": 4, "SCALAR": 1, "VEC2": 2}[a["type"]]
        array = np.frombuffer(
            raw,
            {5126: "<f4", 5125: "<u4"}[a["componentType"]],
            a["count"] * width,
            v.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(-1, width)
        if array.nbytes > v["byteLength"] or not np.isfinite(array).all():
            raise ValueError("Invalid accessor")
        return array

    for i, (source, m) in enumerate(zip(meshes, doc["meshes"], strict=True)):
        p = m["primitives"][0]
        pos = read(p["attributes"]["POSITION"])
        indices = read(p["indices"]).reshape(-1, 3)
        expected = np.asarray(source.vertices, dtype="<f4")[:, [0, 2, 1]]
        expected[:, 2] *= -1
        if (
            doc["nodes"][i]["mesh"] != i
            or m["name"] != source.name
            or doc["materials"][p["material"]]["name"] != source.role
            or not np.array_equal(pos[indices], expected[np.asarray(source.triangles)])
        ):
            raise ValueError("Geometry mismatch: " + source.name)
        for attr in p["attributes"].values():
            if len(read(attr)) != len(pos):
                raise ValueError("Attribute count mismatch")
        if not np.allclose(
            np.linalg.norm(read(p["attributes"]["NORMAL"]), axis=1),
            1,
            atol=1e-5,
            rtol=0,
        ):
            raise ValueError("Invalid normal")


def river_geometry(meshes, surfaces):
    """Indexed geometry including per-vertex production wind bindings."""
    binary = bytearray()
    doc = dict(
        asset=dict(version="2.0", copyright=CREDIT),
        scene=0,
        scenes=[dict(nodes=list(range(len(meshes))))],
        nodes=[],
        meshes=[],
        materials=[],
        accessors=[],
        bufferViews=[],
    )
    materials = {}
    offset = 0

    def accessor(a, kind):
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(
            dict(
                buffer=0,
                byteOffset=len(binary),
                byteLength=a.nbytes,
                target=34963 if kind == "SCALAR" else 34962,
            )
        )
        binary.extend(a.tobytes())
        doc["accessors"].append(
            dict(
                bufferView=view,
                type=kind,
                count=len(a),
                componentType=5125 if kind == "SCALAR" else 5126,
                min=a.min(0).tolist(),
                max=a.max(0).tolist(),
            )
        )
        return view

    for i, m in enumerate(meshes):
        surface = surfaces.resolve(m)
        key = (m.role, surface)
        if key not in materials:
            materials[key] = len(materials)
            doc["materials"].append(
                dict(
                    name=m.role,
                    pbrMetallicRoughness=dict(
                        baseColorFactor=[*surface.colour, 1.0],
                        metallicFactor=surface.metallic,
                        roughnessFactor=surface.roughness,
                    ),
                    extras=asdict(surface),
                )
            )
        v = np.asarray(m.vertices, float)[:, [0, 2, 1]]
        v[:, 2] *= -1
        f = np.asarray(m.triangles, "<u4")
        n = np.zeros_like(v)
        face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        for j in range(3):
            np.add.at(n, f[:, j], face)
        norm = np.linalg.norm(n, axis=1)
        n[norm == 0] = [0, 1, 0]
        n /= np.where(norm == 0, 1, norm)[:, None]
        attributes = dict(
            POSITION=accessor(v.astype("<f4"), "VEC3"),
            NORMAL=accessor(n.astype("<f4"), "VEC3"),
        )
        if hasattr(m, "motion"):
            wind = np.asarray(m.motion, "<f4")
            wind[:, 3] += offset
            offset += len(m.particles)
            attributes["_WIND"] = accessor(wind, "VEC4")
        p = dict(
            attributes=attributes,
            indices=accessor(f.reshape(-1, 1), "SCALAR"),
            material=materials[key],
        )
        doc["meshes"].append(dict(name=m.name, primitives=[p]))
        doc["nodes"].append(dict(name=m.name, mesh=i))
    doc["buffers"] = [dict(byteLength=len(binary))]
    return glb(doc, binary)


def first():
    from label_export import bake, encode_glb
    from original_masthead import bulb, pose, posed
    from tasklight_scene import scene_look

    bake()
    look = scene_look(pose)
    meshes = [m for group in posed.values() for m in group]
    shaders = [s.to_dict() for s in look.shaders]
    textures = [t.to_dict() for t in look.textures]
    doc, raw = unpack(
        encode_glb(meshes, shaders, dict(copyright=CREDIT), textures=textures)
    )
    # Compose the original still after UV baking so the artwork follows the bottle.
    for node in doc["nodes"]:
        group = node["name"].split("_")[0]
        if group == "desk":
            node["scale"] = [1.8, 1, 1]
        if group in ("lamp", "cord"):
            node["translation"] = [0.35, 0, 0.28]
        if group == "cap":
            node["translation"] = [0.1275, 0, 0.2675]
        if group == "bottle":
            a = -0.7
            node["rotation"] = [0, math.sin(a / 2), 0, math.cos(a / 2)]
            node["translation"] = [
                0.27 - 0.12 * math.cos(a) - 0.04 * math.sin(a),
                0,
                0.31 + 0.12 * math.sin(a) - 0.04 * math.cos(a),
            ]
    scene = dict(
        pose=asdict(pose),
        camera=dict(
            eye_m=[0.55, -1.2, 0.9],
            target_m=[0.55, 0, 0.9],
            focal_px=1800,
            resolution=[3200, 800],
        ),
        bulb_m=bulb.tolist(),
        shaders=shaders,
        textures=textures,
        world=look.world.to_dict(),
        lights=[s.to_dict() for s in look.lights],
    )
    return meshes, glb(doc, raw), scene


def delta(data, frames, word):
    a = np.frombuffer(data, word).reshape(frames, -1).copy()
    for _ in range(2):
        a[1:] -= a[:-1]
    encoded = a.view("u1").T.tobytes()
    b = np.frombuffer(encoded, "u1").reshape(-1, frames).T.copy().view(word)
    for _ in range(2):
        np.cumsum(b, axis=0, dtype=word, out=b)
    if b.tobytes() != data:
        raise ValueError("Track did not round trip")
    return encoded


def river(root, put, labels, dest):
    env = runpy.run_path(
        str(root / "build_review.py"), init_globals={"PACK_ONLY": True}
    )
    out = env["out"]
    meshes = env["scope"]["meshes"]
    objects = env["scope"]["objects"]
    if len(objects) != 30 or len(env["cameras"]) != 5185:
        raise ValueError("Unexpected v1 timeline")
    for i, obj in enumerate(objects):
        slot = (
            i % 3
            if obj["glass_variant"]
            else {"tin_back": 3, "tin_low": 4, "tin_tick": 5, "tin_answer": 6}[
                obj["source_id"]
            ]
        )
        obj["label_asset"] = labels[slot]
    for name in (
        "camera",
        "camera-optics",
        "drip-cues",
        "wind-motion",
        "weather",
        "score-sections",
        "runoff-surfaces",
        "debris-effects",
        "understory-scatter",
    ):
        put(
            "tracks/" + name + ".json",
            canonical_json(json.loads((out / (name + ".json")).read_bytes())),
        )
    for name, word in [("debris-motion", "<u4"), ("plant-motion", "u1")]:
        info = json.loads((out / (name + ".json")).read_bytes())
        data = (out / (name + ".bin")).read_bytes()
        path = "tracks/" + name + ".delta"
        put(path, delta(data, info["frames"], word))
        info.update(
            binary=path, word=word, decoded_sha256=hashlib.sha256(data).hexdigest()
        )
        put("tracks/" + name + ".json", canonical_json(info), [path])
    put("tracks/ground-wetness.bin", (out / "ground-wetness.bin").read_bytes())
    put("SUBMEDIANT-LICENSE.txt", (root / "SUBMEDIANT-LICENSE.txt").read_bytes())
    edition = json.loads((root / "editions/v1/scene.json").read_bytes())
    return (
        meshes,
        river_geometry(meshes, env["surfaces"]),
        dict(
            objects=objects,
            seed=1997,
            edition={
                k: edition[k]
                for k in (
                    "version",
                    "fps",
                    "frames",
                    "source_revision",
                    "duration_seconds",
                    "accepted_date",
                )
            },
            tracks=sorted(p.name for p in Path(dest, "tracks").iterdir()),
        ),
    )


def generate(ident, dest):
    manager = ProductionManager(ProductionWorkspace(ROOT))

    def public(owner):
        p = manager.get(owner)
        if (
            p["visibility"] != "public"
            or p["status"] != "complete"
            or not p["manifest"]["publication"]["reviewed"]
        ):
            raise ValueError(owner)
        return manager.source(owner)

    root = public(ident)
    sys.path.insert(0, str(root))
    files = {}

    def put(name, data, refs=()):
        if name in files or not data:
            raise ValueError(name)
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        files[name] = dict(
            bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            dependencies=sorted(refs),
        )

    labels = []
    for parent in label_bindings():
        if ident not in parent.__exhibit__.packs:
            continue
        for obj in dependencies(parent):
            if not isinstance(obj, Decal):
                raise ValueError("Unsupported binding")
            public(obj.production)
            name = "decals/" + obj.key + ".svg"
            if name not in labels:
                put(name, manager.source(obj.production, obj.source).read_bytes())
                labels.append(name)
    if ident == "first-light" and labels == ["decals/issues.svg"]:
        meshes, blob, scene = first()
    elif ident == "riverbed-resonance" and len(labels) == 7:
        meshes, blob, scene = river(root, put, labels, dest)
    else:
        raise ValueError("Missing production recipe or binding")
    validate(blob, meshes)
    put("scene.glb", blob, labels)
    for name in ["LICENSE", "LICENSE-ASSETS.md"]:
        put(name, (ROOT / name).read_bytes())
    put("README.md", (ROOT / "scripts/pack-format.md").read_bytes())
    scene.update(
        geometry="scene.glb",
        decals=labels,
        parts=len(meshes),
        triangles=sum(len(m.triangles) for m in meshes),
    )
    put("scene.json", canonical_json(scene), list(files))
    manifest = dict(
        schema="waxworks.production_pack/1",
        production_id=ident,
        units="metres",
        coordinates="right-handed Z up, GLB Y up",
        author="Richard Lee",
        license="CC-BY-4.0",
        files=files,
    )
    (dest / "manifest.json").write_bytes(canonical_json(manifest))
    inspect_payload(dest)


if __name__ == "__main__":
    generate(sys.argv[1], Path(sys.argv[2]))
