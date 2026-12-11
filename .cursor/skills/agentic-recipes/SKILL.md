---
name: agentic-recipes
description: Develop local Waxworks GraphTemplate recipes with deterministic structure and story-backed acceptance. Use for recipe IDs, soft points, composition, guidance, and resume behavior.
---

# Agentic recipes

Adapted from MechaHarness `.cursor/skills/agentic-recipes/SKILL.md`.

Use MechaHarness `GraphTemplate`; do not invent another scheduler, executor,
persistence layer, or event bus. Same template version, parameters, and bindings
must produce the same graph. No inference during graph construction.

Declare guidance/policy soft points with meaningful names; compose and namespace
nodes explicitly. Register recipes through `WaxworksConfig.graph_template_classes`.
Use constructor-injected services for local effects. Only local Waxworks recipes
are exposed by default; do not inherit unrelated provider or coding catalogs.

Every recipe needs an owning user story that names its ID and tests the recipe
itself. Preserve I/O contracts and prove guidance/resume/completion and meaningful
failure paths. Current reference: `waxworks.parameterized_asset`,
`tests/test_waxworks_smoke.py`, and the foundry-operator instantiation story.

See [user-stories](../user-stories/SKILL.md),
[acceptance-tests](../acceptance-tests/SKILL.md), and
[di-config-ownership](../di-config-ownership/SKILL.md).
