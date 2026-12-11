# Parameterized assets

Normative model for creating parameterized assets, placing them in scenes, and
exporting interactive game assets.

See [architecture](../architecture/parameterized-assets.md) and the
[game-asset manifest](../reference/game-asset-manifest.md). Agents follow
`.cursor/skills/parameterized-assets/SKILL.md`.

## Motivation

The foundry exists to author an asset once, as a typed parameter schema plus a
construct plan, then instantiate that asset many times inside scenes and hand a
game runtime collision, interactions, and placement. A scene also has a look:
textures, shaders, lights, a camera, and a world, authored once as Python
objects and reused. One-off blend files and the Untitled archive are not that
workflow.

## Ownership

| Concern | Owner |
|---------|--------|
| Parameter schema, parts, interactions, constraints | `AssetDefinition` |
| Binding and bounds | `resolve_instance` / `compile_foundry_request` |
| Scene placement | `SceneComposition` |
| Game manifest | `waxworks.game_asset/1`, `waxworks.game_scene/1` |
| Meta object types and binding | `waxworks.assets.meta_object` |
| Knob write-ups | The object's docstring and doctests |
| Office look | `waxworks.assets.minimalist_office_look` |
| Scene-objects document | `SceneLook.produce` (`waxworks.scene_objects/1`) |
| Applying a look | Local consumers read `produce()` |
| Curated physical catalog | `WaxworksConfig.get_asset_catalog` |
| Operator entry | `waxworks assets`, recipe `waxworks.parameterized_asset` |

## Requirements

### PFA-01: Parameterized physical definition

A reusable physical object MUST be an asset definition: a dotted id, a
parameter schema, one or more primitive parts, and zero or more
interactions. Part sizes and centers MUST be dimension expressions over
numeric parameters. Lengths MUST be meters.

Textures, shaders, lights, cameras, and worlds are meta objects
(PFA-09). They are not asset definitions and MUST NOT be given dummy
mesh parts just to enter the catalog.

### PFA-02: Defaults

Every parameter MUST have a default so a placement can omit it. A name ending
in `_m` MUST be a number whose unit is `m`. Meta-object parameters follow the
same default and `_m` rules.

### PFA-03: Binding

Instantiation MUST bind an explicit override map onto those defaults. Unknown
parameter names, values outside range, and failed constraints MUST fail
closed. The same definition, overrides, and construction mode MUST yield the
same manifest.

### PFA-04: Construction modes

Construction MUST be one of `primitive_blockout` (one box matching the
bounds) or `parametric_detail` (the authored parts). Blockout MUST retarget
interactions onto that box.

### PFA-05: Scenes

A scene MUST be a list of placements. Each placement names an asset id, a
parameter override map, a location in meters, and an XYZ Euler rotation in
degrees. The asset origin is the ground center. The frame is Z-up and
right-handed. Placement ids inside one scene MUST be unique.

### PFA-06: Game manifest

Instantiation MUST emit schema `waxworks.game_asset/1` for one asset, or
`waxworks.game_scene/1` for a scene. The asset manifest MUST include resolved
parameters, a construct plan (`parts`), axis-aligned bounds, a box collision
in asset-local space, and interactions (`use`, `toggle`, `pickup`, `sit`,
`trigger`, `inspect`). Export MUST declare glTF as the target format, source
up-axis `z`, and target up-axis `y`. `export.bytes` MUST stay null until a
later worker writes mesh bytes. A manifest MUST NOT be treated as a published
blend or glTF file.

### PFA-07: Catalog and entry

Curated definitions and scenes MUST be supplied by
`WaxworksConfig.get_asset_catalog`. Operator commands MUST go through
`waxworks assets` (`list`, `show`, `instantiate`). The generator recipe
`waxworks.parameterized_asset` MUST yield on `external_guidance`, then compile
the manifest from the chosen construction mode. An empty recipe request MAY
default to `waxworks.desk_lamp`. `waxworks assets instantiate` MUST NOT default
to an asset when the operator names none.

### PFA-08: Archive boundary

Definitions, scenes, and ids MUST NOT import or name `Untitled/` N14E
newsroom assets, Anchor characters, or MakeHuman outputs. See
[n14e-newsroom.md](./n14e-newsroom.md). Meta-object ids follow the same
boundary.

### PFA-09: Meta objects

A reusable texture, shader, light, camera, or world MUST be a `Texture`,
`Shader`, `Light`, `Camera`, or `World` from `waxworks.assets.meta_object`.
It MUST bind through `ParameterSpec` and `bind_parameters`, using that
type's parameter helper. Every parameter MUST have a default. A length
MUST be meters and use a `_m` name. Unknown names and out-of-range
values MUST fail closed.

A meta object MUST NOT carry primitive parts, MUST NOT be given dummy
parts so it can enter the asset catalog, and MUST NOT be registered by
string on `WaxworksConfig`. Callers compose the objects in Python.

Ids MUST be dotted and MUST pass the archive guard (PFA-08).

A `SceneLook` MUST have one camera and one world. Shader `surface` MUST
be `principled` or `emission`. Colors MUST be linear RGB from 0 to 1. A
bump above 0 MUST name a texture in that look whose pattern is `noise`.
Light `kind` MUST be `area` or `point`. With `anchor_placement` set,
location and target MUST be offsets from that placement; `produce` MUST
add the placement origin and MUST fail closed when the placement is
missing. Without an anchor, location and target MUST be world meters.
Z is up.

### PFA-10: Write-ups

The parameterization write-up for a meta object, including each curated
instance, MUST be that object's docstring, and the docstring MUST include
doctests that bind it. Doctests MUST be deterministic and MUST NOT import
`bpy`. A requirements page, architecture note, or reference page MUST NOT
replace that write-up. The reference MAY list the document schema and the
closed parameter names.

A module that defines meta objects or a scene look MUST be executed by
`tests/test_scene_objects_doctests.py`.

### PFA-11: Scene-objects document

A scene look MUST expose `produce()`. `produce()` MUST return schema
`waxworks.scene_objects/1`: the physical placements it was given, plus the
bound textures, shaders, lights, camera, and world. Resolved light and
camera `location_m` and `target_m` MUST be world meters. Parameter maps
MUST keep the authored values, including anchor offsets.

Overrides MUST use the groups `textures`, `shaders`, `lights`, `camera`,
and `world`. Texture, shader, and light overrides MUST be keyed by id.
Camera and world overrides MUST be parameter maps. Unknown groups, ids,
and parameter names MUST fail closed. The same objects and overrides
MUST yield the same document.

`waxworks.game_scene/1` MUST remain the game manifest. Look fields MUST
NOT become required on that manifest. `export.bytes` MUST stay null.
Field contract: [scene objects](../reference/scene-objects.md).

### PFA-12: Local renderer contract

A local renderer that applies a look MUST read shaders, lights, the
camera, and the world from the `produce()` document. It MUST NOT keep a
second copy of those knobs. Mesh construction MAY stay in the script.
Render samples, resolution, and view transform MUST stay on the renderer.
They are not meta-object parameters.

The office look is `produce_minimalist_office`. No general scene renderer is implemented yet.

## Acceptance anchors

1. `tests/fixtures/parameterized_assets/` covers binding, constraints, blockout,
   a scene of two lamps, an inline definition, and a rejected archive id.
2. `tests/test_waxworks_smoke.py` drives `waxworks.parameterized_asset` through
   guidance to a manifest for both construction modes.
3. `tests/test_asset_commands.py` runs `waxworks assets list` and `instantiate`.
4. Story: [foundry operator instantiates an asset](./stories/foundry-operator-instantiates-asset.md).
5. `tests/test_scene_objects_doctests.py` runs the doctests in
   `waxworks.assets.meta_object` and `waxworks.assets.minimalist_office_look`.
6. Story: [foundry operator produces a scene look](./stories/foundry-operator-produces-scene-look.md).

## Out of scope

Mesh bytes, rigs, animation, physics beyond the bounds box, image-file
textures, shader graphs beyond the principled and emission surfaces these
objects name, render samples, resolution, view transform, and importing
`main/` or `automata/` blends into the catalog.
