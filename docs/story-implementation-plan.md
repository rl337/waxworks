# Persona story implementation and verification plan

Baseline run: 2026-12-11, `./run_checks.sh`: **61 passed**, Ruff passed,
sdist/wheel builds passed, installed-wheel CLI/resource smoke passed.
Local log: `build/story-baseline.log` (ignored). This is historical evidence for the pre-removal
code, not blanket acceptance of the nine stories or a visual-quality verdict.
This change writes the stories and plan; it does not implement the planned features.

## Story coverage and gaps

| Persona / story | Existing implementation and evidence | Remaining acceptance work |
| --- | --- | --- |
| [Harlan: instantiate](requirements/stories/foundry-operator-instantiates-asset.md) | Asset compiler, scene placement; fixture matrix, CLI tests, guided recipe tests | Add one cohesive public-command walk combining variants, placement, invalid input, and blockout comparison. Prove fresh-process recipe resume. |
| [Dace: scene look](requirements/stories/foundry-operator-produces-scene-look.md) | Typed meta objects and office/container looks; doctests pass | Add a public-API acceptance walk comparing baseline vs overridden look, unchanged placements, deterministic repeat, and rejected overrides. No rendered-image claim. |
| [Pete: local preview](requirements/stories/local-operator-previews-assets.md) | Six meshes, embedded viewer, local compilation; mesh/CLI/wheel/local-execution checks pass | Browser interaction and offline opening are not visually verified. Add browser smoke for geometry/material fallback and export controls; retain manual appearance review. |
| [Fangore: injection](requirements/stories/developer-injects-local-services.md) | Config catalog rebinding and rejection pass in `test_local_execution.py` | Test nonempty custom catalog success and durable resume in a newly constructed host and separate CLI process. |
| [Wiggle Mouse: source preservation](requirements/stories/creator-preserves-authored-source.md) | Compiler returns manifests; no authored revision workflow | Implement explicit source/candidate identity, revision creation, rejection and promotion; test interrupted writes and source hashes. |
| [Mina: lineage](requirements/stories/librarian-traces-asset-derivatives.md) | Source provenance notes; no versioned derivative manifest | Implement artifact hashes, source and parent references, parameter/tool versions, and verification of changed/missing sources. |
| [Peter: motion review](requirements/stories/animator-reviews-authored-motion.md) | No motion authoring implementation yet | Typed clips/tracks, deterministic evaluation, local playback and explicit review state are missing. |
| [Quinn Avery: evidence](requirements/stories/reviewer-reports-acceptance-evidence.md) | Test output exists; no structured story report | Implement criteria/evidence mapping and fail-closed verdicts; distinguish automated checks, human visual review, and missing evidence. |
| [Enid: readiness](requirements/stories/planner-tracks-feature-acceptance.md) | This plan and nine story documents | Add evidence freshness and status summaries after the report contract exists; no new scheduling service. |

## Ordered implementation increments

The regional anatomy story also has a private production implementation of
criterion 9: a persistent diagnostic character surface through an authored
exercise transition, with contact, deformation and decoded export reports.
This is production-only evidence. It does not implement the planned public
motion authoring action, establish an acting-ready cage, or close independent
artist review, detailed hand/face, tissue calibration or dynamic balance gaps.

### 1. Prove current public workflows

Owners: Harlan, Dace, Pete, Fangore. Preserve current schemas, typed meta objects,
constructor injection, local-only execution, and original sources.

Add focused acceptance tests for the gaps above, starting with actual public
commands/APIs. Suggested modules: `tests/test_asset_story_acceptance.py`,
`tests/test_scene_look_acceptance.py`; extend existing local-execution tests for
resume. Use case rows for invalid inputs rather than duplicated test functions.
Check outputs and invariants, not implementation branch structure. Change product
code only when a failing acceptance case demonstrates a defect.

Exit: H-01–H-04, D-01–D-04, P-01–P-03 (P-04 retired) and Fangore's criteria have direct evidence.
P-05 remains explicitly pending until browser checks run. Add a lightweight local
browser job only when its tooling is provisioned; missing tooling is not a pass.

### 2. Preserve sources and trace derivatives

Owners: Wiggle Mouse and Mina; Fangore handles integration.

Agree one typed artifact/revision contract, then implement local source snapshots,
candidate outputs, parent/source hashes, and explicit promotion. Bind filesystem
services through Config. Do not treat a filename or modification time as identity.
Sources stay under `projects/`; generated evidence stays under `build/`.

Tests: temporary source → candidate → reject/promote walks; unknown provenance;
source tampering; missing parent; interrupted output writes; identical inputs;
assert that failures preserve usable originals. Proposed modules:
`tests/test_asset_revisions.py`, `tests/test_artifact_provenance.py`.

Exit: each Wiggle Mouse/Mina criterion passes, including failure paths. This phase
does not add a general renderer merely to test a revision contract.

### 3. Author and review procedural motion

Owner: Peter Docteur. Depends on artifact identity from increment 2.

Define typed clips/tracks targeting original asset placements, explicit time units,
duration and interpolation. Implement deterministic transform evaluation and local
playback. Preserve authored sources and record review decisions separately.
Film/pose extraction is excluded, with future plugin adoption deferred.

Tests: endpoint/midpoint transforms, invalid timing and targets, repeated evaluation,
unchanged source geometry and review-state transitions. Proposed module:
`tests/test_motion_review.py`. Exit: numerical tests and explicit playback evidence
satisfy the new authored-motion story. The old extraction story is retired.

### 4. Make acceptance evidence inspectable

Owner: Quinn Avery. Use evidence from increments 1–3; this report can begin in
parallel with their implementation but cannot declare them complete in advance.

Implement a typed local report keyed by story and criterion, source revision/hash,
check command, exit result, artifact references, and evidence type. Model opinions
are advisory. Required failures or missing/unrun checks prevent completion.
Human review may report visual findings but cannot erase deterministic failures.

Tests: data-driven pass/fail/missing/unrun/stale matrices and a real failed local
subprocess. Proposed module: `tests/test_acceptance_report.py`.

Exit: verdicts are derived from observed evidence and the frozen criteria;
partial evidence is plainly distinguishable from complete acceptance.

### 5. Track readiness without another runtime

Owner: Enid. Depends on increment 4.

Map stable stories to personas, dependencies, criteria and reports. Add a small
local summary command only if needed to avoid manual status drift. Validate
unknown references and evidence freshness. Do not build an agent scheduler.

Tests: missing owner/story/criterion, dependency errors, source changed after a
passing run, failed verification and mixed completed/pending work. Proposed
module: `tests/test_story_status.py`.

Exit: summary matches underlying reports and cannot label stale or incomplete
work finished. Update this plan and the relevant stories from actual evidence.

## Commands and evidence discipline

Current baseline and regression gate:

```bash
./run_checks.sh
```

Focused existing checks (after installing `.[dev,docs]`):

```bash
.venv/bin/python -m pytest -q tests/test_parameterized_assets.py tests/test_asset_commands.py tests/test_waxworks_smoke.py
.venv/bin/python -m pytest -q tests/test_scene_objects_doctests.py tests/test_container_mesh.py
.venv/bin/python -m pytest -q tests/test_local_execution.py
```

Add new offline tests to the existing pytest discovery and run `./run_checks.sh`
after each functional increment. Keep browser work separately
invocable and document their exact command when implemented. Never advertise
proposed test files as existing runnable checks.

For each criterion record the executed command, result, tested code revision/hash,
and relevant artifacts under `build/acceptance/<run>/`. Record unrun checks with
reasons. A fixed test count is not the acceptance target; the criterion-to-evidence
mapping is. No commit, push, or publication is part of this plan.

## Asset-pack delivery increment

[Mina builds an attributed pack](requirements/stories/librarian-builds-attributed-asset-pack.md)
is implemented for six container meshes. `tests/test_asset_pack.py` checks decoded
GLB geometry, normals, PBR values, source definitions, licensing, hashes, optional
OBJ, deterministic ZIPs and injected builder selection at 12/64 segments. Installed
wheel smoke builds a pack outside the checkout. Full Khronos validation and
third-party visual comparison remain unrun; procedural texture baking is pending.

## Native renderer increment

[Fangore selects a native renderer](requirements/stories/developer-selects-native-renderer.md)
tracks Config substitution, deterministic CPU output and bounded failures in
`tests/test_native_rendering.py`. The user-run M5 Max study passed Metal execution
and parity; broader scenes, memory measurement and visual acceptance remain incomplete; use `scripts/render_study.py --metal` on a
process with GPU access. Current scope is constant-surface inspection.

## First official scene

[Harlan builds Scene 001](requirements/stories/modeller-builds-first-reference-scene.md)
uses specific product references and a local source-led mesh/material/rig build.
Local tests and generated GIF/GLB evidence are described in the scene brief.
Native optical rendering and final visual acceptance remain pending.

## Production reliability and shared weather (2026-12-13)

| Story / criteria | Implementation | Evidence | Open acceptance |
| --- | --- | --- | --- |
| `producer_recovers_film_render` 1–2 | Content identities, frame receipts, explicit private resume command | `tests/test_production_checkpoints.py`; real Metal recovery study | Legacy runs intentionally not adopted |
| `producer_recovers_film_render` 3–4 | Fail-closed image gate, drained cancellation, atomic verified MP4 delivery | Private `test_sequence.py`; watcher recovery study | Full-film musical/visual review remains distinct |
| `producer_recovers_film_render` 5 | Representative pairs and diagnostic pass timings | Ten-frame paired Metal study, exact parity | Low-overhead hardware counters and general backend promotion |
| `animator_shares_weather_state` all foundation criteria | Immutable weather timeline and explicit dependency keys | `tests/test_weather_timeline.py`, cache tests | Scene binding, material wetness, GPU/ray geometry parity and demonstration |

See [production-led milestones](release-milestones.md) and the
[measurement record](research/2026-12-13-dependable-rendering-study.md).

## Production source management

`librarian_manages_production_sources` criteria 1–8 now cover PROD-01–10:
initialization/private default, CLI round trips, reference permalink/cache policy,
portable source resolution, Config substitution and refusal paths. Public tests
are in `tests/test_production_management.py` and `tests/test_operator_commands.py`.
The 13 private copied-source checks passed imports, CLI startup and identical Metal
shader generation after relocation. They do not establish full-render portability.
Private dependencies and caches still block real public moves; neither source moved.

## Feature story coverage audit — 2026-12-13

The explicit inventory is `requirements/story-coverage.json`; the normal pytest
gate checks every active normative requirement ID and every story file. This is
coverage, not a retroactive acceptance claim or automated evidence-freshness system.

| Gap found | Story coverage added or extended | Evidence and remaining limits |
| --- | --- | --- |
| Mandatory private initialization, reference cache, portable paths | Mina: `librarian_manages_production_sources`, criteria 6–8 | Public CLI/API tests and private copied-source study; user-intent policy remains review-enforced |
| Mesh hierarchy, continuous lathe and shared glass optics | Harlan: `modeller_builds_optical_meshes` | Model/lathe/dielectric tests; full hierarchy and visual optics remain partial |
| Material baking and manual asset releases | Mina: `librarian_builds_attributed_asset_pack`, criteria 5–6 | Decoded maps/UV/pack tests; importer appearance and release dispatch are separate |
| Public object/material galleries | Dace: `artist_inspects_public_galleries` | Gallery coverage/data tests; visual and future rig-animation review open |
| Executable docs, production cards and QR handoff | Mina: `reader_inspects_production_documentation` | Documentation/API/URL gate; final video QR scan and live deployment separate |
| Research-led releases and story coverage | Enid: `planner_tracks_feature_acceptance`, criteria 4–6 | Coverage gate with negative cases; RF experiments/demo acceptance remain planned |

Cross-cutting licensing, local execution, private workspace and verification
requirements map to existing librarian/operator/integration/reviewer stories.
The index excludes only the requirements README and archived newsroom context;
active no-import behaviour maps through WX-05. Planned source-revision, lineage,
motion and acceptance-report stories stay planned rather than being marked done.

For every feature PR: identify selected persona and story IDs, list changed
requirement IDs/criteria, link actual evidence, and state remaining gaps. Code-only
behaviour changes still require this semantic review even if the structural index
has no new IDs to detect. No automatic publisher or scheduler is introduced.

## Shared application actions — 2026-12-13

DEV-10 and Fangore's ACTION-1–5 now define the test boundary. Existing pyiv CLI
commands delegate to constructor-injected AssetActions, GeneratorActions,
ProjectActions, OperatorActions and InfoActions. SceneActions exposes actual mesh,
look-adjacent optics, weather and bounded renderer work; FrameActions opens verified
frame-session actions. No action parses a Waxworks command namespace or captures
terminal output to manufacture a result.

`tests/test_action_acceptance.py` is the shared story-level suite. It exercises:

- Harlan/Dace: original asset variants, unchanged source definitions, real look
  overrides and invalid-parameter rejection.
- Fangore: persisted guidance/completion across fresh hosts and cancellation.
- Mina: private initialization, reference caches, guarded public/private moves,
  original-byte preservation, real GLB packs and failed-build preservation.
- Pete: offline preview artifacts and recovery of actual rendered PNG frames
  without accepting corrupt content or changed run identity.
- Harlan/Peter: real mesh output, glass absorption, seekable weather and bounded
  CPU render cancellation through the selected renderer.
- Dace/Enid: actual object/material gallery output and structural coverage errors.

`tests/test_action_adapters.py` proves Config-selected actions reach both callers
and rejects CLI injection of domain services. Existing public-service numerical
and filesystem tests remain unit/component checks; existing CLI tests cover parsing,
formatting and compatibility. `action-coverage.json` inventories each action method,
its stories, evidence and limitations; `tests/test_action_coverage.py` gates drift.

The local documentation/distribution/all-checks actions run their real external
verification gate, outside pytest recursion. Private production and optional Metal
study dispatch remain compatibility bridges with separate opt-in hardware evidence;
no full-film GPU execution is claimed by headless tests. Source revision/lineage,
motion authoring and structured acceptance-report capabilities remain planned.

## Cross-project artifact exchange

`librarian_exchanges_production_artifacts` covers HAND-01–04 through
ProjectActions record/export/verify/consume/inspect and receipt-aware validation.
`tests/test_production_handoffs.py` exercises score → camera → spatial mix, offline
receipts, corruption, identity reuse, clocks, coordinates and unsafe paths.
Publication snapshots and project-generated cards remain follow-up work. Schema
checks do not establish listening quality or physical correctness.

Local Riverbed interoperability evidence (2026-12-13): Submediant's current
production-projects worktree verifier accepted Waxworks' native three-root
camera/layout/contact export. Waxworks imported the existing 216-second spatial
master with SHA-256 `b4882b02297706d29feda68fcb08afc7794f2a7e8e081b260e95e1dbf243f770`
and validated its saved receipt after the temporary producer payload was removed.
The study used an isolated build workspace and preserved accepted production
sources. It did not render or remix media. Local report:
`build/riverbed-handoff-interop.json`; this is separately run evidence, not a CI
dependency or a claim that the peer changes have been released.

## Shared build and maintained-input policy

PROD-11–12 extend librarian_manages_production_sources: the shared build-path
action is stable across visibility changes and creates no output. Build-scoped
dependencies are rejected. Missing build output does not warn or invalidate
sources; declared imported payloads are hashed and must exist. Action acceptance
covers move/reuse, deletion of the entire build tree, corruption/missing inputs
and unsafe paths. Rebuilding each legacy renderer from scratch remains separate
from this metadata/relocation evidence. Rebuild Riverbed's spatial master
from Submediant project sources before playback or muxing. Keep it out of Git.


### Primitive blockout criterion31: jaw back-cut continuation

Uses the existing shared AssetActions.bisect_mesh and evaluated-surface pipeline.
Public component coverage remains tests/test_mesh_bisect.py and
 tests/test_subdivision.py. The private Remnant tutorial-jaw-back-v001 edition
reconstructs and verifies its pinned parent, checks retained surface/membership
correspondence, cap normals, GLB and full browser draws against348s/350s source
frames. Private receipts, source annotation uncertainty and aesthetic review
remain separate from the public gate; no later sphere cut or CSG is implied.

Clay Strips criterion66 adds the explicit-frame single-dab operation and optional
rounded-square/Gaussian heads through the existing sculpt action/CLI. Evidence:
`tests/test_clay_strips.py` and original synthetic warmed/held-out external numeric
fixtures. Private per-dab sampling, reference interpretation, mesh-resolution
qualification and artist likeness are distinct; no whole-course, Dyntopo or
historical source parity follows.


### Primitive blockout criterion67: supplied-direction inward shells

MESH-39 introduces a captured fixed-outer shell over one triangle/quad disk,
explicit outward directions, appended inner IDs, closed rim and static solid
qualification. AssetActions.evaluate_shell executes the real CPU operation.
tests/test_mesh_inward_shell.py contains17 action/component cases, including
planar/radial geometry, immutable capture, named-set add/remove collisions,
rotated mirror and GLB delivery, invalid and crossing fields, thickness,
topology and budgets/cancellation. CLI adapter, automatic normals, generalized
Solidify and GPU remain explicit gaps. Private eye placement, crease choices,
inter-part contacts and tutorial likeness are separate visual evidence.

### Exact triangle-clearance repair (MESH-33, criterion45)

The neutral near-parallel nonshared reproducer fails before the internal bounded
clearance certificate. Predicate/collapse/pucker component checks pass42cases
after it; the private exact motivating pair passes at its unchanged tolerance.
Strict dyadic thresholds, crossings/overlaps/touching and cancellation are covered.
Full repository checks and complete private input/local-repair outcomes are
recorded separately; no accepted character correction follows from this evidence.
See `docs/adr/2026-12-28-exact-triangle-clearance.md`.

### Explicit source-edge collapse targeting (MESH-33, criterion45)

Optional fixed source pairs are available through functional mesh/action/kernel
and JSON CLI. Omitted selection retains legacy kernel invocation; empty is a
validated identity. Targets never inherit deleted endpoints or substitute shorter
neighbors.22collapse regressions (66combined surface/predicate cases) cover red
pre-feature controls, actual edge choice, request capture/bounds, inadmissibility,
legacy/incorrect injected kernels, cancellation, CLI and verified memberships.
Explicit-call postconditions replay eligibility and per-step safety, geometry,
face ancestry, survivor/deletion maps and memberships within the cumulative budget.
Private exact-edge qualification, sections and visual repair acceptance remain
separate; a rejected target is not automatic permission for another operation.
See `docs/adr/2026-12-28-explicit-collapse-edge-targeting.md`.

### Ordered projected edge flips (MESH-40, criterion67)

Expose an exact ordered current-edge executor through mesh, injected action and
CLI. Keep coordinates/IDs/sets and counts, protect explicit edges and face slots,
record two-parent composed ancestry, and qualify closed input/output solids.
Original regressions include invalid3D output despite convex projection,
ancestry storage failure, inserted-diagonal requests and injected-result replay.
The private regional study separately freezes chart supports and defect clusters;
its failed chin and successful cheek evidence cannot be inferred from core tests.
See `docs/adr/2026-12-29-explicit-projected-edge-flips.md`.


### Production units and layout (RENDER-07–10)

`producer_previews_production_units` now has constructor-injected `UnitActions`,
strict unit/layout contracts, explicit pinned local codec assembly, the `units`
CLI and an idle adapter with a per-level unit → render → layout barrier.
`tests/test_production_units.py` exercises source clocks, exact cut order, edit
reuse, corruption, cancellation and two preview tiers with a deterministic codec.
This is independent of private production rendering and artistic acceptance;
production-owned renderers must publish verified RGB PNG receipts.

## Private atmosphere generation integration

`producer_previews_production_units` criterion7 has a private Remnant prototype.
Ten focused lifecycle/HTTP tests, a verified native-history export, actual codec
pilot and generation/rollback studies are production evidence, separate from the
core action suite. Full production preview progress and acceptance remain in the
private handoff. See [publication decision](adr/2026-12-29-private-bake-generations.md).
Shared particle/water formats and public bake actions remain future work.
