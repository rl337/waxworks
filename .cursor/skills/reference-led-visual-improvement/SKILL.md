---
name: reference-led-visual-improvement
description: Enforce direct, high-quality internet reference and attributed library entries before visual improvements to Waxworks objects, body regions, materials, lighting, deformation, motion or systems. Use for visual refinement and evidence review.
---

# Waxworks visual-improvement gate

Apply [SCENE-14](../../../docs/requirements/reference-scene-workflow.md#direct-reference-gate)
before changing an object's or system's visual result. The installed
`reference-led-visual-improvement` Codex skill supplies the reusable acquisition,
entry and comparison workflow; this file records the Waxworks-specific rules.

1. Name the exact feature/behaviour, intended view and evidence needed. Inspect
   direct internet imagery or footage at the relevant scale before changing it.
   Reuse adequate entries for unchanged claims; retain SCENE-11's per-pass/retry
   research and ANAT-02's independent-source requirements where applicable.
2. Record selected images/figures and necessary short excerpts as individually
   identifiable, attributed reference-library entries. Include original source,
   creator/terms, exact locator, actual inspected resolution/sequence, supported
   claim, limits and our original curation/analysis. Mirrors share a source ID.
3. Text/diagrams may explain mechanisms; they do not validate an unobserved skin
   fold or motion. A thumbnail, generated render or title alone is not evidence.
   Missing adequate reference leaves that visual change open. Predictions and
   engineering labels do not bypass the gate.
4. Locate the designated collection before saving to it. For Remnant use
   **Waxworks Remnant reference collection** and
   `local-assets/productions/remnant/notes/reference-library.md`. A logical name
   is not proof of an existing authoritative archive. Reuse the existing shared
   filer client and canonical `third-party-reference/1` package format. Keep
   prepare, local stage, register, checkout and reported-use receipts distinct.
   Do not introduce another registry or migrate the IK repository implicitly.
5. Follow PROD-09–12: maintained attribution/analysis in source records;
   downloaded media only in authorised outer `build/references/<production-id>/`
   acquisition caches, never either source repository. Immutable library stages
   and checkouts under `build/references/<package>/<revision>/` are dependency-held
   per the library protocol, unlike disposable renders; preserve their holds.
   Library attachments retain actual third-party terms. No implicit download or
   archive action during offline validation. Record an unavailable filer as
   pending, not a successful archive or a safely recoverable remote copy.
6. Link the entry IDs to the proposed change; retain a control and compare matched
   before/after views and motion against the inspected reference. Record evidence
   adequacy separately from numerical tests and visual acceptance. Preserve
   historical studies without retroactive reference-backed claims.

For tutorial follow-alongs, show an actual source screencap with its creator,
lesson link and timestamp beside each corresponding Waxworks result. Follow the
demonstrated parts, shaping and operation order; no invented additions or
unannounced substitute workflows. Record unreadable settings as unknown and
inspect them before dependent work. Distinguish faithful reproduction from a
generic capability demo, even when both use the same editing operations. Keep
captures in the authorised private reference cache, with individual provenance
and source rights; public documentation links to the lesson without packaging
member frames. An unsupported visual departure leaves tutorial acceptance open.

For human references, first follow the morphology calibration in
[anatomy development](../anatomy-physiology-development/SKILL.md): construct a
custom reference-person instance and freeze its relevant regional build before
comparison. Remnant M/F10/50/90 are internal simulation, failure-analysis and
visualization fixtures, not substitutes for that custom instance. Preserve them
for robustness checks without labelling their output reference-person agreement.

Our contribution is original selection, annotations, comparison and measurement.
Do not claim source-image/text ownership, blanket CC BY licensing or permission
solely because attribution exists. Existing accepted source terms remain intact.

## Geometry intent and operator qualification

For geometry, deformation or topology changes, state the comparison goal before
choosing a metric or increasing resolution. Use `MeshComparisonIntent` from
`waxworks.mesh` with explicit `MeshComparisonGoal`, `MeshObjectKind`, domain and
SI tolerance. Its `assess()` consumes typed external measurement, validity and
identity receipts; it does not calculate distances or verify the receipts' truth.
See [mesh comparison guidance](../../../docs/sphinx/mesh-modelling.rst).

- `MATERIAL_CORRESPONDENCE` judges the prescribed material-point map. Bind its
  hash as well as candidate/target/baseline identities. `SURFACE_FORM` needs both
  directed distances to the bounded target/candidate surfaces. A normal residual
  projection cannot substitute, and tangential residual is not visual distance.
- Keep finite/nondegenerate geometry, topology, declared orientation and
  intersections independent of similarity. Declare open patch versus closed
  solid; do not promote local patch evidence to whole-object validity. Geometric
  material normals, matched surface normals and shading normals are distinct.
  An old/new normal dot product alone does not reject a legitimate rigid turn.
- Choose `PRESERVE` for fixed canonical IDs and named sets. Choose
  `EXPLICIT_REMAP` only when changes have an actual verified correspondence and
  verified membership treatment. This choice does not implement remeshing.
- For uncertain pucker/tension/operator failures, extract small original or
  permitted private regression cases before editing the production. Independently
  check field values/derivatives, signed source-face ancestry and transported
  attributes. Separate skinny parameter bases from physical tangent stretch;
  check delivered facet orientation against the prescribed mapped surface.
  Include converged controls, branch boundaries and negative/corrupted inputs.
- Retain sampled scope, thresholds, units, hashes, coverage and producer receipts.
  Missing metrics stay incomplete; failed historical trials stay failed.
  Qualify a correction on simple data, then affected complete geometry, before
  promoting it. Preserve protected parts/sets and add regression coverage.

This procedure applies when geometry/operator uncertainty is material; ordinary
lighting or colour edits do not require differential or ancestry experiments.

## Express the modelling operation as an authoring intention

Distinguish an authoring intention (what feature to create) from
`MeshComparisonIntent` (how supplied evidence is assessed). Start with a concrete
reusable operation such as forming a rounded corner, ridge or valley along an
explicit path, then blending its adjoining surfaces while retaining the feature.
Keep those profiles distinct; depth alone does not define a rounded corner.

Declare path, ordered banks, profile/width semantics, extent/end treatment and
protected landmarks. On a sparse cage, anchor them to actual control topology;
on a sculpted surface, require explicit surface attachment and a usable patch.
Use an existing suitable strip first. A small concrete recipe using existing
operations should prove the behaviour before extracting a generic modifier.
Subdivision may supply the needed blending without another smoothing pass.

Test independent profile response, protected controls and named memberships,
finite evaluation and downstream sampling. Different control topology may change
the surface; do not promise arbitrary cage-density invariance. Reject unsupported
or infeasible geometry. Repeated seed brushes or a named wrapper around a failed
point map do not establish feature construction. Automatic reconstruction/remap
must exist and be qualified before it is offered as a policy option. Keep anatomy
and character-specific path choices in the private humanoid recipe. Observed
reference tools do not establish unrecovered cursor paths or exact stroke counts.

For tutorial action extraction (MESH-37), keep an action inventory with separate
observed gesture/evidence, inferred modelling intention, selection/frame/pivot,
native operation, substitution and missing capability. Include view changes,
selection, corrections and demonstrations; do not treat every menu click as a new
geometry algorithm or mistake an explanatory insert for the working model.
Keep course-wide metadata separate from actually reviewed media/actions. Reuse
local clips/frames before downloading; retain exact timestamps and unknowns.

Use `PolygonMesh.edit()` or `AssetActions.edit_mesh()` for supported fluent
selection work. Initial selection is all; `select()` resolves named/indexed/box
selectors now. Transforms and `store_selection()` retain the resolved IDs;
explicit store uses existing add/remove rules. Pivots remain evaluated metres,
default origin. Contexts are immutable but operations are eager; `materialize()`
returns fresh polygons for existing deferred modifier/action boundaries. The one
qualified `loop_cut()` intentionally selects only newly appended IDs; traversal
uses its current seed independently of prior selection or capture-name membership.
Do not infer general topology selection transport, hidden UI state, a command log
or a complete sculpting-intention API from this convenience layer. Qualify each
new intention on an observed teacher sequence and simple original geometry first.


Review intention recipes for narration readability: their main sequence should
express what the modeller does in ordinary modelling terms, with named measurements
separate. Prefer a few meaningful, qualified modelling operations over exposing
vertex-array bookkeeping at the call site. Fluent syntax is only a foundation;
a readable wrapper does not qualify missing geometry behaviour. Keep lower-level
functional tools accessible and test the actual geometry behind each composite.

Use the instructor's visible UI action as the replay contract: active object and
selection, tool, frame/axis/pivot, settings and operation order. An inferred visual
goal does not authorize replacing that action with another algorithm. Label native
alternatives as diagnostics and keep the selected tutorial checkpoint at the last
qualified operation. First qualify a missing operator on small controlled inputs;
do not tune another head-specific substitute or call it a completed lesson step.

When the user explicitly requests a complete native interpretation before
diagnosis, freeze one bounded recipe and retain every real substep, including
those inside a composite intention. Save input/output geometry and normal-policy
identities, parameters, affected/protected IDs, correspondence and removed group
members, movement/solver/validity receipts. Keep failed trials and revalidation
revisions. Compare start, before-step, after-step and the corresponding source
under controlled flat/smooth/silhouette inspection. An intention name does not
prove the feature formed; checkpoint differences locate an investigation without
proving parameter causation. Native sequence completion, operator parity and
reference likeness remain separate acceptance states.
