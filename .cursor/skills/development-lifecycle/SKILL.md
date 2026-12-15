---
name: development-lifecycle
description: Carry a Waxworks change from evidence gathering through acceptance, with preserved invariants and bounded repair. Use for features, migrations, refactors, or multi-step bug fixes.
---

# Development lifecycle

Extracted from MechaHarness's agentic-recipe guidance and the
`gastronomic_guided_development` / `development_acceptance` reference contracts.
See `docs/requirements/development-workflow.md` (DEV-01–DEV-06).

1. **Discover:** inspect the working tree, rules, requirements, relevant source,
   tests, and current behavior. Distinguish found, not found, inconclusive, and failed.
2. **Capture the contract:** record the requested behavior, acceptance evidence,
   scope/exclusions, and working invariants that must survive. Update its user story.
3. **Decompose:** choose small changes and their checks. Keep local-only execution,
   typed meta objects, and constructor injection intact.
4. **Execute:** make scoped edits, preserving unrelated work and editable sources.
5. **Verify:** run targeted checks and `./run_checks.sh`; retain evidence under `build/`.
6. **Diagnose:** classify observed failures and distinguish implementation, environment,
   dependency, and incomplete evidence. Do not substitute model claims for checks.
7. **Revise:** make a bounded correction supported by evidence; rerun affected gates.
   Stop for a real blocker or missing user decision rather than retrying indefinitely.
8. **Accept:** report completed, needs guidance, or failed, with changed behavior,
   verified artifacts, preserved invariants, and remaining gaps. Failed required
   checks cannot be overruled by an advisory reviewer.

These are a development workflow, not an instruction to build another runtime or
import MechaHarness's internal test harness. Commit/push/publication remain subject
to the user's requested scope; this skill does not authorize them.

For render jobs or performance changes, follow
[production rendering](../production-rendering/SKILL.md) alongside this lifecycle.
Capture RENDER-01–06 and PERF-09–11 evidence before adopting an optimisation.
Keep missing resume, profiling and source-rebuild capabilities in the implementation
status rather than presenting newly written requirements as implemented features.

## Story-driven feature gate

Apply DEV-07–09 before implementing any new feature, including internal performance
capabilities and documentation workflows. Select an established persona, write or
extend the observable story criteria, and map the explicit requirement IDs in
`docs/requirements/story-coverage.json`. Use the user-stories workflow. After work,
record criterion-specific evidence and outstanding gaps; include story/requirement
IDs in the PR. Do not equate a complete coverage map with accepted behaviour.

For rendering changes, start with the [backend consistency checklist](../renderer-robustness/SKILL.md) before implementation and repeat it before promotion.
