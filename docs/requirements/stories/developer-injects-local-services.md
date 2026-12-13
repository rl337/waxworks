# Fangore: integration developer workflow

| Field | Value |
| --- | --- |
| id | `developer_injects_local_services` |
| persona | `fangore` — Fangore |
| role | Integration developer |

## Narrative

As Fangore, I want to extend Waxworks through supported Config bindings, so my application can use its own asset catalog without modifying library internals. I bind a small custom catalog, run a local recipe through guidance to completion, and confirm that a missing asset is rejected using that same catalog.

## Acceptance criteria

- DEVELOPER_INJECTS_LOCAL_SERVICES-1: A bound custom catalog reaches the recipe through constructor injection.
- DEVELOPER_INJECTS_LOCAL_SERVICES-2: Allowed assets compile; missing assets fail with actionable errors.
- DEVELOPER_INJECTS_LOCAL_SERVICES-3: A run can be resumed by a newly constructed host using the same store and produces the expected manifest.

## Current status

Catalog rebinding and local recipes are tested; fresh-host persistence/resume is not yet proven by the current tests.

## Planned implementation

Preserve WaxworksConfig and constructor injection; add acceptance coverage before changing code, then fix only observed persistence or wiring failures.

## Verification plan

Extend tests/test_local_execution.py with a nonempty custom catalog and fresh-host start/resume; exercise the public CLI in separate processes for persistence.

Proposed test files above do not exist yet. See the [ordered plan](../../story-implementation-plan.md) and [persona catalogue](../../personas.md).

## Shared application actions

As Fangore, I want the CLI and story tests to call the same application actions,
so tests exercise the workflow users actually receive. I replace collaborators
through Config without parsing terminal output or constructing command objects.

- ACTION-1: Constructor-injected actions expose typed application operations and
  return domain values/results; they do not read argparse state or print CLI output.
- ACTION-2: CLI commands only parse/convert arguments, call actions and format
  results/errors; services and workflow decisions live behind actions.
- ACTION-3: Story acceptance walks invoke real actions, use temporary artifacts,
  assert outcomes and failure preservation, and clean up. Direct service tests
  remain unit/component checks; CLI tests check adapters and compatibility.
- ACTION-4: Each implemented story capability maps to a real action and acceptance
  evidence. Planned capabilities remain explicit gaps, never placeholder actions.
- ACTION-5: Config substitution reaches both CLI and action tests, including a
  fresh-host durable guidance/resume walk. Action/API/CLI docs stay in sync.

Action evidence: `tests/test_action_acceptance.py`, `tests/test_action_adapters.py`,
`tests/test_action_coverage.py`. CLI parsing checks and public-service unit tests
remain supporting evidence. Complete capabilities and limits are inventoried in
`../action-coverage.json`; planned features have no fake action implementation.
