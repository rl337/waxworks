# Reference-led scene production

Scene 001 — Tasklight is the first official end-to-end practice scene. The source
brief is [Scene 001](../../scenes/001_tasklight/SCENE_BRIEF.md). Existing office and
container galleries remain demonstrations. As of 2026-12-13, the private rain
production has completed a 216-second native Metal film with its soundtrack and
has a source-pinned Scene v1 edition. Its numerical/delivery checks do not close
all visual-realism milestones or establish a general public production renderer.
See [production rendering](production-rendering.md) for current implementation gaps.

- **SCENE-01:** Each production object MUST have a specific real product reference,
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

Owners: Harlan (`harlan_jessop`) mesh/reference; Dace (`dace_tsutsuma`) materials and
lighting; Peter (`peter_docteur`) motion; Pete (`pete`) budgets; Quinn Avery
(`quinn_avery`) separate structural and visual review.

Workflow: [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).
Acceptance: local production tests in the scene brief; reusable library checks
remain GPU-independent and cannot depend on private production sources.

For multi-frame delivery and source editions, apply RENDER-01–06 and ASSET-07–08
through [production rendering](../../.cursor/skills/production-rendering/SKILL.md).
