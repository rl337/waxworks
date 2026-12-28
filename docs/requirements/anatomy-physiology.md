# Anatomy and physiology development and acceptance

A region is finished for a specified use when its structure, mechanics and
visible behaviour support that use across a declared range of bodies and
motions. This contract guides modelling for animation. It makes no claim of
clinical validity.

The modeller owns structure, evidence and reproducible alternatives. The
motion reviewer owns independent comparison, the acceptance decision and
its scope. One person may perform both roles. See the
[story](stories/animator-accepts-regional-anatomy.md) and
[development skill](../../.cursor/skills/anatomy-physiology-development/SKILL.md).

## Scope and evidence

### ANAT-01 — Define the target before fitting

Maintain the [body construction guide](../anatomy-modelling.md) for shared methods and a production chapter for species assumptions, source mapping and limitations. Update affected sections with each change to the model or verification procedure. Keep experiment history separate.

Each study MUST identify species or designed anatomy, region, scale, parameter
range, intended motion, load, camera distance, output resolution and target tier.
Functional supports development and integration. Production supports normal
gameplay or film viewing. Hero supports specified close shots. Different regions
may need different tiers. Record which visible surfaces rely on lower-tier
internal structures and test those outputs at the visible tier.

Start a versioned baseline with the region inventory, anatomical landmarks,
local axes, units, joint limits, neighbouring tissues and dependency graph.
Record controls, comparison views, reference subjects, fitting protocol,
withheld motions and compute budget before the first experiment.

For human reference comparisons, the modeller MUST establish a separately
identified custom instance matched to the reference person before judging shape
or deformation. Record relevant skeletal proportions, regional resting muscle
build and non-muscle tissue parameters, actual controls/units, values or ranges,
supporting evidence and uncertainty. Separate camera, pose, illumination and
contraction/load from resting morphology. Occupation/sport and a generic preset
label MUST NOT stand in for that calibration. Unsupported parameters remain
explicit gaps; a fitted envelope MUST NOT be reported as measured muscle volume.
Remnant M/F10/50/90 are internal simulation, failure-analysis and visualization
fixtures, not presumed matches to a reference person.

For a production with an established cast, primary visible-development studies
MUST use its stable person/state cases with versioned skeletal and surface
profiles. Record which parameters are actually consumed. Distinguish authored
and consumed values, authored targets not yet consumed, evidence-derived values
and unknown quantities. Authored design ranges are not measurement confidence
intervals. Story states of one person MUST share the same skeletal revision unless
an explicit story change requires otherwise. A shared rig means common hierarchy
and control semantics; bind positions and reachable motion remain case-specific.
Retain percentile fixtures as explicit engineering regressions and external
reference-person profiles as a separate comparison cohort. Report each requested
case, including failures; aggregate success cannot hide a missing cast member.

### ANAT-02 — Establish what belongs there

For each proposed anatomical change the modeller MUST ask a specific question,
consult relevant passages from at least two independent sources and record
author, edition, locator, interpretation, disagreement and uncertainty. Count
adaptations or editions of one source once. Reuse reviewed findings when the
question and scope match. A keyword match alone cannot establish a finding.
If evidence is missing, keep the finding open and label any experiment provisional.

Record evidence separately for each claim. Use A for direct subject measurements,
B for published quantitative studies, C for authoritative descriptions, D for
inference and E for engineering assumptions. Preserve species, posture, loading,
activation and measurement uncertainty. A static scan supports a shape in its
observed pose. It cannot establish recruitment or motion. Label extrapolations
for fictional or unusual anatomy and define testable constraints for them.

### ANAT-03 — Track maturity and priority separately

A region MUST record the highest evidenced stage and the next missing evidence.

| Stage | Evidence required to advance |
| --- | --- |
| 0 Inventory | Named structures, functions, interfaces and omissions |
| 1 Research | Specific questions resolved or bounded with evidence |
| 2 Structure | Registered skeleton, joint frames and attachment footprints |
| 3 Soft tissue | Routes, layers, supporting structures and material constraints |
| 4 Mechanics | Loaded, passive and active response verified |
| 5 Surface | Skin and silhouette compared in matched views |
| 6 Integration | Whole-body movement and dependency checks passed |

For prioritisation use completeness 20%, reference agreement 20%, attachment
accuracy 15%, mechanics 15%, tissue interaction 10%, surface appearance 10%
and motion fidelity 10%. Record each dimension's metric and confidence.
Report measured weight and unknowns separately. Unknowns MUST NOT earn points.
Use severity, uncertainty, dependency reach, maturity, expected visible impact
and previous failed approaches to select work. A weighted score never grants
acceptance. Keep the scoring version and the ranking rationale.

### ANAT-04 — Preserve useful alternatives

Each iteration MUST record research, plan, implementation and verification for
the focus region and affected parents and children. Rebuilding an unchanged
neighbour as a control is valid. Classify missing structure, wrong geometry,
incorrect mechanics or misleading diagnostic before adjusting parameters.
Research-only work may close a question without modifying geometry.

Keep an immutable control and reproducible candidate recipes with ancestry,
parameters, evidence, outcomes and reopening conditions. Track accepted,
deferred, experimental, superseded and rejected decisions. Preserve an
evidence-backed correction with a mechanical regression as deferred. Isolate
invalid geometry and retain the hypothesis separately. Compare competing
branches on independent anatomical, mechanical and visible objectives. Record
the non-dominated alternatives and a bounded, diverse set for further trials.
Revisit compatible combinations after relevant dependency, evidence or support
changes, repeated failures and at a declared exploration interval.

## Acceptance profile v1

### ANAT-05 — Measure each applicable criterion

These are provisional Waxworks engineering targets. The reviewer MUST record
the applicable profile before testing. The distances below refer to a declared
human reference size. They are not universal anatomical constants.

| Criterion | Functional | Production | Hero |
| --- | ---: | ---: | ---: |
| Applicable anatomical inventory represented | ≥80% | ≥95% | ≥99% |
| Attachment landmark error | ≤8 mm | ≤4 mm | ≤2 mm |
| Muscle volume deviation | ≤5% | ≤2% | ≤1% |
| Tendon attachment drift | ≤2 mm | ≤0.5 mm | ≤0.1 mm |
| Permitted residual tissue penetration | ≤5 mm | ≤2 mm | ≤1 mm |
| Surface deviation from fitted reference | ≤10 mm | ≤5 mm | ≤2 mm |
| Visible temporal discontinuities | 0 | 0 | 0 |
| Inverted geometry | 0 | 0 | 0 |
| Reference motion agreement | ≥85% | ≥95% | ≥98% |

Use the following measurement conventions unless a replacement is documented
in the profile before fitting.

- Freeze the inventory denominator. Count each verified representation once.
  Show partials, omissions and required structures separately. A missing
  structure essential to the intended behaviour blocks that use.
- For proportion variants compare error divided by regional landmark span
  against the tabulated distance divided by the baseline span. Keep both raw
  and normalised errors. Establish a new reference span and calibrate thresholds
  against relevant evidence for each species. Do not transfer human millimetres
  directly to a cat, dog or invented limb.
- Measure worst corresponding landmark error in the registered bone frame.
  Include footprint boundaries where relevant. Measure drift from the assigned
  site through time after removing rigid bone motion. A stable but misplaced
  attachment can pass drift and fail location.
- Measure the largest absolute percentage change per muscle from its nonzero
  reference volume over all frames. Report tendon and other material constraints
  separately. Total volume can hide compensating errors.
- Report maximum unintended soft-tissue depth, location, duration and sampling
  resolution. Separate bonded surfaces, normal contact, intentional overlap,
  diagnostic artefacts and unclassified flags. Explain exclusions individually
  or by validated pair class. Counts alone cannot establish clearance.
- Compare corresponding skin landmarks and surface samples after one declared
  registration. Report RMS and maximum error by region and view. Apply the
  table to RMS and review local outliers visually. Log silhouette and curvature
  changes. Do not refit away the deformation under test.
- For motion agreement predeclare required landmarks, joint and timing
  tolerances, phase alignment, contacts and sample schedule. Divide passing
  samples by required samples for each clip. A sample passes when all required
  checks meet tolerance. Use the lowest clip percentage. Missing required
  observations leave the criterion unverified. Review continuous playback
  for popping, contact loss and tears even when sampled errors pass.

### ANAT-06 — Block unsafe acceptance

A reviewer MUST withhold acceptance for detachment, unexplained bone
penetration, invalid topology, inversion, skin tearing or self-piercing,
significant unexplained volume change, visible jumps or impossible joint
configurations. No score or numerical allowance overrides these failures.
Normal folds are allowed. Minor internal residuals within the profile,
simplified organs, plausible slack or stable uncalibrated pressure estimates
may remain documented approximations only when evidence bounds their effects
on mechanics and the visible result. Do not claim calibrated forces from them.

Separated anatomical solids MUST be checked for containment as well as surface
crossings. Numerical attachment-contact allowances MUST name their footprint,
tolerance, metric and witnesses; they MUST NOT excuse unrelated penetration.
Support-model or discretization limits MUST remain distinct from anatomical
calibration. A neutral construction result MUST NOT grant moving-body acceptance.

### ANAT-07 — Verify the moving surface independently

For each implementation change compare matched poses, loads, camera, timing,
seeds and builds against the control. Verify geometry, pressure, volume,
intersections, attachments, movement and neighbouring interfaces. Include the
reference build and proportion extremes. Reserve motions outside optimisation
and record whether subjects and source scans are independent. Repeated use of
a validation clip for tuning retires it from the independent set.

Human reference-person morphology MUST remain fixed across the comparison poses
before evaluating a deformation change. Control and candidate MUST use the same
frozen custom instance under matched pose/camera conditions, with reserved calibration validation
views or poses. A failed calibration MUST be versioned/reopened separately from
a failed deformation model; frame-by-frame morphology retuning MUST NOT conceal
the latter. Keep the enduring actor's build separate from different source
performers. Regress shared changes on internal study fixtures without claiming
reference-person agreement for those fixtures.

The applicable battery MUST cover rest and support, locomotion at different
efforts, limb and core motion, dynamic loading, passive movement and isolated,
resisted and isometric activation. Select movements appropriate to the species
and production. Record initiators, primary and secondary recruitment by phase
and intent. Unnamed muscles are idle in the authored activation model and can
still deform passively. Unknown biological activation stays unknown.

Measure maximum and RMS skin displacement, silhouettes from multiple views,
curvature, muscle definition, temporal continuity and reference error. Use
matched ablation trials where useful to isolate a structure's contribution.
Small visible influence alone cannot justify removing a stabiliser.

When using depth to evaluate muscle-informed construction, the reviewer MUST
trace each external feature through its observation, anatomical interpretation,
model controls and actual consumers. Classify measured, inferred, authored and
self-rendered depth separately. Freeze reference support and feature masks
independently of candidate fit; report occlusion, exclusions and coverage.
Perturbations establish model sensitivity, not biological causation. Independent
observations may support or contradict predicted visible features under declared
pose, camera and covering assumptions; they MUST NOT alone establish hidden
muscle geometry, volumes, activation, forces or organ placement.

### ANAT-08 — Stop, accept and reopen

Acceptance MUST name the reviewer, date, versioned profile, evidence, tested
range, applicable clips, dependencies and remaining approximations. Require all
applicable thresholds, hard gates and explicit visual sign-off. Justify any
inapplicable criterion in advance. Missing evidence means open. Retire accepted
regions from active optimisation for that scope.

Trigger a decision review when any condition holds.

- Ten consecutive iterations improve the same target by less than 1% cumulatively
  relative to the starting value. For a zero baseline predeclare an absolute tolerance.
- Five successive anatomical changes each move the skin less than 0.25 mm RMS
  at reference scale, using the same matched sample set.
- Three independent modelling approaches fail on the same anomaly.
- The next decision needs reference evidence that is unavailable.

At review, accept a qualified approximation if eligible, defer, add a primitive,
revisit a dependency or approve a bounded extension with a new hypothesis.
Plateaus never grant automatic acceptance. End at the iteration or compute
budget and report unresolved work.

Reopen affected approvals for material dependency changes, new failures,
out-of-range builds, contradictory research or higher-fidelity shots. Trace
transitive effects and preserve unrelated evidence. Version threshold changes
with rationale, old and new values, affected decisions and a matched rerun.
Keep earlier verdicts intact.

## Acceptance anchors

A reviewer can reproduce a candidate, explain why a better contact score
failed, identify an unmeasured criterion, and trace a revised landmark to
affected regions. A new species starts with its own evidence and profile.
See the [review form](../../.cursor/skills/anatomy-physiology-development/review.md).
