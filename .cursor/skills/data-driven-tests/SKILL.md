---
name: data-driven-tests
description: Grow test coverage with parametrized case tables or declarative fixtures. Use when tests share setup and differ by inputs/outcomes, or when converting near-duplicate tests.
---

# Data-driven tests

Adapted from MechaHarness `.cursor/skills/data-driven-tests/SKILL.md`.

Prefer one interpreter and many cases. Use the lightest representation:

| Cases | Representation |
| --- | --- |
| Flat inputs and expected outcomes | Tuple/frozen dataclass rows with pytest parametrization |
| Nested, multi-phase, or many editable scenarios | JSON fixtures plus a shared support interpreter |
| Unique wiring or invariant | A focused named test |

Waxworks examples: `tests/fixtures/parameterized_assets/`,
`tests/support/parameterized_asset_cases.py`, and `tests/test_parameterized_assets.py`.
Give cases stable IDs, verify uniqueness/nonempty discovery, and report failures
with the case ID. Never branch on a particular case ID inside the interpreter.
Call public APIs and assert outcomes; the interpreter must not duplicate production
logic. Use scripts/modes as data when useful rather than executable Python in JSON.

Meta-object knobs belong in deterministic object doctests, executed by
`tests/test_scene_objects_doctests.py`; do not make a fixture per shader/light knob.
Tie acceptance changes to an owning [user story](../user-stories/SKILL.md).
