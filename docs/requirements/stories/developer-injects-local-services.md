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
