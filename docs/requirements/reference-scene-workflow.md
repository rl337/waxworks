# Reference-led scene production

Scene 001 — Tasklight is the first official end-to-end practice scene. The source
brief is [Scene 001](../../scenes/001_tasklight/SCENE_BRIEF.md). Existing office and
container galleries remain demonstrations. As of 2026-12-13, the private rain
production has completed a 216-second native Metal film with its soundtrack and
has a source-pinned Scene v1 edition. Its numerical/delivery checks do not close
all visual-realism milestones or establish a general public production renderer.
See [production rendering](production-rendering.md) for current implementation gaps.

- **SCENE-01:** Each production object MUST have a specific reference appropriate to
  its subject (product, species, material or physical phenomenon),
  source URL and date, measured dimensions with units, material observations and a
  separate estimate/unknown ledger. A product category alone is not a reference.
- **SCENE-02:** Follow reference → mesh → material/texture → rig → scene → render
  review. Stages MUST have individual evidence and statuses; estimates, blockouts,
  unsupported features and visual review pending MUST stay visible.
- **SCENE-03:** Explicit meshes MUST follow semantic MeshObject composition. Hollow
  glass MUST have exterior/interior surfaces, an open cavity and closed material
  volume. Smooth shading cannot substitute for a smooth silhouette.
- **SCENE-04:** Rigs MUST follow physical object function: bounded rigid drawer
  slides, lamp joints and linked emitter/switch, bottle root placement. Do not add
  soft deformation to rigid products simply to claim they are rigged. Demonstrate
  real motion with named controls, timed GIFs and static reduced-motion alternatives.
- **SCENE-05:** Material/texture sources MUST be original or appropriately licensed.
  Preserve product-reference provenance without importing manufacturer CAD or
  copying photography into distributable texture maps without permission. Downloaded
  reference media MUST remain under outer build/references, never in public or
  private source commits. Store permalinks and usage notes in production.json
  following PROD-09; original authored texture sources remain maintained assets.
- **SCENE-06:** Metal is the preferred native scene renderer. WebGL is for browser
  preview/verification. Reference inspection MUST disclose removed optical features;
  it cannot satisfy final authored-light, refraction or caustics acceptance.
- **SCENE-07:** First-scene final acceptance MUST include desk/tabletop contact,
  functional rig evidence, true glass refraction/absorption and a caustic cast onto
  the desktop by the lamp. Controls and feature-isolation renders must prove the
  light pattern responds to scene changes, not a painted decal.
- **SCENE-08:** Source belongs under local-assets; generated runs belong under build.
  Keep checkpoint/source hashes, seeds, timing, units, budgets and cancellation
  evidence. No automatic commit, promotion, remote push or publication is implied.

## Iterative reference research

These requirements apply across productions, including single-object studies.
The passes organise evidence for the stages in SCENE-02. They do not replace
the final integrated scene review.

- **SCENE-09 — Inventory.** Before revising a scene, Pass 0 MUST identify the
  actual objects, variants, life stages, effects and alternate representations
  visible across the intended shots. Record current evidence, gaps, shared
  dependencies and a check per object for each pass. Use the best supported
  object as the minimum standard of review. Raise that standard when a later
  object reveals a better test. Equal rigour does not require equal detail.
- **SCENE-10 — Order.** Work across the inventory in three passes. Pass 1
  covers shape, scale, support and behaviour. Pass 2 covers construction,
  materials, parameter ranges and variation. Pass 3 covers whole-object macro
  appearance and the cost of resolving it in the shot. A pass MUST remain
  open until every applicable check is accepted. An exclusion MUST identify
  the specific feature and provide shot or scope evidence. Missing references,
  unavailable hardware and failed checks MUST NOT count as exclusions.
- **SCENE-11 — Research and prediction.** For every object under review,
  each pass and retry MUST include a fresh search addressing its outstanding
  questions. Inspect the relevant views, measurements or motion across the
  whole subject. Preserve prior evidence and distinguish observed findings,
  analogies and estimates. Record the search, sources, observations, modelling
  implications and unresolved uncertainty. When direct evidence is missing,
  document the gap, rationale, testable prediction and failure condition
  before rendering. This exception applies to the unknown property only.
  It does not authorise a visual-improvement change without the inspected direct
  evidence required by SCENE-14. Predictions may remain research hypotheses.
- **SCENE-12 — Verification.** Each iteration MUST apply the findings or
  justify retaining the current model, then compare matched high-resolution,
  high-detail renders with the reference or advance prediction. Include the
  whole subject, relevant close views and fixed and moving views for motion.
  Record settings, visible differences, costs and infrastructure findings.
  Pass 3 MUST include native delivery resolution, unscaled crops and the
  per-object macro checks. Proxies and automated checks alone cannot establish
  visual acceptance.
  For interacting objects, verify cast shadows with the same camera and pose
  under at least two opposing key-light directions. Remove each caster in
  turn and inspect the exposed receiver, including its unlit material.
  Reject missing, detached, duplicated or fixed directional shadows. Record
  any expected contact darkening or persistent physical marks separately.
- **SCENE-13 — Decisions and regressions.** Each dated iteration MUST retain
  its evidence, decision and remaining work. Accept only demonstrated criteria.
  An artistic approximation may be accepted only when identified as such,
  supported by a tested prediction, bounded by the intended views and
  consistent with required behaviour. Otherwise keep it open. Repeat only
  open and affected checks. Reopen the earliest invalidated pass and dependent
  later decisions whenever a shared change, new evidence or stronger standard
  invalidates them. Retest previously accepted subjects that depend on the
  change. If repeated attempts stall, reassess the assumptions or technique
  before another iteration. No retry count grants acceptance.
  An artistic approximation under this rule MUST remain bounded by the direct
  evidence required by SCENE-14; the label does not waive that gate.

### Direct reference gate

- **SCENE-14 — Reference before visual improvement.** Before intentionally
  improving an object's, body region's or system's visible shape, material,
  lighting, deformation, interaction or motion, the modeller MUST identify the
  specific feature/behaviour and inspect high-quality direct internet reference
  supporting that change at the intended view and scale. The inspected evidence
  and attribution MUST be recorded in the production's designated reference
  library collection, with a stable entry-to-change mapping. If adequate evidence
  or the required collection record is missing, that visual change MUST remain
  open. Calling it engineering, an experiment or an artistic approximation does
  not bypass the gate. Research and maintenance preserving an established visual
  result may proceed; restoration can reuse its validated reference.

  Quality MUST be judged for the claimed use: relevant crop detail, subject,
  pose/state, view, occlusion, illumination and, for motion, the actual sequence
  and temporal sampling. Whole-image resolution, search thumbnails, captions,
  generated examples and numerical scores alone are insufficient. Text can
  support interpretation but cannot replace required visual evidence. Related
  subjects or authoritative diagrams MUST identify which observed properties
  transfer and which remain unsupported. Existing ANAT-02 independent-source
  obligations remain in force.

  Adequate inspected entries may be reused for unchanged claims; re-research when
  the claim, scale, view, subject or evidence changes. SCENE-11's per-pass/retry
  searches still apply. Historical studies MUST retain their actual evidence
  status rather than being retroactively labelled compliant.

  Individually selected images/figures and necessary short text excerpts MUST
  have identifiable library entries with original permalink, title,
  creator/publisher, exact figure/page/paragraph or time interval, access and
  inspection details, source terms/attribution, modifications, supported claim,
  limitations and review status. Related selections MUST retain their shared
  parent-source identity. The project's contribution is its original selection,
  annotations, measurements and analysis; it MUST NOT imply ownership or blanket
  relicensing of third-party material. Attribution and permission are separate.

  Keep source records and media storage consistent with PROD-09–12 and LIC-03.
  Reuse an existing reference-library protocol, preserving its canonical format,
  immutable revisions and actual lifecycle receipts. Dependency-held library
  stages/checkouts MUST remain distinct from disposable render outputs and
  transient acquisition caches. Missing caches MUST NOT be called inspected evidence or cause an
  implicit download during offline validation. A logical collection name MUST
  NOT be reported as a completed library deposit without a verified destination
  and entry receipt. Traceability validation does not certify evidence quality
  or visual agreement: retain the actual inspection and matched comparison.

Workflow: [reference-led visual improvement](../../.cursor/skills/reference-led-visual-improvement/SKILL.md).

### Film acceptance and asset research

For a film, freeze the decision per shot before iterating. Record the delivery
format, frame interval, camera, focus, exposure and what the audience must
read. Use the closest resolved view, actual lighting, motion and adjacent
frames. Include indirect contributions such as shadows, reflections,
transmission, silhouettes and focus transitions even for hidden objects.
When uncertain, render an otherwise identical control with just the feature
disabled. Pixel counts guide inspection. Judge the result in context and in
motion at delivery scale.

Track asset research separately. Diagnostic enlargement, alternate lighting,
hidden surfaces and hypothetical detail switches can inform the model without
blocking the film. For a film blocker, name the visible failure and its frame
or identify the specific missing evidence for a plausible on-screen risk.
Exclude a feature only within a demonstrated camera and effect envelope.
Retain existing checks on relevant interactions. Reopen affected decisions
if framing, delivery, light, timing, materials or rendering change.

### Acceptance examples

- A shared surface change affects a flower and an insect. Both receive
  matched comparisons. Unrelated terrain retains its evidence.
- A close view exposes an incorrect joint. Reopen shape and behaviour,
  recheck dependent controls and repeat the close view before proceeding.
- A search finds no measurement. A dated prediction followed by a failed
  comparison remains open. A revised prediction preserves the original.
- A checklist with one unverified applicable row reports the pass as open,
  even when all automated tests pass.

## Ownership and review

Owners: Harlan (`harlan_jessop`) mesh/reference; Dace (`dace_tsutsuma`) materials and
lighting; Peter (`peter_docteur`) motion; Pete (`pete`) budgets; Quinn Avery
(`quinn_avery`) separate structural and visual review.

Workflow: [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).
Acceptance: local production tests in the scene brief; reusable library checks
remain GPU-independent and cannot depend on private production sources.

For multi-frame delivery and source editions, apply RENDER-01–06 and ASSET-07–08
through [production rendering](../../.cursor/skills/production-rendering/SKILL.md).
