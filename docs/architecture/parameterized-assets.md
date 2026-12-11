# Parameterized assets

The foundry turns one authored definition into many scene instances and an
interactive game manifest. Requirements:
[parameterized-assets](../requirements/parameterized-assets.md). Field
contract: [game-asset manifest](../reference/game-asset-manifest.md).

```mermaid
flowchart LR
  A[Asset definition] --> B[Bind parameters]
  B --> C[Resolved parts and bounds]
  C --> D[Game asset manifest]
  E[Scene placements] --> B
  D --> F[Game scene manifest]
  G[Meta objects] --> H[SceneLook.produce]
  F --> H
  H --> I[waxworks.scene_objects/1]
```

## Boundaries

| Piece | Role |
|-------|------|
| `src/waxworks/assets/` | Injector-agnostic definitions, expressions, binding, manifests |
| `waxworks.assets.meta_object` | Textures, shaders, lights, cameras, worlds. No mesh parts |
| `waxworks.assets.minimalist_office_look` | Curated office instances. Docstrings are the knob write-ups |
| `SceneLook.produce` | `waxworks.scene_objects/1`. Contract: [scene objects](../reference/scene-objects.md) |
| `AssetCatalog` | Curated physical definitions. `WaxworksConfig.get_asset_catalog` owns the instance |
| Local renderer (future) | Meshes plus render settings; consumes `produce()` |
| `waxworks assets` | Operator list / show / instantiate |
| `waxworks.parameterized_asset` | Guidance soft point, then `ParameterizedAssetLocalWork` compiles the manifest |
| Local mesh export worker (future) | Applies construct plans and fills `export.bytes` |
| Legacy source archives | Remain in the original repository; excluded from Waxworks |

Dimension expressions allow numbers, parameter names, parentheses, and
`+ - * /`. They do not call functions. Boolean and choice parameters are
gameplay state. They are not sizes.

Blockout keeps the same bounds and interactions as the named-part build. It
replaces the parts with a single box so a game can stand in a measurable
volume before the parts are modeled.

A scene does not bake meshes. It records placements. Each placement compiles
its own asset manifest. Collision stays in asset-local space. The placement
carries the world transform.

Textures, shaders, lights, cameras, and worlds are meta objects
(PFA-09). They reuse parameter binding and they do not carry mesh parts.
Callers compose them in Python. `SceneLook.produce` merges the placements
it is given with that look into `waxworks.scene_objects/1` (PFA-11). The
write-up for each knob is the object's docstring, checked by a doctest
(PFA-10). A local renderer reads the document for surfaces, lights, the
camera, and the world, and keeps samples, resolution, and view transform
for itself (PFA-12).
