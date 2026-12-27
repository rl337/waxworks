# Requirements

Durable product and technical constraints for agents and humans.

## Requirements

| File | Topic |
|------|-------|
| [Living environments](living-environments.md) | Growth, macro camera, soil, pollinators and retimed delivery |
| [Anatomy and physiology](anatomy-physiology.md) | Regional acceptance and [body construction guide](../anatomy-modelling.md) |
| [`asset-workspaces.md`](./asset-workspaces.md) | Shared objects, local Git production sources, generated outputs |
| [`rendering-performance.md`](./rendering-performance.md) | Python, C acceleration, GPU backends and comparison budgets |
| [`production-rendering.md`](./production-rendering.md) | Bounded film jobs, watcher, checkpoint/resume and soundtrack delivery |
| [`rendering-research-adoption.md`](./rendering-research-adoption.md) | Research scope decisions, ordered features and source/fidelity gates |
| [`licensing.md`](./licensing.md) | MIT software and CC BY 4.0 assets |
| [`asset-packs.md`](./asset-packs.md) | GLB delivery, optional OBJ, source preservation and attribution |
| [`documentation.md`](./documentation.md) | Public API/action docs, executable examples, Pages gate |
| [`requirements-style.md`](./requirements-style.md) | How to write normative requirements |
| [`validation-and-ci.md`](./validation-and-ci.md) | `run_checks`, PR CI, `build/` |
| [`local-env.md`](./local-env.md) | `.env/` secrets and local data |
| [`waxworks-foundry.md`](./waxworks-foundry.md) | Local pyiv CLI, MechaHarness, execution boundaries |
| [`parameterized-assets.md`](./parameterized-assets.md) | Definitions, meta objects (PFA-09–PFA-12), scenes, game manifests |
| [`n14e-newsroom.md`](./n14e-newsroom.md) | Untitled archive — process only |

## Conventions

- One topic per file when possible.
- Prefer **must** / **should** language; assign stable IDs.
- Link architecture notes in `../architecture/` when a requirement implies structure.
- Follow `.cursor/skills/write-requirements/SKILL.md`.

Keep these requirements aligned with Waxworks implementation and its project skills.

See also [development workflow](development-workflow.md).

- [Public object gallery](object-gallery.md): complete coverage and animated rig demonstrations.

- [Mesh object model](mesh-object-model.md): semantic inheritance, parameterization and mesh-only construction.

- [Reference-led scene production](reference-scene-workflow.md): Pass 0 inventory, iterative whole-production research, per-object acceptance, regression checks and Scene 001 optics.

- [Production source management](production-management.md): manifests, validation and explicit public/private moves without Git operations.

## Feature story coverage

Every new feature is story-driven under DEV-07–09. The explicit
[coverage index](story-coverage.json) maps active requirements to selected-persona
stories, evidence paths and limitations. `scripts/check_story_coverage.py` checks
structure and runs through pytest in the standard gate; semantic coverage and
acceptance still require review. See the [audit and implementation plan](../story-implementation-plan.md).

Implemented story workflows share [application actions](action-coverage.json)
between CLI adapters and action acceptance under DEV-10. Direct public-service tests
remain unit/component checks; the action inventory and CLI delegation are also gated.

[Production handoffs](production-handoffs.md) define immutable artifact editions, portable receipts and clock/coordinate mappings shared with Submediant.
