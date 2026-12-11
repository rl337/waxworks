---
name: user-stories
description: Write persona stories that connect Waxworks user goals, public CLI/API actions, implementation, and executable acceptance evidence. Use when adding or changing user-facing behavior or recipes.
---

# User stories

Adapted from MechaHarness `.cursor/skills/user-stories/SKILL.md`.
Requirements: `docs/requirements/development-workflow.md` (DEV-01–DEV-03).

A story is an operational walk, not a capability claim. Record who wants what,
starting local inputs/environment, public commands or API actions, expected
artifacts and observable outcomes, and cleanup. Give each distinct outcome its
own stable story ID and title.

Keep stories in `docs/requirements/stories/`. Include persona, narrative,
implementation modules/recipe IDs, and validation test/fixture paths. Each
changed acceptance path needs a story; branch-level unit tests support it.
Select a stable persona ID from `docs/personas.md`. Keep the person distinct
from their role; reuse existing story IDs. Do not invent biography or import
character assets. Current foundry stories belong to Harlan, Dace, and Pete.

For reusable recipes, name the recipe ID and exercise guidance, completion,
and relevant failure/resume behavior. State what proves success before editing.

MechaHarness uses canonical suite-stage YAML and generated guides. Waxworks does
not have that synchronizer. Do not invoke its absent `tests.stories.commands` or
claim hand-written pages are generated. If a shared story runner is introduced,
choose one authoritative source and add synchronization checks in the same change.

See [acceptance-tests](../acceptance-tests/SKILL.md) and
[data-driven-tests](../data-driven-tests/SKILL.md). Keep public story prose about
the user's task; put module names in implementation and test names in validation.

Write the narrative in the selected person’s first person ("As Harlan, I…").
State observable acceptance criteria separately. Consult `docs/story-implementation-plan.md`
for current evidence; planned tests are not passing tests. Keep stable story IDs.
