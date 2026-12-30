# Waxworks agent guide

Waxworks is a local-only modelling, rendering, and animation suite. Reusable
Python code is migrated; rendering and animation execution will be developed
here from a fresh design. Do not reintroduce Blender integration, MCP servers,
remote provider defaults, or legacy newsroom assets.

## Read first

Read `.cursor/rules/`, the relevant `docs/requirements/`, and `docs/personas.md`
when writing stories. Use the established persona ID plus a story-specific role. Inspect working-tree
changes before editing. `docs/migration.md` records migration scope and exclusions;
`docs/roadmap.md` distinguishes implemented behavior from future work.

## Entry points and architecture

- CLI adapters and story acceptance tests share constructor-injected application
  actions in `src/waxworks/actions/`. Actions execute real work and return values;
  CLI adapters parse/format only. Service tests are unit/component evidence.
  Keep action-to-story coverage explicit under DEV-10.

- `waxworks` → `waxworks.cli:cli`, through pyiv `CommandRunner` and `WaxworksConfig`.
- `src/waxworks/assets/`: typed physical definitions, placement, validated parameter
  binding, manifests, and meta objects. Keep these injector-agnostic.
- Textures, shaders, lights, cameras, and worlds are Python objects composed into
  `SceneLook`, never dummy mesh assets or string registries. Document knobs on the
  objects with deterministic doctests.
- `WaxworksConfig` binds services; collaborators use constructor injection.
  Override Config hooks for implementations; do not build global registries,
  service locators, lazy Config caches, or Settings provider bags.
- `waxworks.parameterized_asset`: a local MechaHarness recipe that pauses for
  caller guidance and compiles a manifest. Default inference fails explicitly.
- `mesh_preview/` provides procedural geometry and local preview tools.
  Author meshes and motion from scratch. Film/pose extraction is outside core scope;
  any future adoption belongs in a separately evaluated plugin.

## Project workflows

Every new feature starts with a selected-persona story and observable acceptance
criteria before implementation. Extend the matching story for fixes/refactors.
Update docs/requirements/story-coverage.json, requirement IDs, evidence and explicit
gaps in the same PR. Include story/requirement IDs in its description. The coverage
gate checks traceability, not feature acceptance; never label unrun evidence passed.

Initialize every new creative production with `waxworks projects init` before
writing its sources; validate the scaffold, then work within it. Default to private.
Use `--visibility public` only on the user's explicit instruction for that production.
Keep downloaded reference media out of both repositories: record manifest permalinks
and purposes, and cache downloads under outer `build/references/<production-id>/`.
Continue existing registered productions in place. See PROD-08 in
`docs/requirements/production-management.md` and the production-management workflow.

| Skill under `.cursor/skills/` | Use |
| --- | --- |
| `user-stories` | Persona narrative, acceptance contract, implementation/test traceability |
| `acceptance-tests` | Observable end-to-end evidence, failure and resume paths |
| `data-driven-tests` | Small case tables or JSON fixture matrices |
| `di-config-ownership` | Typed bindings, constructor injection, Config extensions |
| `development-lifecycle` | Discover, contract, plan, implement, verify, diagnose, revise, accept |
| `agentic-recipes` | Typed local graph templates with story-backed behavior |
| `project-docs` | Keep references, guides, requirements, and README consistent |
| `write-requirements` | Durable requirements and matching workflow updates |
| `parameterized-assets` | Asset definitions, meta objects, scenes, and game manifests |
| `reference-led-visual-improvement` | Direct high-quality internet evidence, attributed library entries and matched comparisons before visual changes to objects or systems |
| `blender-tutorial-equivalence` | Required before Blender tutorial operations: interpret UI/tool semantics, reuse or qualify an equivalent Waxworks capability, and maintain the scoped tool map |
| `anatomy-physiology-development` | Coupled body construction, species research, regional acceptance and upkeep of docs/anatomy-modelling.md and production body guides |
| `production-management` | Register, validate and explicitly move production sources; Git stays manual |
| `production-rendering` | Film preflight, matching-quality benchmarks, overnight jobs, resume, soundtrack verification and source editions |
| `docker-dev-workflow` | Optional isolated execution when useful |

The story/testing/DI/lifecycle guidance is adapted from the sibling MechaHarness
project. Its internal story-sync tooling is not installed here; use the actual
Waxworks story documents and tests. See `docs/requirements/development-workflow.md`.

Public/private productions share `build/productions/<stable-id>/` through the
project build-path resolver. Outputs are disposable and cannot be source
manifest dependencies. Required non-media handoff inputs belong in maintained
sources with hashes or verified receipts. See PROD-11–12; cold-cache source
validation must not trigger a render or download.

## Verification and artifacts

Run `./run_checks.sh` after functional or public documentation changes. CI uses the same entrypoint on PRs
into main. Use Python 3.12 and pinned direct development dependencies. Default
checks are local and require no graphics application or network inference.

Keep tests deterministic. Exercise public commands and outcomes; do not mirror
implementation branches in assertions. Test doubles belong in Config bindings.
Distinguish checked behavior, untested integrations, and incomplete acceptance.

Keep new local creative sources under `local-assets/` (entirely ignored),
with independent Git history and only explicitly authorized private remotes. Preserve existing `projects/`
paths. See `docs/requirements/asset-workspaces.md`. Generated outputs and run
state under ignored `build/`; credentials under ignored `.env/`. Shared source
assets need provenance and redistribution rights. Never copy legacy archive
assets, virtual environments, generated media, or credentials into tracked source.

Preserve units, coordinate conventions, timing, seeds, and provenance. Future
scene work must use bounded operations, checkpoints, cancellation, explicit
render budgets, and both structural and visual review. Record consequential
decisions under `docs/adr/`. Preserve unrelated user work. Commit or publish only
within the user's requested scope.

## Public documentation contract

Read `docs/requirements/documentation.md`. Keep third-party API and action
contracts in source docstrings readable through `python -m pydoc`; include
parameters, results, errors, units and side effects where applicable. Add
deterministic executable examples for public behavior. Maintain the curated
Sphinx reference and API/URL fixtures when exposing new contracts. CLI help is
generated from the actual parser. The full check entrypoint runs source and
guide doctests, example artifact checks, strict builds and local link validation.
Install `.[dev,docs]` for checks. Never treat a docs-only change as exempt from
the publication gate. Publish only the curated `docs/sphinx/` site.

## Execution and licensing standards

Follow `docs/requirements/rendering-performance.md`: Python first; add C kernels
for measured interpreter bottlenecks and prefer local GPU rendering behind typed
constructor-injected interfaces. Compare identical inputs with declared tolerances
and measured end-to-end budgets; report fallback and unsupported capabilities.
Follow `docs/requirements/licensing.md`: software is MIT; original project creative
assets are CC BY 4.0. Preserve third-party terms and per-asset attribution.

## Mesh modelling boundary

Read `docs/requirements/mesh-object-model.md`. Waxworks owns explicit meshes and
subdivision surfaces, and may evaluate deferred CSG under MESH-23's clean-mesh
and MESH-24's economical topology/source paint and normal contract. CSG remains
planned until implemented and qualified; do not implicitly
import Efficio or a CAD runtime. Prefer semantic inheritance, polymorphic
mesh construction and typed parameters over public helper dispatchers. Compose
owned parts; keep numerical helpers internal. The documented hierarchy is a target
until migration tests demonstrate it is implemented.

When otherwise equally suitable modelling choices satisfy the user's requirements
and existing contracts, prefer documented Blender behavior under MESH-25. Declare
the operation's reference version and record intentional deviations. This guides
semantics, not UI/runtime integration or automatic changes to delivered defaults.

Keep rendered sound out of Git. Rebuild from Submediant project sources into
`build/productions/<stable-id>/`. Retain source scores and provenance.
