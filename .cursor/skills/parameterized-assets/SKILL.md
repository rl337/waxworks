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

When following a tutorial, reproduce its demonstrated construction and operation
order on fresh geometry. Do not add anatomy, props, primitives or shaping choices
to make an incomplete step seem more finished. Show the corresponding attributed
source screencap with exact timestamp alongside the Waxworks result at each visual
handoff, using comparable views and stating camera/scale differences. Record
demonstrated values, visually estimated values and unresolved settings separately.
If a required operation is missing, implement/qualify it before advancing; an
alternative construction needs the user's instruction. Generic capability demos
must be labelled separately and cannot count as tutorial-following acceptance.
If the user explicitly discards an attempt, remove its scene sources, outputs
and archived copies rather than retain a backup or renamed demo. Preserve the
reusable tools and legitimate reference sources; replace affected held reference
packages cleanly and record actual local withdrawal without invented archive events.
Keep bounded member-video captures in the private reference cache with source
attribution/terms; never place them in the public guide or software distribution.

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

### Author through qualified intentions

For multi-step object/system construction, let the main recipe read like the
modeller's narration. Each intention identifies the feature or behaviour to form,
named target/coordinate frame, reference-derived parameters, protected controls
and the real operation that produces it. Keep dimensions and fitting data outside
that sequence. Use existing functional mesh methods and injected actions first;
introduce a shared operation only when a reusable geometric behaviour is proven.

Retain the actual subordinate edits, input/output identities and support/validity
receipts so a later mismatch can be traced to its first appearance. Compare with
consistent inspection settings before compensating in a later intention. Isolate
clipping or discretization failures in small fixtures; a meaningful verb must not
hide a discontinuous field, inadequate topology or an unimplemented mechanism.
See MESH-37 and the reference-led-visual-improvement workflow. Source-specific
parameters, character specializations and construction guides stay private.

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

Before a visual improvement, apply
[reference-led visual improvement](../reference-led-visual-improvement/SKILL.md)
and SCENE-14. Acquire/inspect direct high-quality evidence and record the
attributed collection entries before changing the visual result. The prediction
and approximation provisions below do not waive this gate.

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

Apply MESH-25's Blender behavioral tie-breaker when equally suitable choices
remain after the user's requirements and existing contracts. Use one declared
Blender version per operation; record material version differences and reasons
for deviations. Qualify the relevant geometry, attribute, selection and modifier
semantics with explicit inputs/settings and appropriate exact/toleranced checks.
Do not infer parity from a tool name or screenshot, migrate delivered defaults
implicitly, or reproduce UI/runtime structure to match behavior. Unknown semantics
remain unknown until checked; no exhaustive audit is needed where no tie exists.

For tutorial-led modelling, follow MESH-10–17 and
[the capability ledger](../../../docs/modelling-tutorial-capabilities.md).
Inspect actual operations in lesson order, map them to reusable typed core tools,
and exercise CLI/API application actions before production integration. Keep
observed, implemented, tested and visually reviewed states separate. A private
actor recipe does not close a generic capability gap. Static primitive transforms
do not imply vertex editing, subdivision cages, geometry union, rig transport or
interactive sculpting. Deferred CSG is permitted under MESH-01/MESH-23; keep its
planned status separate from implemented topology tools.
Use the evaluated Mesh's eager functional methods for discoverability. For bulk
work, capture each shared source once and send explicit instance data through the
injected batch kernel; do not locate Config inside mesh methods. Benchmark total
validation/allocation/encoding as well as arithmetic before adding GPU execution.
Keep backend precision, cancellation, input/output ownership and unavailable
capabilities explicit. Region edits use typed VertexIndices/VertexBox selectors
and explicit evaluated-coordinate pivots on the same Mesh methods. Capture before
resolving selection; preserve unselected coordinates exactly. Saved IDs preserve
array membership, not geometry/identity; boxes are reevaluated on each edit.
Reject partial reflections and collapsed faces, and do not imply collision-free
results. Batch kernels must explicitly declare selected-transform support and
outputs must verify unchanged unselected coordinates. A GPU renderer is not a geometry-transform kernel.

For named-set support (MESH-14), naming is opt-in for creation, edits,
deletion and selection. Omission must not register a set or insert new vertices
into existing sets. A supplied destination accumulates by union; inverted
membership removes affected members by difference. Inversion does not invert
the geometric selection or toggle membership. Missing destinations start empty;
retain explicitly named empty sets. Unknown source names and blank names fail.
Resolve input selections before membership updates; count selected edit targets
even when positions do not change. For topology changes, purge deleted IDs from
all sets and remap survivors before destination updates to affected output IDs.
Never interpret compacted IDs as deleted vertices. Set algebra stays transient
until explicitly named. Return geometry and metadata atomically and preserve the
input. Normalize raw membership arrays only at construction/JSON ingestion;
snapshot capture rejects malformed mutable mapping values. Preserve metadata in
JSON and supported GLB extras; report OBJ omission explicitly. Budget aggregate
input/output memberships and set entries, including empty sets. Deletion drops
incident triangles and remaps surviving memberships without hole repair. Other
topology operations need separate correspondence contracts.

For loop cuts (MESH-15), retain explicit polygon connectivity separately from
triangulated delivery. Never infer quads from rendered triangles. Validate the
whole closed strip and both incident cut faces before allocating shared edge
points. Preserve directed endpoint correspondence; reject unsupported/twisted
topology and nonplanar/nonconvex traversed quads. Append new vertex IDs without
changing old memberships; capture only new IDs under an explicit destination.
Preflight geometry/metadata limits and check cancellation throughout capture,
incidence and traversal. Preserve the triangulation anchor/diagonal on reflection.
Use fresh geometry and matched views linked to the inspected reference entry.

For bisect/symmetry (MESH-16), use a captured explicit plane and single vertex
classification/snap decision. Remap retained sets and purge deleted members;
new cut/mirror IDs never inherit groups. Require closed consistent input for
filled caps and symmetry. Preserve every collinear cap-boundary vertex, validate
opposite cap winding and reject unsupported multiple/hole/ambiguous boundaries.
Symmetry consumes the uncapped half plan, drops plane-only faces and shares seam
indices; validate the closed result. No automatic bilateral groups or name swaps.
State snapping tolerance and participation semantics; distinguish geometric from
metadata idempotence. Preflight topology/metadata, checkpoint planning and return
geometry/sets together. Use attributed references and matched fresh-model views.

Follow `docs/requirements/mesh-object-model.md` (MESH-01–08). Define semantic
MeshObject subclasses with typed constructor parameters and polymorphic mesh()
behavior; use component objects for owned parts. Keep lathe/sweep arithmetic
internal. Do not branch on catalog names, make a class for every fixed-size preset,
or introduce unqualified CSG/boolean results. Distinguish generic parameters, real standards,
and concrete use-site instances. Preserve existing parameter validation and verify
custom dimensions through both previews and exports. Subdivision control topology
must remain distinct from triangulated delivery meshes.

For planned CSG, qualify valid triangle data, canonical solid topology and
operation fidelity separately (MESH-23), plus economical topology and source
paint/constraint/normal fidelity (MESH-24). Check vertex links as well as edges,
inside/outside and cavity orientation, self-intersections, internal interfaces
and retained surface/boundary error; volume is corroboration only. Report valid
components/cavities and explicit empty success. Never hide failures through
fragment deletion, remeshing, smoothing or dummy geometry. Keep render-normal/UV
splits separate from canonical connectivity. Preserve named sets only through
evidenced correspondence, define operand-name collisions explicitly, and name
generated intersections only on request. Declare unsupported attributes.
Select a local kernel through application-action constructor injection; recipes
must not locate Config. Bound and measure evaluation plus independent validation,
including an effective stop boundary for blocking kernels. Use known-outcome
fixtures before the tutorial union, then matched attributed source/result views.
Clean triangles do not establish rigging or deformation quality. Backend/API
selection and implementation remain open; no new CSG methods are implied here.

For MESH-18, keep QuadSphere's cube-grid mapping distinct from UVSphere. State
cube-edge cell divisions, radius units, deterministic logical ordering and
explicit materialization. Preflight full counts/metadata without coordinate
evaluation. Check shared seams, connected closed topology, winding, radius and
valence as well as counts. Reuse the same recipe for eager and deferred paths.
Reference topology counts do not identify the original point placement/radius;
compare native uncut wire layout and silhouette and label remaining uncertainty.
Render the complete canonical mesh through a supported explicitly selected
backend; do not bypass inspection budgets or silently substitute a lower LOD.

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

For MESH-17, prefer `symmetry_modifier` and full-mesh `transform_modifier` when
compatible. Distinguish logical IDs/counts from stored source coordinates; do not
expose lazy mutable vertex arrays or silently materialize during editing. Call
`materialize()` before eager topology/selected edits, and `triangulated()` for
concrete delivery. Keep affine order outside a preceding reflection, bound full
logical expansion before allocation, validate versioned recipes and test source
ownership plus independent repeated materializations. Existing eager methods
retain their contract. Count metadata/validation separately from stored XYZ;
do not claim speed or GPU savings without measurement.

Selected-asset copying remains ASSET-04. For explicit relocation of a complete
production, follow [production management](../production-management/SKILL.md) and
PROD-01–10 instead. Use manifests and stable dependency IDs, inspect a move preview,
and leave Git operations manual. Never treat a successful legacy manifest check
as proof that path-dependent scripts can be relocated.

For downloaded modelling references, follow PROD-09: retain only reference IDs,
permalinks and usage notes in the production manifest. Store media under outer
build/references/<production-id>/ and never commit it, including in private history.
Original authored textures, labels and meshes remain maintained assets.

For MESH-09 choose Rod for an open centreline with elliptical sections,
Shell for a bonded triangle surface with thickness. Work in metres, verify
outward winding and closed edges, and inspect tight bends for intersections.


For MESH-19, leave convex bisect caps unchanged by default. Opt-in star caps must
certify strict edge visibility from the fixed boundary-vertex mean plus exactly
one radial revolution; no centre search, smoothing or permissive fallback. Keep
all seam/winding/resource guards. Nonplanar quads require explicit conversion to
their documented triangle delivery before clipping. Record that topology change,
original shape preservation, cap naming and source-vs-numerical tolerance. Show
the actual tutorial operation in order; never apply bilateral cuts automatically.


For MESH-20–22, inject captured coordinate layouts without changing primitive
connectivity implicitly. Primitive selection remains MeshObject polymorphism.
A ring-profile UVSphere control mesh shares its analytical profile and exact old
delivery, with planar quad bands and welded triangle pole fans. A sideways
transverse cut can use strict planar/convex defaults. Do not call this evaluated
subdivision or all-quad topology; actual subdivision/crease semantics are separate.

For MESH-24, qualify minimality within surface/field/feature tolerances rather
than claiming a globally minimum triangulation. Remove no protected curvature,
crease, landmark or paint seam merely to lower counts. Require nonredundant
conforming interfaces and declared simplification. Preserve source provenance
and each field's interpolation semantics; categorical values/hard seams do not
average. Test the blue-sphere/red-box example for unintended purple faces and
normal interpolation. Distinguish canonical geometric welds from face-corner
attributes/render-only splits. Declare ownership for generated/cut surfaces and
report unsupported/conflicting constraints. None of this establishes implemented
vertex painting, CSG attribute transport or rigging acceptance.


### Preferred sparse subdivision primitives (MESH-26)

For explicit raw-cage qualification use SubdivisionBox, SubdivisionSphere or
SubdivisionCylinder and subdivision_modifier(levels=...). Preferred new authoring
uses the shape-intent namespace below (MESH-27). Inspect the control
cage before evaluating. Use AssetActions.subdivision_primitive,
evaluate_subdivision and export_subdivision (or assets primitive) through Config.
Keep stored cage, canonical evaluated and normal-split delivery counts distinct.
Never silently migrate UVSphere/Cylinder/QuadSphere recipes or production inputs.

Current evaluation is finite CPU Catmull–Clark, closed oriented manifold plain
triangle/quads only, levels0..6. Explicit infinite creases are edge metadata,
separate from vertex sets. Canonical materialize returns PolygonMesh geometry;
use result.subdivision_modifier for crease-preserving continuation, or pass
result.sharp_edges explicitly when refining materialized geometry.
Existing logical IDs/sets survive movement; generated vertices have no automatic
membership. Explicit names union generated IDs, remove subtracts them. Validate
unsupported metadata, cancellation, deadlines, intermediate/output topology and
normal-split membership budgets. Review exported normals as well as closure.

Box dimensions are exact with all edges sharp. Sphere and cylinder radius fields
are CONTROL-cage radii, not an analytic/evaluated-radius promise; show shrinkage
and actual4/6/8ring behavior. The sphere is a rounded cube-like form. Finite caps
are planar triangle fans with infinite-sharp rims. No GPU, limit normals/sampling,
adaptive refinement, face-varying paint or CSG cleanup is implemented here.


### Shape intent and coordinate domains (MESH-27)

Use `waxworks.models.primitives.Sphere(radius_m)`, `Cylinder(radius_m,height_m)`
and `Box(size_m)` for new subdivision authoring. Their parameters describe the
intended primitive; derive cage dimensions internally using the qualified unit
profile. Raw SubdivisionSphere/Cylinder remain explicit cage compatibility APIs.
The CLI `assets primitive --shape sphere|cylinder --radius-m ...` uses nominal
radius; `--cage-radius-m` is mutually exclusive and selects the old raw path.
Curved intent primitives default to finitelevel3, box/raw cages to2. Never run
an optimizer in a constructor or quietly project evaluated geometry to a sphere.

Keep object-local/world coordinate frames separate from cage/evaluated/delivery
point domains. They may share a basis while having different bounds and IDs.
Align intended primitives and check actual evaluated contacts/overlap; never use
a larger cage's extent as the effective surface. Tutorial CSG must receive the
evaluated cut surfaces in the common world frame, not the authoring cages.
Record operation order and domain at each boundary. Re-create named selections
explicitly in the chosen domain and verify export remapping. Report finite-level
surface/contour error and source annotation uncertainty separately. Different
levels are approximations of the same cage, not independently refitted objects.


For consecutive tutorial plane cuts (primitive-blockout criteria31–35), inspect the
settled operation on the correct selected object before changing geometry; later
sphere cuts are separate from the jaw back cut. Reconstruct and pin the parent's
canonical geometry as well as recipe/source hashes. Apply the cut to evaluated
surfaces, preserve the parent edition, and keep fixed planes/placements explicit.
Recompute crease rims by cap-face incidence after clipping: survivor-only edge
maps miss truncated edges. Explicitly complete old cap memberships for new
intersections and name the new cap. Shared cap-edge memberships are legitimate.
Validate retained surface cycles, new intersections versus interior fill points,
normal fans at cap corners, closure/volume and actual GLB data. Show actual
before/after lesson frames; supplementary cap views are not source-camera matches.

For the sphere-bottom continuation, distinguish a transient wrong-side preview
from the settled retained upper sphere. Freeze parent planes and object placement.
Check whether old/new caps actually intersect before requiring shared corners;
disjoint caps must preserve the old cap surface exactly. Fit plane height only,
reserve the visible horizontal endpoint for validation, and keep later profile
cuts separate. Record the estimated plane and annotation uncertainty explicitly.

For tutorial profile bisects, identify the selected object and the settled single
cut before a selection/view change. Record the source view basis explicitly:
Bottom Orthographic uses +X screen-right and +Y screen-down, unlike side view.
Freeze scale/placement and infer the plane from the visible line, with unfitted
intersection endpoints as a bounded comparison. Complete clipped old cap sets
and crease rims from incidence. Do not add an opposite/mirrored cut unless the
lesson actually demonstrates it in the selected sequence.

When the lesson cuts the sphere after the jaw, measure the sphere's own settled
line. Nearby cuts need not be coplanar: never snap independent object surfaces
or copy the jaw plane without source evidence. Check old-cap intersections on
actual evaluated geometry, explicitly complete clipped memberships, and require
exact preservation of disjoint old caps. Freeze the fit before endpoint tests;
keep raster sampling precision distinct from source parameter accuracy.

For a whole-course follow-along, inventory the actual selected course and retain
per-lesson reviewed/implemented/verified/open states in the private production.
Continue through authorized steps without repeated per-cut approval requests.
Qualify missing generic tools separately; never label metadata discovery or a
capability fixture as a completed lesson. Keep course characters separate from
production actors. For Symmetrize, verify the corrected source direction and
explicit logical/allocated boundaries. Bilateral-purpose set completion is an
explicit authored recipe operation, never automatic mirror inheritance.

### Reusable humanoid knowledge

For the native binary CSG union, use captured UnionOperands and MeshUnion through
AssetActions.union_meshes. The user's direct request and native-union ADR resolve
the previous Efficio-only ownership for this operation. Preserve names when
unambiguous; collisions require an explicit namespace decision. Preserve actual
corner-normal shading with CornerNormalMesh, never by silently unwrapping a plain
Mesh. Generated intersection IDs join a group only under an explicit capture.
Keep source-face partitions, qualified surface geometry, sampled normal-field
error and economical cleanup as separate claims. Do not call the result a sparse
cage, remeshed surface or rig. Missing dependencies and unsupported fields fail
explicitly; no network/download belongs in evaluation or offline validation.

When an evaluated cut surface lacks a qualified quad strip, do not infer quads
from delivery triangles or broaden loop_cut silently. Use the explicit retained
surface plane split when its geometry matches the shaping intent; label the
different topology. For a sparse-cage edit propagated through a dense surface,
author correspondence explicitly and submit captured metric vectors through
displace_mesh. Preserve a failed material-point comparison separately from
regional geometric surface evidence; geometric agreement does not qualify UV,
paint or rig binding transport. Keep source pivot estimates and sampled bounds
explicit. See MESH-28–29 and the retained-support-boundary ADR.

When studying or building a humanoid, maintain the humanoid-building guide in the private production repository,
alongside its evidence. For the course study, resolve
`ProjectActions.source("stylized-character-workflow", "notes/humanoid-building.md")`.
Do not copy this private guide into the main repository or public site.
Explain shape intent, coordinate and index domains, named-region lineage,
continuity and deformation purposes in Waxworks terminology. Put source-editor
commands/shortcuts in attributed course reference notes. Update known capability
limits and actual examples as stages pass; do not present planned sculpting,
anatomy, rigging or retopology as implemented. Keep the guide useful to future
agents independently of the particular course or character.


For MESH-35 normal work, retain authored polygon/corner ownership until normal
calculation. Choose explicit smooth/flat faces and shading sharp-edge fans;
subdivision creases and geometric crease brushes are separate. Capture a deferred
policy and evaluate via the injected shared action with bounded outputs. Preserve
canonical IDs/sets and report delivery correspondence. Test finite subdivided
polygons without relabeling an evaluated CSG/sculpt surface as a sparse cage.
Keep legacy defaults stable; tutorial display-state agreement needs visual evidence.


For MESH-38 sampled sculpt intentions, freeze explicit typed dabs, protection and
budgets before running a head trial. Qualify tilted/uneven planar, angular-support,
ordering and later-failure fixtures first. Recompute support and local Scrape plane
on each dab's current mesh; retain receipts and independent final static/visual
checks. Protection stops movement but not plane sampling. Keep native smoothing,
centroid sampling and fixed topology distinct from source brush parity. If inherited
elements block the trial, diagnose topology rather than weakening the guard.


For scheduled Laplacian Smooth, select SmoothResponse explicitly; do not retune or
replace legacy Jacobi silently. Use one spatial dab without normal filtering and
record the automatic strength schedule, current-position influence, participant
union and any cap/guard intervention. Qualify both measured response and form.
Preserve cold measurement anomalies and actual reference context; a warm numeric
match does not qualify historical brushes or whole-head acceptance. Keep frozen
endpoint contact experiments separate and never infer swept-path safety.


For an ascending groove or similar feature, define its extent, banks, depth
direction and endpoint fades before brushing. CreaseBrush uses an explicit native
surface-attached centre and outward normal; keep source landmarks distinct from
that attachment. Test the full overlapping path and pass count on small regular
and uneven rounded surfaces, including nonzero pinch forwarding. Measure actual
width/depth rather than equating brush radius with FWHM or treating overlap
predictions as achieved shape. Keep broad mass shaping separate from valley
formation; a final Crease pass cannot replace missing earlier Elastic Hook work.


For an observed custom Hook, inspect the actual brush type/settings instead of
inferring an elastic model from its name. HookStroke performs one explicit
incremental falloff update; callers own centre integration, current-state order
and symmetry. Keep source custom curve data private with attribution. Qualify
neutral/contraction/expansion, zero drag, sampling convergence and safeguard
receipts before a head replay. Numeric agreement does not recover a cursor path.
