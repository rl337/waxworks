---
name: parameterized-assets
description: >-
  Plan Pass 0, repeat targeted reference research and review acceptance across
  three passes. Apply findings to meshes, motion,
  materials and macro detail, and review the results. Create parameterized assets and reusable meta objects (textures, shaders,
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

For each new creative production, first follow
[production management](../production-management/SKILL.md) and PROD-08: initialize
with `waxworks projects init`, validate the scaffold, and default to private unless
the user explicitly requests public sources. Continue registered projects in place.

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

## Pass 0 — whole production review

Before a multi-object revision, inventory the actual shot across time. Include
variants, background instances, detached parts, painted substitutes, effects
and shared materials. Compare existing references, code and representative
frames. Label unseen states. Choose the strongest documented object as the
minimum review standard and record its remaining weaknesses.

Give each object three checkboxes for the passes below, each with a concrete
comparison. Record dependencies, who must be retested after shared changes,
and which views justify the expense. Work across the cast one pass at a time.
At each boundary, resolve conflicts and reopen affected checks before moving
on. Equal review depth allows different geometry and sampling budgets.

## Three reference passes

Follow [SCENE-09 through SCENE-13](../../../docs/requirements/reference-scene-workflow.md#iterative-reference-research).
Complete one pass across the inventory before advancing. Start a
revision at the first pass affected by the change. Reuse sound earlier evidence
and reopen it if a closer view contradicts the model. Research the whole object
at each scale, including hidden supports, undersides, attachments and changes
with age or use. Only build the detail justified by the intended views.

Inspect the actual images, diagrams, measurements or footage. Match the
species, product variant, life stage and conditions. Compare multiple views
to distinguish perspective, lighting and individual variation from structure.
Use a related subject only for a named analogy and record what cannot transfer.

In the existing asset or production notes, keep a row per modelling decision.
Link to stable reference IDs and record the date, view or timestamp, units
and uncertainty. Separate measurements, visual observations, estimates and
unknowns. Follow [production management](../production-management/SKILL.md)
for manifest fields and media storage. Keep review results in the notes.

| Pass and source | Observation | Model decision | Review and remaining gap |
| --- | --- | --- | --- |
| Shape, side view | Stalk bends under load | Anchor the base and bend the supporting path | Compare tip travel and recovery. Stiffness estimated |
| Detail, measured views | Stalk narrows towards tip | Drive radius along the path from base and tip dimensions | Check thin and thick variants for gaps |
| Macro, close views | Hairs confined to one region | Bind a density mask to that surface | Check backlight and a focus sweep. Density estimated |

These rows illustrate the method. Replace them with evidence for the actual
object. A collected link alone leaves the modelling decision open.

### Iteration checklist for every pass

Use pass.iteration numbering. For example, 1.2 is the second shape and
behaviour review. For a first iteration take all applicable rows. For a
retry take the unresolved rows plus any previously accepted dependencies
affected by the changes. Group questions that share a physical cause.

For film production, first identify the actual shot and visible contribution
that motivate a retry. Carry extra angles and finer-than-delivery studies as
asset research. Keep them out of the film decision unless a direct or indirect
effect survives framing, focus, motion and delivery sampling. Record unknown
coverage separately from an observed defect. See the film acceptance section
of the reference scene workflow.

1. **Search again.** Write the discrepancy as a question. Seek a different
   view, measurement, study or sequence that can distinguish explanations.
   Log the date, search terms, source IDs, relevant figure or timestamp,
   observed property, units, limits of transfer and unsuccessful searches.
2. **Predict.** Before rendering, state what would confirm or contradict the
   proposed explanation. Record the uncertainty when evidence is indirect.
3. **Apply.** Map each finding to the model, controls, motion, material,
   lighting or renderer. Record the change or why the current version fits.
4. **Render and compare.** Use the [iteration review](../production-rendering/SKILL.md#research-iteration-review).
   Look for the specified failure as well as improvement. Preserve the
   original prediction and record any revision separately.
5. **Regress.** Trace each shared change to its consumers. Recheck the
   original failure and affected accepted rows. Carry improved tests back
   to earlier objects. Reopen dependent decisions from the earliest failure.
6. **Decide.** Record accepted, accepted approximation, open or excluded
   with evidence and scope. Mark blockers open. If progress stalls, change
   the hypothesis, measurement or modelling approach. Reconcile the
   [production checklist](../production-management/SKILL.md#research-pass-tracking)
   before advancing.

Keep one dated entry per object and iteration. A compact format follows.

| Object and pass.iteration | Question and evidence | Prediction and failure | Change and comparison | Dependencies retested | Decision and next action |
| --- | --- | --- | --- | --- | --- |
| Example stem, 1.2 | Side footage shows delayed recovery | Base stays planted, fail on sliding | Revised pivot, compare loaded and released views | Leaf attachment passed, visitor grip pending | Open until grip review |

### Pass 1 — General shape and behaviour

Find overall proportions, silhouettes from several angles, contact points,
resting poses and the sequence of movement or growth. Use motion references
for timing, loads and recovery. Identify rigid parts and deforming regions.
Build a simple mesh and movement study. Compare silhouettes at matched scale
and camera angle, then compare key poses and transitions in motion. Correct
the proportions and behaviour before refining surfaces.

### Pass 2 — Details and parameterisation

Research individual parts, joints, seams, thicknesses, surface boundaries
and how they vary together across real examples. Translate those observations
into mesh topology, attachments, material regions and controls. Give each
control a unit where applicable, a default, useful bounds and dependencies.
Keep fixed relationships derived. Mark artistic choices and inferred ranges.

Review the default and meaningful extremes from several angles and through
motion. Check contact, clearance, deformation, texture attachment and scale.
For interacting parts, keep directional shadows out of pigment, bump and
roughness maps. Identify the receiving surfaces and include the opposing
light and caster-removal checks in the production rendering review.
If a parameter breaks a joint, fix the relationship before adding detail.

### Pass 3 — Macro detailing

Before authoring macro detail, make a fresh, focused reference search for
each object. Survey all its regions, including smooth areas where adding
texture would be wrong. Compare close photographs and microscopy with scale
information. Check wet and dry states, grazing light and backlight where
relevant. Distinguish visible relief from pigmentation and illumination.
Keep unsupported features at the previous authored level.

Estimate each feature's physical size and projected footprint in the intended
shot. Use geometry for resolved silhouettes, contacts and fibres, bump or
normal maps for shallow relief, and roughness or colour variation for finer
structure. Evaluate transmission, subsurface scattering, specular response
and caustics where the material warrants them. Record approximations.

Keep macro optional per feature. Use final output pixels, axial depth, focus
distance and aperture. Supersampling and a large blurred silhouette alone
must never trigger macro. Fall back to the nearest lower authored level, or
the lowest available. Record a skip when the shot cannot resolve the feature.
Use [production rendering](../production-rendering/SKILL.md) to compare
quality and cost before enabling it in delivery.

For every object, complete the [per-object macro review checklist](../production-rendering/SKILL.md#per-object-macro-review-checklist).
Write predictions before the first render wherever references are missing.
Reassess the shared rendering infrastructure each time, then compare native
high-resolution, high-detail renders against the evidence.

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

## Public gallery

Follow `docs/requirements/object-gallery.md` (GAL-01–05). Every public object must
appear in the Pages gallery with a preview, source and truthful status. Add coverage
when introducing file-based assets beyond the catalog. For rigged assets include
animated GIF demonstrations of the real controls/deformations, a static alternative,
and motion labels; verify frame content and perform visual review. Never scan
private assets to populate the gallery.

## Mesh object hierarchy

Follow `docs/requirements/mesh-object-model.md` (MESH-01–08). Define semantic
MeshObject subclasses with typed constructor parameters and polymorphic mesh()
behavior; use component objects for owned parts. Keep lathe/sweep arithmetic
internal. Do not branch on catalog names, make a class for every fixed-size preset,
or introduce CSG/boolean solids. Distinguish generic parameters, real standards,
and concrete use-site instances. Preserve existing parameter validation and verify
custom dimensions through both previews and exports. Subdivision control topology
must remain distinct from triangulated delivery meshes.

## Portable materials and swatches

Follow PACK-10–11: use glTF metallic/roughness properties, bake procedural detail
into portable linear maps, and share pixels/UVs between preview and export.
Check PNG channels, UV coverage and geometric preservation after vertex splits.
Add every public container material to the generated materials gallery with
source, GLB, texture, attribution and labelled no-WebGL fallback. Record chart
seams and unsupported normal/transmission effects; don't claim importer parity
from decoded-buffer checks.

## Reference-led production scenes

Follow `docs/requirements/reference-scene-workflow.md` (SCENE-01–08). Start each
production object with a dated, specific product and dimension/estimate ledger.
Carry it through explicit mesh, original material/texture, functional rigid rig,
scene placement and separate visual review. Link a lamp emitter to its shade and
switch; show drawer motion and hollow glass topology with observable evidence.
Keep personal scene sources under local-assets and run outputs under build.
Scene 001 is `scenes/001_tasklight/SCENE_BRIEF.md`; do not mark its optical final
complete using WebGL or constant-surface reference images. Preserve the remaining
refraction/absorption/caustics gates and do not promote sources automatically.

## Scene and masthead editions

Apply ASSET-07–08 in `docs/requirements/asset-workspaces.md`. Preserve a scene
edition with exact revisions, score/timeline and synthesis provenance; distinguish
archival version labels from the generator version. Keep generated movies in build
output by default. For masthead contributions, retain the old image, pin the new
asset/placement/look/renderer, and verify hashes and dependencies of reused bakes.
Review the result at website size with the logo overlay. Do not treat an existing
build file as a reproducible source or publish as a side effect of rendering.
Use [production rendering](../production-rendering/SKILL.md) for film execution,
performance evidence and soundtrack delivery.

## Whole-production source moves

Selected-asset copying remains ASSET-04. For explicit relocation of a complete
production, follow [production management](../production-management/SKILL.md) and
PROD-01–10 instead. Use manifests and stable dependency IDs, inspect a move preview,
and leave Git operations manual. Never treat a successful legacy manifest check
as proof that path-dependent scripts can be relocated.

For downloaded modelling references, follow PROD-09: retain only reference IDs,
permalinks and usage notes in the production manifest. Store media under outer
build/references/<production-id>/ and never commit it, including in private history.
Original authored textures, labels and meshes remain maintained assets.

## Production library integration

Use docs/production-asset-library-handoff.md with PACK-12 through PACK-17
and GAL-06 through GAL-08. Resolve current projects by ID. Verify actual
production variants before declaring membership. Keep interactive inspection
separate from accepted exports. Never infer release readiness from structural
ZIP validation or publish during a gallery build.

For GAL-09, annotate public catalog families with exhibit. Describe optional
study parameters using Annotated fields and Control metadata. Preserve the
authored export independently. Verify pydoc, packed recipes and gallery pages
together. Do not scan or import private projects for documentation.

For GAL-10 declare surface compatibility with Exhibit.applies_to model classes.
Keep each public decal tied to its production source. Distinguish drafts from
rendered artwork and verify both gallery links and incompatible exclusions.

For GAL-11 sample the production Plant at declared ages, preserve seed and units,
and inspect the native full and close views before accepting a new stage.

For GAL-12 declare typed views and productions/collections on Exhibit. Keep
pack membership independent. Test availability, named builds and excluded assets.

## Required object annotations · GAL-13 and PACK-18

Before modelling for a new production, run
`git grep -n -A4 'incomplete=' -- src/waxworks productions` and check for
existing objects that could meet the shot's needs with a small extension.
Use Exhibit.incomplete for a working object with a known reuse limitation.
Name the limitation and the shot or capability that would justify addressing it.
Keep the note on the narrowest applicable class. Clear it when covered by a
regression test. Missing notes imply no assessment. Broken behaviour still
needs a failing test and a fix. Notes never waive checks or control publication.

- Every object must declare or deliberately inherit Exhibit. Place it above
  dataclass. Use gallery=False for internal parts, including reusable components
  which have no standalone presentation. Never infer permission to publish.
- Declare productions, collections and direct packs where appropriate. Pack
  filters follow membership automatically. Use applies_to for compatibility.
- Mark every owned model or resource field with Annotated[T, Dependency("role")].
  Wrap the whole optional or ordered sequence. Follow actual configured values,
  including shared and nested parts. Mark the root and each object seen by
  identity before following edges. Skip repeats and continue with siblings. Never convert every compatible choice into
  a requirement. Keep scalar controls, computed geometry and runtime caches out.
- For adjustable studies declare Control samples, units, temporal semantics and
  defaults. Declare views, framing, availability and renderer on the family.
- Document the contract with a pydoc example and extend the public inventory
  checks. Verify a positive binding and a compatible but absent alternative.


For GAL-03–08, verify each public placement against the production source.
Declare gallery membership, actual dependencies and compatible alternatives
separately. Test reverse links, static poses and opt-in loops. Only released
works get a positive gallery_release_order. Verify intersecting filters and
twelve-card pages, including a selection without optional artwork.


Declare interchangeable production finishes with Exhibit.finish_roles.
Keep optional previews out of dependency closure, test both view and pose
retention, and label procedural texture channels with physical dimensions.


For PACK-12–18, preserve independent edition history and regenerate both
sides. Never publish offline previews. Review scene data, decals, licence
closure and report digest before explicit publication. Never infer approval
from a clean run. Treat incomplete drafts or missing archives as recovery.
