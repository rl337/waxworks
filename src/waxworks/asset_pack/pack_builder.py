"""Curated container pack: explicit membership, provenance and reproducible bytes."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import zipfile
from dataclasses import asdict
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path

from waxworks.asset_pack.glb_export import encode_glb
from waxworks.assets.container_catalog import container_shapes
from waxworks.assets.container_look import container_look
from waxworks.mesh_preview.container_mesh import obj_text

LIMITATIONS = [
    'Surface grain modulates roughness through embedded linear PNG maps; no normal maps or displacement.',
    'Glass is opaque as authored; no optical transmission is invented.',
    'Camera/world and shader source are retained; GLBs contain individual models without camera or lighting setups, not studio renders.',
    'Box UV chart seams can be visible; no decals, animation or rig are authored.',
    'Reference-led profiles are approximate, not certified CAD or acoustic models.',
    'Other catalog assets have construction plans only and are not exported as substitute meshes.',
]


def _json(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


class AssetPackBuilder:
    """Build only project-authored container assets; never scan private sources.

    Bound through WaxworksConfig so callers may substitute a different builder.
    Membership and attribution are deliberately independent of a user's catalog.
    """

    def build(self, output: Path, *, segments: int = 64, include_obj: bool = False) -> Path:
        """Write an atomic, reproducible ZIP containing six GLBs and source files.

        Args:
            output: Archive path; existing files are atomically replaced on success.
            segments: Radial resolution, integer 12 through 256.
            include_obj: Add geometry-only OBJ files in source Z-up coordinates.

        Returns:
            The written ZIP path. No publication, network calls or source mutation.

        Raises:
            ValueError: Unsupported resolution.
            OSError: Cannot create/write the destination.

        >>> from tempfile import TemporaryDirectory
        >>> from pathlib import Path
        >>> from waxworks.asset_pack.pack_builder import AssetPackBuilder
        >>> with TemporaryDirectory() as directory:
        ...     path = AssetPackBuilder().build(Path(directory) / 'pack.zip', segments=12)
        ...     print(path.name, path.stat().st_size > 0)
        pack.zip True
        """
        if type(segments) is not int or not 12 <= segments <= 256:
            raise ValueError('segments must be an integer between 12 and 256')
        content = {}
        look = container_look()
        shaders = [s.to_dict() for s in look.shaders]
        # Bind the parameters, retaining full authored definitions separately.
        bound = [{'material_name': s.material_name, 'shader_id': s.shader_id,
                  'texture_id': s.texture_id, 'parameters': s.bind()} for s in look.shaders]
        source_look = {'look_id': look.look_id, 'shaders': shaders,
                       'textures': [t.to_dict() for t in look.textures],
                       'camera': look.camera.to_dict(), 'world': look.world.to_dict()}
        content['sources/container-look.json'] = _json(source_look)
        resources = files('waxworks')
        source_modules = [
            'models/exhibition.py', 'models/containers/weathering.py', 'models/detail.py','models/lathe_profile.py',
            'models/containers/parameters.py', 'models/base.py', 'models/containers/container.py', 'models/containers/components.py', 'models/containers/__init__.py', 'models/__init__.py','assets/container_catalog.py', 'assets/container_look.py',
                          'mesh_preview/container_mesh.py', 'asset_pack/glb_export.py',
                          'asset_pack/pack_builder.py', 'asset_pack/material_bake.py', 'mesh_preview/material_renderer.js']
        for name in source_modules:
            content['sources/software/' + name] = resources.joinpath(name).read_bytes()
        for name in ('LICENSE', 'LICENSE-ASSETS.md'):
            content[name] = files('waxworks.asset_pack').joinpath(name).read_bytes()
        credit = {'creator': 'Richard Lee / Waxworks', 'copyright': 'Copyright (c) 2026 Richard Lee',
                  'license': 'CC-BY-4.0', 'license_url': 'https://creativecommons.org/licenses/by/4.0/',
                  'source': 'https://github.com/rl337/waxworks',
                  'changes': 'Original procedural mesh generation; GLB axes converted from Z up to Y up.'}
        entries = []
        for shape in container_shapes():
            exhibit = getattr(shape.model_class, "__exhibit__", None)
            if exhibit is None or "containers" not in exhibit.packs:
                continue
            description = exhibit.describe(shape)
            definition = shape.definition()
            parameters = {p.name: p.default for p in definition.parameters}
            meshes = shape.model(parameters).mesh(segments)
            name = f'meshes/{shape.key}.glb'
            content[name] = encode_glb(meshes, bound, {**credit, 'asset_id': shape.asset_id}, textures=[{'texture_id': t.texture_id, 'parameters': t.bind()} for t in look.textures])
            content[f'sources/{shape.key}.json'] = _json({
                'inspection': description, 'definition': definition.to_dict(), 'shape': {**asdict(shape), 'model_class': shape.model_class.__name__}, 'parameters': parameters})
            if include_obj:
                content[f'obj/{shape.key}.obj'] = obj_text(meshes).encode()
            entries.append({'id': shape.asset_id, 'label': shape.label, 'file': name,
                            'attribution': credit, 'dimension_reference': shape.source,
                            'parameters': parameters, 'parts': len(meshes),
                            'vertices': sum(len(m.vertices) for m in meshes),
                            'triangles': sum(len(m.triangles) for m in meshes)})
        content['ATTRIBUTION.md'] = ('# Asset attribution\n\n' + credit['copyright']
            + '\n\nOriginal meshes and baked material textures: Richard Lee / Waxworks. CC BY 4.0:\n'
            + credit['license_url'] + '\nSource: ' + credit['source']
            + '\nRetain credit, license link and indications of modifications.\n'
            + 'Dimension references are identified in manifest.json; no reference photographs are bundled.\n'
            + 'Software under sources/software is MIT; see LICENSE.\n').encode()
        content['README.md'] = ('# Waxworks container asset pack\n\n'
            'Six standalone GLBs; metres, right-handed Y up. OBJ is optional, metres/Z up.\n'
            'PBR materials use linear base colour, metalness, roughness and KHR_materials_ior.\n'
            'No external resources are needed to load a GLB.\n\n'
            + '\n'.join('- ' + item for item in LIMITATIONS)
            + '\n\nRebuild with the recorded Waxworks version and source files:\n'
            + 'waxworks assets build-pack --segments ' + str(segments)
            + (' --include-obj' if include_obj else '') + '\n'
            + 'JSON sources retain profiles, parameters and look definitions; software snapshots\n'
            + 'require the matching Waxworks package, not just these extracted modules.\n').encode()
        content['manifest.json'] = _json({
            'schema': 'waxworks.asset_pack/1', 'pack_id': 'waxworks.containers',
            'waxworks_version': version('waxworks'), 'segments': segments,
            'include_obj': include_obj, 'units': 'm', 'glb_up_axis': 'y', 'source_up_axis': 'z',
            'assets': entries, 'limitations': LIMITATIONS,
            'files': {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
                      for name, data in sorted(content.items())}})
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix='.waxworks-pack-', dir=output.parent)
        try:
            with os.fdopen(fd, 'wb') as stream, zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_STORED) as archive:
                for name, data in sorted(content.items()):
                    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, data)
            os.replace(temporary, output)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return output
