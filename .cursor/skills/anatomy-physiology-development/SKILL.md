---
name: anatomy-physiology-development
description: Use for building or reviewing coupled anatomy, physiological motion, muscle recruitment, tissue mechanics, rigging and skinning in humans, quadrupeds and other articulated animals. Use parameterized-assets for discrete props.
---

# Build a moving body

Read the [construction guide](../../../docs/anatomy-modelling.md), the
[acceptance contract](../../../docs/requirements/anatomy-physiology.md)
and the production's current body guide before editing. Copy the
[review form](review.md) into maintained production notes for each decision.
Keep ordinary asset packaging and mesh ownership rules in force.

## Establish the baseline

1. Locate the production, story, existing approvals, experiments and limits.
   For a fresh species start a species chapter and an inventory. Reuse methods
   and tests. Re-establish landmarks, loads, proportions, gait and evidence.
2. Freeze iteration zero under ANAT-01–03. Name the reviewer, shot tier,
   parameter envelope, reference and extreme builds, motion phases, holdout,
   measurement definitions, resource budget and stopping conditions.
3. Draw dependencies from supports to driven structures and on to skin.
   Record feedback contacts. Score and rank regions, recording unknowns.
   Pick the highest consequential gap and explain exceptions.

## Match the reference person before comparing humans

Apply ANAT-01/07. Keep the six Remnant M/F10/50/90 study bodies for internal
simulation, failure analysis and visualization. For a human reference, create a
separately identified custom comparison instance; selecting the closest study
body is not calibration. Keep the enduring actor and study controls unchanged.

Record the reference-person/source identity, actual model/recipe version,
skeletal dimensions, relevant regional resting muscle build and non-muscle
tissue, camera/pose conditions, values or ranges, units, evidence and uncertainty.
Use measured values where available and bounded estimates otherwise. A sport
label does not establish regional muscle size, force or activation. An external
contour does not uniquely identify muscle volume or fat thickness. Name envelope
controls honestly and mark unsupported muscle-group parameters as gaps.

For an arm exercise, consider relevant upper-arm groups, forearm, shoulder girdle
and chest/back transitions, not only a biceps multiplier. Separate resting build
from pose, contraction, load, lighting, clothing and camera effects. Do not scale
muscles to reproduce a shadow or compensate with unrelated parameters.

Freeze the custom morphology across the person's comparison poses before testing
deformation. Control and candidate both use that same custom instance under
matched pose/camera; reserve views/poses to check calibration independently. Version and
reopen a failed calibration instead of fitting away skinning errors frame by
frame. Regress shared changes across the study bodies as engineering coverage,
not evidence that those bodies match the source person.

Before binding data-derived parameters, verify the actual payload against its
declared dimensions, encoding, units, transform and ROI coverage. Retain crop
flags: observed-region volume is not a complete muscle target. Aggregate atlases
are not reference people. A volume projection proves target consumption, not
anatomical shape. Synchronized but spatially unregistered modalities stay in
separate frames. Conditional landmark prediction and projected marker triangles
do not establish tissue mechanics or persistent material topology.

## Run one bounded iteration

For any visual body improvement, first apply SCENE-14 through
[reference-led visual improvement](../reference-led-visual-improvement/SKILL.md).
Inspect the specific body area and pose in direct high-quality references;
record attributed library entries before changing visible shape or movement.
Text supports interpretation, not unobserved surface detail. Preserve ANAT-02's
independent-source requirement. Missing visual evidence keeps the change open.

For the focus, each affected parent and each affected child, complete all
four steps. Include unchanged controls. Follow feedback until stable or
record the unresolved dependency at the budget limit.

1. Research one testable question per region. Consult relevant passages in
   two independent sources, local first. For animal anatomy use comparative
   veterinary texts and species evidence. Record edition, locator, claim,
   applicability and disagreement. Track aliases to avoid counting a reprint
   twice. Leave unsupported claims open.
2. Plan the predicted effect and a result that would disprove it. Separate
   missing structures, shape, mechanics and measurement errors. Choose a
   control, one change and relevant paired changes.
3. Implement a replayable parameter or geometry recipe. Keep the baseline
   intact. Rebuild dependants in order. Record deliberate no-change decisions.
4. Verify the predicted local effect, adjacent contacts, whole motion and
   skin against the control. Review worst frames and matched views. Record
   costs, evidence, remaining gaps and changes in maturity.

Apply ANAT-04. Keep non-dominated candidates in the archive. By default carry
up to four diverse candidates forward and use every fourth iteration to
revisit an alternative. Declare any different budget first. A better-supported
attachment that worsens contact stays deferred for a paired routing test.
Never promote an invalid mesh.

## Close the review

Apply ANAT-05–08 independently to every required build. Record missing
evidence, vetoes, plateau decision, reviewer and reopening triggers. Stop
at the budget. Re-rank only after recording the result.

Update the shared guide when a method changes and the production chapter
when its structures, code paths, assumptions or tests change. Verify links
and examples against current source. Keep chronology in review notes.
Store reference downloads under build/references/<production-id>/ and
generated evidence under build/productions/<stable-id>/. Preserve provenance
and recipes in maintained sources without embedding restricted material.

For a coupled soft-body study, apply ANAT-05 and ANAT-07 to each solid
and its covering. Record the passive control, contact ablation, cell signs
and measured sheet response. Keep uncalibrated forces out of pose rejection.

For distal articulation, compare rigid and articulated motion on the same
mesh, hindfoot or wrist transform and parent inputs. Check branch vertex links,
orientation and geometric intersections, including incident faces. Record
floor-placement corrections and planted-marker separation and slip separately.
Prescribed counter-rotation establishes a constraint, not a loaded response.
Report altered ankle, knee or wrist trajectories separately from local gains.

For a fixed-parent contact solve, freeze world-space footprint targets before
searching. Enforce plane clearance before minimising slip; retain a feasible
candidate even if its footprint cannot be held. Check actual bilateral phase
inputs, reverse solve order, interpolated poses and support boundaries. Report
plane support separately from tangential lock and physiological agreement.

When revising a root trajectory, preserve the old path and compare root
compensation with ankle locking/re-IK. Declare local and world coordinates,
apply the root once to the entire stated boundary and retain frozen ground
targets. Verify relative articulation, root/torso-interface transport and
contact together. Keep a planted lower-body verdict separate from balance.

For whole-body balance screening, reconcile a complete segment ledger without
adding organs twice. Verify upper/lower axes, sides and attachment registration.
Separate published mass fractions from COM proxies; include head and hands.
Derive the support hull from sole contacts, check tolerance sensitivity and
bound each hull edge over declared engineering uncertainties. A held-pose gravity
screen does not validate balance during movement or joint/contact forces.

For a facial replacement, apply the explicit-component procedure in the shared
construction guide and story criterion16. Verify one actual retained neck loop,
its tangent/collar transition, and individual plus combined component topology.
Preserve body binding and trajectories. Evaluate independent facial morph groups
before skinning; do not globally normalize their weights. Test triangle/globe
clearance, upper/lower lip ownership, cavity and neck crossings through control
ranges and combinations. Export position and normal morphs with explicit target
order and checked index bounds. Compare decoded keys and between-key playback;
report authoring approximation separately from export fidelity. Keep near-blink,
missing dentition, source calibration and incomplete acting coverage explicit.


### Primary production cohort

For cast productions, use stable person/state profiles as primary visible study
cases. Separate skeletal identity from surface/story state; keep a person's
skeleton shared unless a story change is explicit. Preserve M/F percentile bodies
as explicit engineering regressions and custom real-reference profiles as a
separate cohort. Record actual consumed parameters, unconsumed authored targets,
evidence-derived values and unknowns. Design ranges are author choices, not
measurement confidence. Verify actual metric geometry and local-pose/contact
probes for every requested case before reporting a complete cohort. New bind
positions require their own reach/contact validation; common controls do not
validate an inherited world-space passage. Synthetic design references do not
establish measurements, tissue volumes or likeness acceptance.


### Generated cast pose references

Use story criterion18 when creating character-specific pose design targets. Keep
stable shared pose IDs, frozen cast/profile revisions, authored camera/support
records and separately pinned face/body/pose-guide inputs. Budget jobs and repairs
before queuing; retain exact recipes, model/runtime names, seeds, hashes and failed
trials. Review identity, build, pose, camera and contacts independently. A generated
still is a design target; real anatomical evidence and actual mesh/motion checks
remain required. Archive selected and rejected trials through the existing library
protocol with accurate stage/register status; never imply temporal validation.


### Named actor mesh specializations

For story criterion19, specialize semantic owned parts/rest or pose geometry via
subclass overrides with typed inputs/outputs and actual geometry-consumption
proof. Keep frozen identity and state definitions separate from presentation and
motion. Verify inherited seam/binding/component/sole/eye invariants and ensure a
new subclass needs no name-prefix dispatch. Treat incomplete male/female family
construction explicitly. Reuse shared kinematics but derive each actor's targets
from their own binds/feet, record adaptation, reject unreachable targets and
report contacts separately from skin failure. Preserve controls and provenance;
ancestry metadata never dispatches construction. Test full normal-speed playback
and declared numeric coverage before promoting a character slice.

For local topology conditioning under criterion20, declare the owned material
patch, immutable interface, thresholds/count budget and deterministic ordering
before pose evaluation. Preserve complete vertex/face correspondence and validate
indexed metadata, semantic roles, full link conditions, orientation and component
invariants. Distinguish surviving original weights, transferred frozen candidates
and recomputed binding fields. Compare physical-length-conditioned distortion,
actual surface differences, contacts and export; do not promote by deleting the
small denominator in an edge ratio. A conditioned triangle mesh is not an editable
subdivision cage. Keep unsuccessful policies out of character defaults.

For paired simulated/rigged performance under criterion21, keep one character/state
identity and one recorded, revision-bound skeleton/clip while composing separate
analysis and production representations. Freeze units/axes, root placement, local
versus world rotations, binds, timestamps and interpolation. Production playback
must consume exported mesh/rig/clip only; verify in a fresh process that blocks
simulation/authoring imports. Preserve diagnostic/internal studies and label
kinematic proxies, unregistered internals and unvalidated dynamics honestly.
Test production soles and surface independently; shared skeletal motion does not
transfer diagnostic contact or deformation acceptance. Keep cage quads separate
from delivery triangles, and retain head interfaces and indexed facial data.

For coherent production staging, an owned source-connected component may precede
retopology. Preserve exact source indices, connectivity, full bindings and supported
corrective bases; independent runtime is not independent topology. Validate one
connected patch and all actual boundary loops, own complete incident-face footprints,
and verify native source replay before resampling. Geometry and binding must use
the same frozen correspondence. Keep corrective transport separate and compile
its tracks for asset-only playback. Independent nearest-point projection is not
a coherent patch parameterization. New interfaces and remaining body regions keep
their own gates; retained source success cannot approve an untested bridge or hip.

For depth-led form studies under criterion22, keep camera-linear metric depths,
known/background/unknown masks, confidence and editable camera-plane strokes as
maintained authoring data. Fuse only justified observations, preserve unknown
space, expose conflicts and label artificial caps. Test known geometry, held-out
views, limb gaps, missing inputs and deliberate contradictions before a visibly
new authored surface. Reconstruction success is separate from visual/deformation
acceptance. Relate exterior landmarks to internal parameters through an explicit
ledger: surface cues, skeletal hypotheses, soft-tissue envelopes and unsupported
organs, with uncertainty and actual consumers. Never infer registered organs or
muscle volumes solely from a skin contour. Keep unbound drafts separate from the
existing performance and its contact acceptance.

For muscle-informed depth comparisons under ANAT-07/criterion22, render one shared
anatomical construction and covering across views. Trace each feature through
external observation, anatomical interpretation, construction landmarks, bounded
controls and actual consumers. Separate measured/inferred depth, design targets
and self-rendered consistency evidence. Freeze reference masks independently of
fit, retain occlusion/exclusions/coverage, and keep resting morphology fixed across
poses. Compare named-control perturbations with covering/pose/camera alternatives;
report model sensitivity separately from biological attribution and held-out
feature agreement. Keep unsupported hidden anatomy and unimplemented studies open.

For explicit muscle proxies, gate individual shells and the complete neutral
assembly against neighbouring volumes/scaffolds before fitting a covering.
Preserve failed exposed views and report open regional overlays separately from
integrated skin. Compare LBS/DQ on identical rest geometry, weights and transforms;
check relative binds, joint real/dual sign handling, sampled hemisphere margins,
pure versus blended anchors, intersections, volume and covering separation. DQ
does not enforce wrapping or physiological response and is not the existing glTF
LBS playback contract. Apply ANAT-06 before promoting any numerical improvement.

For neutral attachment/routing repairs, qualify footprints against the authored
supports first; compare footprint-only, route-only and paired cases before adding
a detour. Verify complete volume separation with triangle-level clearance and
containment, not vertex distance or crossing counts alone. Keep boundary winding
separate from interior classification. Under ANAT-06, contact allowances belong
only to named edges with metric/tolerance/witnesses; record support-domain limits,
achieved versus targeted clearance and numerical refinement. A selected neutral
prototype with preserved sections/anchors does not approve motion or covering.

For banded reconstruction artifacts, compare source flat/smooth normals, supported
field normals, actual profiles and per-camera contributions on known surfaces.
Use analytic smooth controls to separate source facets from numerical noise.
Track angular/normal errors regionally as well as depth/silhouette accuracy. Keep
geometric coverage distinct from incidence-weighted estimation precision, with
undefined estimates and free-space constraints explicit. A smoother local region
cannot approve worsened coverage, fragmented topology or inconsistent authored
views. Preserve failed trials and defaults; require matched visual review.

For moving muscle repair, audit the prescribed attachment curves before solving.
A rigid ownership switch can make otherwise close endpoints incompatible. Record
qualified mixed-motion targets separately from bone-fixed attachments and solver
drift. Preserve rest geometry and controls. Coupled coarse material solves retain
exact targets, volume/strain goals and contacts together; reject inverted trials
before nonlinear operations. Independently verify transferred fine surfaces,
recovered gradients, neutral/rigid/affine consistency, volume, witnesses and
holdout/temporal probes. Approximate optimizer contacts and convergence flags
cannot replace actual geometry gates or approve covering and physiology.

For offline muscle experiments, qualify interruption/restart before a long run.
Checkpoint complete independently checked block transitions, including pending
continuation work, all witnesses and optimizer frames tagged to their objective.
Bind numerical source/input/runtime identities; reject corrupt or stale state.
Use a single writer and atomic verified publication. Account for rolled-back work
with durable reservations independent of checkpoints, and supervise native work
against the declared budget. Report checkpointed/incomplete separately from
rejected geometry and fresh final-target acceptance. A saved intermediate state
cannot approve covering. See criterion22 of the regional anatomy story and the
[restart decision](../../../docs/adr/2026-12-26-restartable-muscle-solve.md).

For a rejected moving interval, correct its saved initial endpoint at fixed
prescribed targets before testing traversal. Keep SAVE and ADVANCE eligibility
separate. Align the numerical contact objective with actual fine-surface positive
clearance gates, and distinguish buffered soft residual from geometric failure.
Refresh witnesses only for meaningful new constraints; reset optimizer frames on
objective changes and rebuild all pose-bound offsets on target changes. Preserve
the complete accepted objective in any canonical starting seed. Qualify restart
inside the difficult interval, retain separate work quotas and enforce the total
budget. See the [fixed-target decision](../../../docs/adr/2026-12-26-fixed-target-contact-correction.md).

For a saved-state stationarity audit, reconstruct actual energy/gradient terms
and their signed contributions at dominant total-gradient coordinates. Distinguish
historical factors from the next fresh metric and separate active penalty
curvature from inactive padding. Verify physical-scale directional derivatives,
branch changes and cancellation before interpreting curvature; trace dominance
alone is not a conditioning or convergence result. A fixed precision reference
must retain compiled coefficients and distinguish rounded-input secants from
continuous-line derivatives. Do not apply diagnostic directions or adopt a new
metric. Give the audit a separate budget, preserve the stopped solve and its
ledger, and keep advancement/covering blocked until actual acceptance.

For a numerical-evaluation repair, isolate the diagnosed rows and preserve their
compiled expression/constants, surrounding supports and numerical metric. Compare
values, gradients and piecewise curvature with the frozen reference; disclose
consistency corrections. Bind qualification to exact source/runtime/input/policy
identity, reject stale receipts, and launch equal-budget fresh control/candidate
processes with identical initialization. Include whole-evaluator overhead and
retain failed cases. Do not combine arithmetic, metric and solver-policy changes.
State whether organs or other internal systems actually participate; an uncoupled
regional pass cannot establish their motion or clearance.

For a contact-retention comparison, keep evaluation, metric, initialization,
addition/replacement rules and acceptance identical; change only the declared
removal policy. Compare any contained control copy against the original refresh
implementation, including actual pruning, caps and contradiction errors. Record
exact points, complete support/pair objectives, correspondence observations and
before/after diagnostics without invoking the evaluator or changing caches.
Flush immutable hash-linked events before storing their head in the checkpoint;
recover commitment from that head, retaining orphan branches. Qualify interruption
on both sides of checkpoint publication with a small engine fixture and state its
scope. Include journal overhead/caps and recovery in each existing wall budget.
An unexercised removal difference is inconclusive; chronology alone is not causal
evidence. Keep interval advancement and covering blocked until combined acceptance.

For an explicitly authorized stylized production milestone, establish independent
mesh/rig acceptance and preserve the status of separate failed simulations. Reuse
character/state identity. Inspect direct style and anatomy references before
shape edits; declared artistic dimensions are not source-person measurements.
Review neutral silhouette and a few expressive IK poses before a movie. Design
clothing seams explicitly, check visible gaps/crossings and complete shoes, and
keep the shown skinning identical to exported playback. Verify position AND
orientation controls, actual bind axes, poles, reach errors and saved-control
reconstruction. A prototype's numerical pass cannot establish feature-film appeal.
