---
name: user-stories
description: Write persona stories that connect Waxworks user goals, public CLI/API actions, implementation, and executable acceptance evidence. Use before implementing any feature, including API, CLI, rendering, performance, workflow, documentation or publication, and when reviewing feature coverage.
---

# User stories

Adapted from MechaHarness `.cursor/skills/user-stories/SKILL.md`.
Requirements: `docs/requirements/development-workflow.md` (DEV-01–DEV-03, DEV-07–DEV-09).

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

## Coverage gate

Before coding, identify the selected persona, user outcome, requirement IDs and
observable criteria. Reuse a story for the same outcome; write a distinct story
for a different one. Update docs/requirements/story-coverage.json with explicit
requirement IDs, story/persona identity, real evidence paths and known limits.
Do not use wildcard ranges or invent test files to satisfy coverage. Run
`python scripts/check_story_coverage.py` and `./run_checks.sh`; pytest includes
negative checks for missing requirements, stories, personas, criteria and evidence.

Review changed behaviour semantically as well: the gate cannot tell whether a
criterion actually describes an implementation. Record affected story/requirement
IDs and criterion-level evidence in the PR. Keep policy obligations, automated
checks, private studies, visual review and planned work distinct. Adding a story
retroactively documents coverage; it does not retroactively prove acceptance.

Under DEV-10, map implemented capabilities to real application actions shared with
the CLI. Put story acceptance through those actions, not directly through services
or subprocess parsers. Service unit tests and CLI adapter tests supplement the
story walks. Update docs/requirements/action-coverage.json; leave future capability
rows explicitly planned rather than introducing fake or unimplemented actions.
