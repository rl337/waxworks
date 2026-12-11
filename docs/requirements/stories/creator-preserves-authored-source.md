# Wiggle Mouse: original creator workflow

| Field | Value |
| --- | --- |
| id | `creator_preserves_authored_source` |
| persona | `wiggle_mouse` — Wiggle Mouse |
| role | Original creator |

## Narrative

As Wiggle Mouse, I want to revise a scene while retaining my approved original, so experimentation does not erase my creative decisions. I save a source, create a candidate with one changed parameter, inspect the difference, and reject or retain that candidate without silently replacing the original.

## Acceptance criteria

- CREATOR_PRESERVES_AUTHORED_SOURCE-1: Source bytes and identity remain unchanged when a candidate is produced.
- CREATOR_PRESERVES_AUTHORED_SOURCE-2: Candidate records its parent and changed inputs; failed/cancelled generation leaves the approved source usable.
- CREATOR_PRESERVES_AUTHORED_SOURCE-3: Promotion is explicit; rejection does not delete the source.

## Current status

Parameterized compilation is present; revision storage and promotion are not implemented.

## Planned implementation

Add a local revision service through constructor injection; keep sources in projects/ and derivatives under build/.

## Verification plan

Use a temporary project to create, revise, reject, and explicitly promote; compare source hashes and inject an interrupted write. Proposed test: tests/test_asset_revisions.py.

Proposed test files above do not exist yet. See the [ordered plan](../../story-implementation-plan.md) and [persona catalogue](../../personas.md).
