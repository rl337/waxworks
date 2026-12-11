---
name: parameterized-assets
description: >-
  Create parameterized assets and reusable meta objects (textures, shaders,
  lights, cameras, worlds), instantiate them into scenes, and emit
  interactive game manifests. Use when adding an asset definition, a scene,
  a placement, a collision or interaction, a texture, shader, light, camera,
  or other meta object, waxworks assets, or the waxworks.parameterized_asset recipe.
---

# Parameterized assets

Requirements: `docs/requirements/parameterized-assets.md` (PFA-01–PFA-12).
Game manifest: `docs/reference/game-asset-manifest.md`.
Look document: `docs/reference/scene-objects.md`.

## When to apply

- Adding or changing a catalog asset, scene, parameter, part, or interaction
- Adding a texture, shader, light, camera, world, or other reusable meta object
- Binding parameters, placing instances, or writing a game manifest
- Wiring `waxworks assets`, `waxworks.parameterized_asset`, or a local renderer

## Source ownership

Follow `docs/requirements/asset-workspaces.md` (ASSET-01–06). Default personal
assets to `local-assets/`, with its independent local Git history; generated
outputs go to outer `build/`. Keep credentials in outer `.env/`. Shared definitions
and fixtures are deliberate selections: copy reviewed sources and provenance to
`assets/`, `examples/`, or `tests/fixtures/`, preserving private originals. Never
force-add the local workspace, add a GitHub remote, or relocate existing `projects/`
work implicitly. Tests must not depend on private sources. Use matching `meshes/`, `shaders/`,
`textures/`, `decals/` and `bundles/` directories for shared/private assets;
reference common components explicitly instead of duplicating them.

## Physical assets

1. Add the definition on `WaxworksConfig.get_asset_catalog` (or an inline
   definition the caller passes). Do not add a string registry.
2. Give every parameter a default. Lengths are meters and use a `_m` name.
3. Size parts with dimension expressions (`+ - * /`, names, parentheses).
4. Attach interactions to real parts. State parameters are boolean or choice.
5. Put instances in a scene as placements (location in meters, Z up, Euler
   degrees). Collision stays asset-local.
6. Keep `export.bytes` null. The manifest is a construct plan.
7. Reject Untitled/N14E ids. Do not copy those blends into the catalog.
8. Cover the change with a fixture under
   `tests/fixtures/parameterized_assets/` and run `./run_checks.sh`.

## Meta objects (PFA-09–PFA-12)

1. Add a `Texture`, `Shader`, `Light`, `Camera`, or `World` with that type's
   parameter helper. Do not subclass `AssetDefinition`. Do not invent dummy
   parts. Do not register material or light names on `WaxworksConfig`.
2. Write the parameterization in the object's docstring: what it is, what
   each knob does, and the authored default. Lock a distinctive default
   with a doctest. Doctests stay deterministic and do not import `bpy`.
   Do not paste that essay into `docs/`.
3. Compose a `SceneLook`: one camera, one world. A bump above 0 names a
   `noise` texture in the look. An anchored light stores offsets and a
   placement id. Colors are linear, 0 to 1. Z is up.
4. Expose `produce()`. It returns `waxworks.scene_objects/1`. Overrides use
   `textures`, `shaders`, `lights` (id to parameters), `camera`, and
   `world` (parameter maps). Unknown names fail closed. Do not add required
   look fields to `waxworks.game_scene/1`.
5. A local renderer reads shaders, lights, the camera, and the world from
   that document. Mesh building stays in the script. Samples, resolution,
   and view transform stay in the script.
6. Register the module in `tests/test_scene_objects_doctests.py` and run
   `./run_checks.sh`.

## Do not

- Give a light, camera, shader, texture, or world a mesh part so it can
  enter the asset catalog.
- Keep a second copy of those knobs in a renderer.
- Add a JSON fixture per shader or light. The doctest is the check.
- Replace a docstring with a markdown write-up of the same knobs.

## Operator entry

```bash
waxworks assets list
waxworks assets show --asset-id waxworks.desk_lamp
waxworks assets instantiate --asset-id waxworks.desk_lamp --param lit=true
waxworks assets instantiate --scene-id waxworks.lamp_pair
python -m pydoc waxworks.assets.minimalist_office_look
```

Construction is `parametric_detail` or `primitive_blockout`. The generator
recipe asks for that choice, then compiles the manifest.

## Licensing on asset creation and distribution

Follow `docs/requirements/licensing.md` (LIC-01–04): software is MIT; original
project creative assets use CC BY 4.0. Include author, source, license link and
modifications with shared assets; retain component notices in bundles. Keep
third-party terms intact and block promotion when rights are unknown. A license
choice never authorizes publishing private sources.

## Asset-pack delivery

Follow `docs/requirements/asset-packs.md` (PACK-01–07). Use GLB as the primary
format and explicitly opt into OBJ. Build only curated public sources, preserve
material/geometry semantics and attribution, and report unsupported shading.
Run `tests/test_asset_pack.py` plus the full gate; distinguish decoded-buffer
checks from Khronos validation and importer visual review. Never silently bake
or approximate a missing feature, and never publish as a side effect of building.

Asset releases use manual `workflow_dispatch` only (PACK-08–09). Default to an
artifact-only build; publishing requires the operator's explicit publish selection.
Do not introduce push/tag-triggered object publication. Test packs are not releases.
