"""Write a portable, offline HTML inspector and per-asset OBJ meshes."""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path

from waxworks.asset_pack.material_bake import SIZE, roughness_pixels, triangle_uvs
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.compile_foundry_request import compile_foundry_request
from waxworks.assets.container_catalog import container_shapes
from waxworks.assets.container_look import container_look
from waxworks.mesh_preview.container_mesh import obj_text


def write_container_preview(catalog: AssetCatalog, output: Path, segments=64, *, policy=None) -> Path:
    """Write six OBJ meshes, JSON manifests, and a self-contained HTML viewer.

    Args:
        catalog: Catalog containing the built-in container study and definitions.
        output: Destination directory; created if absent. Existing named outputs
            are overwritten. Do not point this at irreplaceable source assets.
        segments: Radial mesh resolution; use the CLI's supported range 12–256.

    Returns:
        Path to index.html. Coordinates are metres, Z up; OBJ is geometry only.

    Raises:
        AssetCompileError: The catalog cannot resolve the container study.
        OSError: Output files cannot be written.
        ValueError: Mesh resolution is invalid.

    >>> from waxworks.mesh_preview.container_preview import Path, write_container_preview
    >>> from tempfile import TemporaryDirectory
    >>> from waxworks.assets import builtin_catalog
    >>> with TemporaryDirectory() as directory:
    ...     page = write_container_preview(builtin_catalog(), Path(directory), segments=12)
    ...     print(page.name, len(list(page.parent.glob("*.obj"))))
    index.html 6
    """
    manifest = compile_foundry_request(catalog, {"scene_id": "waxworks.container_study"})
    look = container_look().produce(manifest)
    texture_by_id = {t['texture_id']: t['parameters'] for t in look['textures']}
    for shader in look['shaders']:
        texture = texture_by_id[shader['texture_id']]
        shader['baked_roughness'] = {'size': SIZE, 'pixels': list(roughness_pixels(shader['parameters'], texture))}
    output.mkdir(parents=True, exist_ok=True)
    assets = []
    for shape in container_shapes():
        definition = catalog.asset(shape.asset_id)
        parameters = {p.name: p.default for p in definition.parameters}
        meshes = shape.model(parameters).mesh(segments)
        documents = [mesh.to_dict() for mesh in meshes]
        shaders = {s['material_name']: s for s in look['shaders']}
        for mesh, document in zip(meshes, documents, strict=True):
            texture = texture_by_id[shaders[mesh.role]['texture_id']]
            document['uvs'] = triangle_uvs(mesh.vertices, mesh.triangles, texture['scale'])
        assets.append(
            {
                "id": shape.asset_id,
                "key": shape.key,
                "label": shape.label,
                "parameters": parameters,
                "features": shape.features,
                "source": shape.source,
                "meshes": documents,
            }
        )
        (output / f"{shape.key}.obj").write_text(obj_text(meshes), encoding="utf-8")
    payload = {
        "schema": "waxworks.mesh_preview/1",
        "units": "m",
        "up_axis": "z",
        "assets": assets,
        "look": look,
        "scene": manifest,
    }
    (output / "container_meshes.json").write_text(json.dumps(payload), encoding="utf-8")
    (output / "scene.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    template = (
        files("waxworks.mesh_preview")
        .joinpath("container_viewer.html")
        .read_text(encoding="utf-8")
    )
    if policy is not None:
        payload["indexedTransparency"] = policy.indexed_transparency
    html = template.replace(
        "__MESH_DATA__", json.dumps(payload).replace("<", "\\u003c")
    )
    renderer = (
        files("waxworks.mesh_preview")
        .joinpath("material_renderer.js")
        .read_text(encoding="utf-8")
    )
    html = html.replace("__MATERIAL_RENDERER__", renderer)
    path = output / "index.html"
    path.write_text(html, encoding="utf-8")
    return path
