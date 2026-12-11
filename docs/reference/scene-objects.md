# Scene objects

`SceneLook.produce` returns schema `waxworks.scene_objects/1`. This page is
the document contract. What each knob means on a particular object is that
object's docstring (PFA-10). Requirements:
[parameterized assets](../requirements/parameterized-assets.md).

The game manifest stays [waxworks.game_scene/1](./game-asset-manifest.md).
Look fields are not required there. `export.bytes` stays null.

## Document

| Field | Meaning |
|-------|---------|
| `schema` | `waxworks.scene_objects/1` |
| `look_id`, `label`, `summary` | The look that produced the document |
| `scene_id` | Physical scene the placements came from |
| `placements` | Placements passed into `produce`, unchanged |
| `textures` | Bound textures |
| `shaders` | Bound shaders |
| `lights` | Bound lights, with world `location_m` and `target_m` |
| `camera` | The one camera, with world `location_m` and `target_m` |
| `world` | The one world |

A texture carries `texture_id`, `label`, `summary`, `parameters`.

A shader carries `shader_id`, `material_name`, `label`, `summary`,
`texture_id` (empty when unused), `parameters`. `material_name` is the
name a realizer assigns the surface.

A light carries `light_id`, `object_name`, `label`, `summary`,
`anchor_placement` (or null), `parameters`, `location_m`, `target_m`.
`parameters` keep the authored location and target. With an anchor those
authored values are offsets; `location_m` and `target_m` are world meters.

A camera carries `camera_id`, `object_name`, `label`, `summary`,
`parameters`, `location_m`, `target_m`.

A world carries `world_id`, `object_name`, `label`, `summary`,
`parameters`.

`object_name` and `material_name` are lowercase identifiers.

## Closed parameters

| Type | Helper | Names |
|------|--------|-------|
| Texture | `texture_parameters` | `pattern` (`noise` or `wave`), `scale`, `detail`, `noise_roughness`, `distortion` |
| Shader | `shader_parameters` | `base_r`, `base_g`, `base_b`, `roughness`, `metallic`, `transmission`, `ior`, `emission_strength`, `bump`, `surface` (`principled` or `emission`) |
| Light | `light_parameters` | `kind` (`area` or `point`), `energy`, `color_r`, `color_g`, `color_b`, `size_m`, `location_x_m`, `location_y_m`, `location_z_m`, `target_x_m`, `target_y_m`, `target_z_m` |
| Camera | `camera_parameters` | `lens_mm`, `sensor_width_mm`, `clip_end_m`, `location_x_m`, `location_y_m`, `location_z_m`, `target_x_m`, `target_y_m`, `target_z_m` |
| World | `world_parameters` | `color_r`, `color_g`, `color_b`, `strength`, `exposure` |

Colors are linear, from 0 to 1. Lengths are meters. Z is up.

## Overrides

`produce(scene, overrides)` accepts these groups:

| Group | Shape |
|-------|--------|
| `textures`, `shaders`, `lights` | Map of id to a parameter map |
| `camera`, `world` | A parameter map |

Unknown groups, unknown ids, and unknown parameter names fail closed.

## Office

`produce_minimalist_office` in `waxworks.assets.minimalist_office_look`
compiles `waxworks.minimalist_office` and binds the office look. Each
office object documents its own knobs. Local consumers read that document;
a general scene renderer is not yet implemented.
