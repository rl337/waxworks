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

For Blender tutorial execution, first use
[blender-tutorial-equivalence](../blender-tutorial-equivalence/SKILL.md) to interpret
the actual tool/settings and resolve the required scoped native mapping. Missing
equivalence blocks dependent execution while qualification/tool development
continues; authorized native alternatives remain explicitly separate.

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

For facet repairs, separate authoring points from delivered triangulation. A
qualified explicit diagonal replacement may retain all points while changing
the surface. Freeze the defect population, fixed banks and feature edges before
planning; test original small patches and negative form cases. Use the shared
ordered edge-flip action for production execution, not a private mutation engine.
Keep failed clusters rejected. Compare topology-aware spatial metrics, unchanged
reference sections and an explicit surface-distance bound; source-face ancestry
is operation lineage rather than a material or normal mapping. Recompute shading
and qualify the complete flip-only and final solids before visual acceptance.
For local boundary repairs, fixed edge endpoints alone do not fix incident
planes. Qualify flip-only and third-vertex displacement seam fixtures. Separate
an exact facet collar from an explicitly bounded facet-normal policy; check both
the original perimeter and its inner interface. Verify remaining angular freedom
before solving, and distinguish a bounded witness search from an impossibility
proof. If adding support geometry, diagram its transverse freedom first, freeze
one explicit pass, transport protection through face ancestry and check every
introduced face. A better old-edge percentile cannot hide new creases. Failed
small patches block production application; show local diagnostic views without
creating a misleading full-head after-state.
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

For continuous planing, distinguish a locally resampled `ScrapeBrush` from an
explicit `PlaneScrapeBrush`. Freeze each intended regional plane before its
gesture sequence; record authorship, coordinate frame and sampling population.
Do not move a plane inward to manufacture visible progress on an already planar
surface. Qualify a planar fixed point, known positive protrusions, no requested
overshoot/filling, complete core response and retained bank attachment on small
original fixtures. Keep radial coverage separate from plane-estimation error.
Compare every stage to the same plane; improving each dab's own residual does
not establish a continuous region. Custom delivery may adjust eligible neighbors,
so check actual signed motion as well as raw requests. Do not hide competing
planes under post-smoothing or normal changes. Existing regional defects remain
explicit when the corrected intention only avoids creating new ones.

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

Before reusing an intention path, verify its declared starting state. A later
supplemental smoothing pass does not establish early mass blending. Audit effective
influence after falloff, facing filters and holds; membership in a named set is
not positional protection. For an early-form correction, separate the hold-only
diagnostic from the revised coverage branch and start both from the same qualified
input. Keep quality limits fixed, retain each sampled local plane and compare
the original sections and matched views. Require visible broad-form improvement
before repeating downstream details; do not use more detail to conceal a weak base.

When Smooth creates fan marks, locate the first raw substep rather than adding
finishing dabs. Separate requested deformation from accommodation, planar
interior rings from nonplanar banks, and normal motion from tangential drift.
Capture complete one-rings for every recomputed point; a held synthetic closure
must not alter them. Qualify original closed fixtures before a head replay.
Explicit `SmoothStencil.MEAN_VALUE` can remove planar-interior sampling drift;
uniform remains the default. Keep the stencil orthogonal to scheduling and do
not extend uniform-stencil vendor qualification to the native alternative.
Verify useful bank rounding as well as drift removal; unchanged pressure is not
proof of equal achieved smoothing. Preserve the quality reference and evaluate
delivered shape and matched sections independently of raw-field improvements.

If a qualified stencil reaches the existing broad-form targets but cap marks
remain, test coplanar connectivity on a small fixture before changing the head.
Keep the cap boundary, every point, memberships and all non-cap faces exact;
use strict convex same-plane rewrites through the shared ordered flip action.
Prove preserved planar coverage and assembled validity. Compare the same brush
request, normal/tangential response and fixed sections, not triangle quality
alone. Changed edge populations require separately labelled statistics and both
pre-brush baselines. Freeze any new quality reference on the unchanged pre-brush
surface/new topology, not on an already sculpted candidate. Retain count, ancestry
and timing limits; a stopped plan is not an accepted partial preparation.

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

For explicit Clay Strips (MESH-38/criterion66), keep the per-dab plane and frame
outside the public displacement kernel. Declare brush-head choice separately
from stroke strength, path and spacing. Rounded-square is the tutorial default;
Gaussian is an explicit alternative with documented sigma/nominal radius and a
C1 tapered finite tail. Compare both on identical inputs. Qualify all source
prefixes and fresh held-out fixtures with unchanged bounds. Verify external
operator flags from their actual RNA/API contracts: Blender override_location
True recalculates locations from mouse events, while False uses supplied points.
Check drawn viewport matrices against declared orientation; background-loaded UI
properties alone do not establish coherent capture. Preserve failed adapter
measurements with corrected interpretation rather than tuning the geometry to them.

For a triangle-validator disagreement, retain the exact binary coordinates,
canonical pair, input and validator hashes and unchanged tolerance. A bounded
exact rational projection-gap certificate may refine a fuzzy rejection only
when clearance is strictly greater than that tolerance. Failure to certify is
inconclusive and retains rejection. Test neutral separated and actual-contact
cases, strict thresholds and cumulative cancellation before retrying the complete
input and local edit. A cleared pair alone does not qualify a full mesh or repair.
For one or two canonical shared vertices, keep zero-gap support confinement
separate from positive clearance: exact opposing half-spaces and a support face
contained in the shared feature can certify permitted contact only. Distinct-ID
coincidence, duplicate faces and interior overlap must not inherit that exemption.

When testing one intended collapse edge, use explicit `edges=[(a,b)]` rather than
endpoint protection to infer eligibility. Omitted means global; empty means none.
Keep the fixed captured source pairs, do not retarget a deleted endpoint, and read
each final target outcome plus actual ordered deletion/survivor correspondence.
An inadmissible target is a meaningful result, not permission for a neighbor or
extra smoothing. Preserve named selections through verified actual mappings and
recompute normals/sharp-edge IDs after accepted topology changes. See MESH-33.

For an explicitly authorized regional surface redesign, distinguish the complete
semantic region from artificial holds in a diagnostic extract. Freeze the genuine
banks and feature classification before solving. Preserving a sharp feature curve
and normal-fan partition does not preserve its adjoining tissue orientations.
Declare that choice, retain nonfeature guards, and report changed feature angles.
Reference-derived profile goals need separate raw source values, calibration
offsets and authored targets. Reject infeasible goals rather than clipping or
dropping them. A converged bounded construction can still fail its shape contract;
keep it as a labelled local diagnostic without applying it to the selected head.

For fine-first brush experiments, separate unchanged refinement preparation,
acceptable detailed authoring and faithful representation. A known midpoint
hierarchy can retain authored original-index positions plus generated-point
vector residuals; keep fine topology and original memberships. Check ancestry,
independently captured identity, protected coordinates, budgets and actual
reconstruction error. Include fine-only detail and moved second-level parents.
Recompute normals from reconstructed geometry. Faithful storage can retain a bad
fold: shape quality and full-solid validation remain separate. Do not infer
compression, inverse subdivision, animation detail transport or pressure repair.

For target-preserving brush accommodation, freeze the full requested field,
indexed handle/response measurements, correction region, cap and numerical budget.
Corrections are relative to the proposal; other brush participants retain their
requested positions and genuine holds remain exact. Inspect the complete request
before selecting support. Include every corrected face and its incident halo,
independently check derivatives and primal quality/intent, and then validate the
combined full endpoint. A local witness, relative triangle-quality guard or solver
status does not establish contact safety or an accepted character. Never enlarge
support, increase correction limits, weaken targets or reduce pressure silently.

After a bounded accommodation search fails, audit fixed context, one-face
reachability, response ranges and constraint scaling before revising its numerical
method. A feasibility-restoration solver is a separate recorded hypothesis. Hard
open-ball maps cannot represent exact cap-boundary solutions, so failure is not
an impossibility proof. If inherited diagnostic holds are not genuine feature
protections, verify actual accepted-face/feature provenance before a separately
frozen authoring-domain revision. Keep request and response measurements unchanged
when isolating that protection choice; retain all previous failures.

For repeated dabbing, qualify a bounded stopping controller before adding more
manual passes. Freeze named measurement populations, native/reference thresholds,
independent shape/preservation guards and meaningful bilateral checkpoint groups.
Check every target, not an aggregate that can hide an unresolved region. Reuse
existing admission/section receipts; do not repeat expensive checks merely to
decide whether another group is needed. Report target reached, stalled, budget
exhausted and rejected distinctly. Preserve the last complete checkpoint and
propagate remaining deadlines through every operation and recording stage.
Programming errors must remain distinguishable from expected admission failures.
Test reached/initially sufficient, unmet/optional continuation, plateau, guard
failure, cancellation and verified resume without duplicate dabs. A stopping
boundary revised after a failed run is retrospective qualification; preserve the
original outcome and unchanged target/guard identities rather than relabelling
that experiment a prospective success. Stopping on a geometric proxy does not
establish source likeness or visual acceptance.

For fan/seam artifacts, inspect the pre-brush preparation before changing brush
pressure. Capture the exact collapse and its incident geometry; a small movement
bound does not prevent a large crease on a thin triangle. Keep inherited shape,
collapse amplification, brush response and shading separate. If repairing plane
support through operation ancestry, verify the original planar faces and actual
survivor/parent maps, bound displacement and qualify the complete endpoint.
Preserve existing IDs/sets explicitly or report a verified remap. Compare fixed
positions with fan versus qualified coplanar flipped connectivity under identical
brushes before blaming tessellation. Do not call edge flips isotropic remeshing.

For geometric brush-normal sensitivity, use the explicit SurfaceVertexNormal
choice on strokes/brushes: AREA preserves legacy behavior; ANGLE uses delivered
triangle-corner angles for normal-dependent influence. Keep supplied directions,
Scrape plane sampling and shading policy separate. Qualify a fixed-plane,
fixed-position coplanar-diagonal fixture before opting a production intention in.
Record point-response invariance separately from whole-surface agreement.
