# Shared source assets

This directory holds intentionally distributed original source assets. Personal
work belongs in the entirely ignored `local-assets/` repository. Existing
`projects/` work stays in place; generated derivatives belong in `build/`.

Shared and private assets use matching type directories:

| Directory | Source material |
| --- | --- |
| `meshes/` | Authored meshes and procedural geometry sources |
| `shaders/` | Reusable shader source and material definitions |
| `textures/` | Authored images and procedural texture definitions |
| `decals/` | Decal artwork and placement/material metadata |
| `bundles/` | Composite assets referencing meshes, shaders, textures and decals |

Use `<type>/<asset-id>/` with provenance notes alongside the source. Record author,
source, licence, modifications and intended use, plus units/coordinates for meshes
and colour space for image assets. Prefer explicit relative references to shared
components over duplicate texture/shader copies. A decal can reference a texture;
a bundle can reference all four types. These directories do not imply a new loader
or decal renderer; those runtime contracts remain future work.

Only promote reviewed originals with redistribution rights. Copy selected sources
from private work; preserve the originals. Keep demos in `examples/` and minimal
fixtures in `tests/fixtures/`. Built-in Python definitions stay in `src/waxworks/`.
See [workspace requirements](../docs/requirements/asset-workspaces.md).

Original project creative assets use [CC BY 4.0](../LICENSE-ASSETS.md). Include
per-asset attribution and preserve third-party component terms. Software remains MIT.
