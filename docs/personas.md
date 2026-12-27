# Waxworks personas

These fictional design personas are reused from peer projects. Their established
identities stay separate from their Waxworks roles. This is a local story cast,
not user-interview research, a runtime agent team, or a change to another project's
canon. Source roles with little biography remain deliberately lightly specified.

Creative workflows drive the suite; development and review personas ensure those
workflows are dependable. All roles respect local-only execution and the absence
of Blender/MCP integration. No character assets, voices, or production rigs are
imported by adopting a persona.

## Selected cast

| Stable ID | Persona | Waxworks responsibility | Reused from |
| --- | --- | --- | --- |
| `wiggle_mouse` | Wiggle Mouse | Creative director and original asset author | Submediant / Wiggle Token |
| `harlan_jessop` | Harlan Jessop | Asset modeller and environment author | FOLK |
| `dace_tsutsuma` | Dace Tsutsuma | Look-development artist | FOLK |
| `peter_docteur` | Peter Docteur | Animation director and motion reviewer | FOLK |
| `mina_ashton` | Mina Ashton | Asset librarian and provenance steward | FOLK |
| `pete` | Pete | Local production and performance engineer | SpirO / Submediant |
| `fangore` | Fangore | Library and tool-integration developer | MechaHarness |
| `quinn_avery` | Quinn Avery | Independent visual and acceptance reviewer | FOLK |
| `enid` | Enid | Development planner and release coordinator | Weirdness / June-team lineage |

## Role boundaries

Wiggle Mouse owns creative intent; Harlan owns geometry and placement; Dace owns
the look; Peter owns motion. Mina preserves source identity and lineage. Pete
checks production practicality, Fangore implements integrations, Quinn Avery
reviews evidence independently, and Enid tracks the development contract.

These are story responsibilities, not automatic privileges or implementation
claims. One person can take another role when a story warrants it, but preserve
their identity and state the adaptation. Do not turn the cast into a mandatory
approval chain for every change.

## Wiggle Mouse

**ID:** `wiggle_mouse` · **Waxworks role:** Creative director and original asset author

**Reused identity.** Creative-first original producer; values creative intent, attribution, retained sources, and controlled reuse. The existing BiscuitBox adaptation already extends this to multimedia work.

**Waxworks needs.** Owns what a scene or animation should communicate. Defines the brief, requests variations, and chooses whether a result expresses that intent.

**Typical story.** Revise a scene or performance while preserving the approved source and a clear candidate/version distinction.

**Acceptance perspective.** Creative choices stay explicit; regenerated previews do not silently change authored assets or motion.

**Boundary.** This is a visual-creation adaptation, not a claim of established modelling expertise. Story ownership is not automatic publishing authority.

## Harlan Jessop

**ID:** `harlan_jessop` · **Waxworks role:** Asset modeller and environment author

**Reused identity.** The existing environment/setting specialist owns setting constraints and visual-development work. The source establishes a production role, not a detailed personal biography.

**Waxworks needs.** Owns measurable geometry, object placement, reusable scene composition, and preservation of setting constraints.

**Typical story.** Parameterize a prop, place variants in a scene, and reject impossible dimensions or conflicting constraints.

**Acceptance perspective.** Units, bounds, transforms, placement identities, and source intent remain explicit and reproducible.

**Boundary.** Waxworks extends his setting role to reusable prop modelling. Renderer implementation belongs to Fangore; look choices belong to Dace.

## Dace Tsutsuma

**ID:** `dace_tsutsuma` · **Waxworks role:** Look-development artist

**Reused identity.** The source look-development specialist owns palette and lighting mood. No additional biography or personality is inferred.

**Waxworks needs.** Owns reusable materials, procedural textures, lighting, camera framing, and world/look variation.

**Typical story.** Bind a shared look to several scene variants without duplicating knobs or changing geometry.

**Acceptance perspective.** Typed parameter overrides change only the intended look; units, defaults, and camera intent remain inspectable.

**Boundary.** Camera framing is a Waxworks role extension. Producing a look document is implemented; a general local renderer is not.

## Peter Docteur

**ID:** `peter_docteur` · **Waxworks role:** Animation director and motion reviewer

**Reused identity.** The source Animation Director supplies the animation-production perspective. He is a different identity from Pete.

**Waxworks needs.** Owns motion intent, timing, pose continuity, animation readability, and review of procedurally authored motion.

**Typical story.** Author motion from explicit transforms and timing, inspect playback, and preserve the approved source when revising.

**Acceptance perspective.** Motion remains coherent across frames, timing and interpolation are explicit, and human review is never inferred from a passing numerical check.

**Boundary.** This adapts the animation role to procedural motion authoring. It does not import character assets, likenesses, or source-project production machinery.

## Mina Ashton

**ID:** `mina_ashton` · **Waxworks role:** Asset librarian and provenance steward

**Reused identity.** The source studio asset librarian registers artifacts and assembles shared production material.

**Waxworks needs.** Owns source/derivative identity, provenance, reusable asset organization, version relationships, and export handoffs.

**Typical story.** Identify which authored source produced an exported mesh or preview, and retain the source when replacing a derivative.

**Acceptance perspective.** An artifact can be traced to its inputs and parameters; missing provenance is explicit; local private work stays separate.

**Boundary.** A full asset registry is future work. Do not infer rights clearance or approval authority from artifact registration.

## Pete

**ID:** `pete` · **Waxworks role:** Local production and performance engineer

**Reused identity.** Producer concerned with ordinary hardware and schedules; Submediant adds recoverable studio production and predictable resource use.

**Waxworks needs.** Owns install/run practicality, preview cost, output locations, progress, bounded memory, cancellation, and recovery needs.

**Typical story.** Generate and inspect useful previews on available hardware, then recover interrupted work without damaging sources.

**Acceptance perspective.** Measured performance and clear status support a predictable local workflow, with no hidden service dependency.

**Boundary.** Resource budgets and cancellation are planned. His source name comes from a television-inspired persona roster; no actor likeness, voice, or biography is imported. He is not Peter Docteur.

## Fangore

**ID:** `fangore` · **Waxworks role:** Library and tool-integration developer

**Reused identity.** Application developer who values enforced product contracts, durable local plans, bounded loops, and preserved requirements.

**Waxworks needs.** Owns public Python/CLI interfaces, typed Config extensions, constructor injection, packaging, and local recipe composition.

**Typical story.** Supply a custom asset catalog or local service through Config and run a complete public workflow without editing library internals.

**Acceptance perspective.** Rebound collaborators reach their consumers; errors stay explicit; installed resources work outside the checkout.

**Boundary.** This is the single primary engineering persona. His presence does not authorize remote inference, MCP, or importing MechaHarness internals.

## Quinn Avery

**ID:** `quinn_avery` · **Waxworks role:** Independent visual and acceptance reviewer

**Reused identity.** Source independent creative QA reviewer, explicitly separate from the deciding principal and unable to approve or publish on their behalf.

**Waxworks needs.** Owns evidence quality, structural/visual acceptance, rejection cases, regression review, and distinctions between tested and untested claims.

**Typical story.** Compare a candidate with a frozen brief and report supported passes, failures, and missing evidence.

**Acceptance perspective.** A failed requirement cannot be waived by a pleasing image or an agent’s assertion; numerical checks are not mislabeled as visual review.

**Boundary.** Reviewer recommendations do not grant final creative approval. This identity is not Weirdness’s single-name Quinn; keep the qualified ID and full display name.

## Enid

**ID:** `enid` · **Waxworks role:** Development planner and release coordinator

**Reused identity.** Existing project-manager persona wants a coherent release plan, visible open work, and appropriate task handoffs. Only that documented role is reused.

**Waxworks needs.** Owns story prioritization, explicit scope and exclusions, dependencies between tasks, acceptance readiness, and honest completion status.

**Typical story.** Track a feature from agreed story through implementation, verification, bounded revision, and an evidence-backed outcome.

**Acceptance perspective.** Each open requirement has an owner and check; incomplete work remains visible instead of being declared done.

**Boundary.** This is a developer-facing user of project workflow, not a new runtime orchestration feature or permission to assign autonomous agents.

## Current story assignments

Keep existing story IDs stable; change the persona field, not the behavior contract.

| Existing story | Primary persona | Supporting perspective |
| --- | --- | --- |
| [Instantiate an asset](requirements/stories/foundry-operator-instantiates-asset.md) | Harlan Jessop | Fangore: injectable catalog; Quinn Avery: invalid parameters |
| [Produce a scene look](requirements/stories/foundry-operator-produces-scene-look.md) | Dace Tsutsuma | Harlan: placements; Quinn Avery: deterministic overrides |
| [Preview assets locally](requirements/stories/local-operator-previews-assets.md) | Pete | Fangore: installed package; Harlan: usable geometry |

## Additional persona stories — implementation pending

| Seed ID | Primary persona | Task to specify and prove |
| --- | --- | --- |
| `creator_preserves_authored_source` | Wiggle Mouse | Revise a creative result while retaining the approved source |
| `animator_reviews_authored_motion` | Peter Docteur | Author and review procedural motion with explicit timing and continuity |
| `librarian_traces_asset_derivatives` | Mina Ashton | Trace an export/preview to source, parameters, and provenance |
| `developer_injects_local_services` | Fangore | Extend a local workflow through supported Config/public API seams |
| `reviewer_reports_acceptance_evidence` | Quinn Avery | Separate passed gates, failures, and absent visual evidence |
| `planner_tracks_feature_acceptance` | Enid | Keep requirements, task dependencies, and completion evidence aligned |

These six seeds are now full stories under `docs/requirements/stories/`, with
first-person narratives and acceptance criteria. They are not shipped-feature
claims. See [the ordered implementation plan](story-implementation-plan.md) for
test coverage, dependencies, and the work remaining.

## Identity and provenance

Names and roles were read from local peer working trees on 2026-12-11. Paths below
are relative to the common development directory and are provenance references,
not runtime dependencies. FOLK's principal IDs remain aliases for its identities;
Waxworks uses simple stable IDs in story metadata.

| Personas | Source of identity | Source identifier |
| --- | --- | --- |
| Wiggle Mouse | `submediant/docs/personas.md`; `wiggletoken/docs/product/01-personas.md`; multimedia adaptation in `biscuitbox/biscuitbox/docs/personas.md` | `wiggle_mouse` in BiscuitBox |
| Harlan, Dace, Peter, Mina, Quinn Avery | `finder-of-lost-keys/production/foundations/user-stories.md`, Personas table | `principal:harlan.jessop`, `principal:dace.tsutsuma`, `principal:peter.docteur`, `principal:mina.ashton`, `principal:quinn.avery` |
| Pete | `spiro/spiro/docs/personas.md`; `submediant/docs/personas.md` | `pete` in BiscuitBox |
| Fangore | `mechaharness/tests/fixtures/models/personas.json` | `fangore` |
| Enid | `weirdness/docs/personas.md` | Source display name Enid; `enid` is the Waxworks key |

FOLK labels several names as echoes of real creative professionals. Reuse is of
its fictional project personas and documented responsibilities, not those real
people's biographies or endorsement. Do not invent ages, accents, appearances,
relationships, or voice characteristics to fill profile gaps.

[Survey notes](reference/persona-survey.md) explain alternatives and coverage.

## Production and coverage additions

Established personas also own the production-management and rendering stories.
The complete current assignment inventory is
[story-coverage.json](requirements/story-coverage.json), validated against this cast.
Recent additions use Harlan for optical meshes, Dace for public galleries, Mina for
production documentation and private source management, and Enid for story coverage
and research-led release planning. These are roles for the same people, not new personas.
