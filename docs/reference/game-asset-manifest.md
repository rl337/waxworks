# Game asset manifest

Compiled by `compile_foundry_request` and by `waxworks assets instantiate`.
Schemas: `waxworks.game_asset/1` (one instance) and `waxworks.game_scene/1`
(placements of instances).

Lengths are meters. The source frame is Z-up, right-handed, origin at the
ground center of the asset. `size_m` is the full extent of a primitive
(diameter for cylinders, cones, and spheres). `center_m` is the part center.
Rotation on a placement is XYZ Euler degrees.

`export.bytes` is null. `export.geometry` is `construct_plan`. The target
exchange format is glTF (`export.format` = `glb`, `target_up_axis` = `y`).

## `waxworks.game_asset/1`

| Field | Meaning |
|-------|---------|
| `asset_id`, `label`, `summary` | Authored identity |
| `construction` | `parametric_detail` or `primitive_blockout` |
| `parameters` | Bound knobs, defaults filled in |
| `parts` | Construct plan: `part_id`, `primitive`, `size_m`, `center_m`, `material_role` |
| `bounds_m` | Axis-aligned union, `min` and `max` |
| `collision` | Box in `asset_local` space, same extents as the bounds |
| `interactions` | `interaction_id`, `kind`, `part_id`, `prompt`, `state_parameter`, `state_value` |
| `export` | Format and axis declaration. No mesh bytes |

Interaction kinds: `use`, `toggle`, `pickup`, `sit`, `trigger`, `inspect`.
Primitives: `box`, `cylinder`, `uv_sphere`, `cone`.

## `waxworks.game_scene/1`

| Field | Meaning |
|-------|---------|
| `scene_id`, `label`, `summary` | Scene identity |
| `construction` | Applied to every placement |
| `up_axis`, `handedness` | `z`, `right` |
| `placements` | `placement_id`, `location_m`, `rotation_deg`, and an `asset` manifest |

Shipped examples: asset `waxworks.desk_lamp`, asset `waxworks.crate`, scene
`waxworks.lamp_pair`, scene `waxworks.minimalist_office`.

## Scene objects

Textures, shaders, lights, cameras, and worlds are not fields of
`waxworks.game_scene/1`. `SceneLook.produce` emits
[`waxworks.scene_objects/1`](./scene-objects.md). Knob write-ups stay in
the object docstrings.
