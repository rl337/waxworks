# Enid: development planner workflow

| Field | Value |
| --- | --- |
| id | `planner_tracks_feature_acceptance` |
| persona | `enid` — Enid |
| role | Development planner |

## Narrative

As Enid, I want to see which stories are implemented and which still lack evidence, so I can plan the next change without mistaking partial work for completion. I review each story’s owner, dependencies, acceptance criteria, and latest results; when verification fails, I keep that work open and identify the next bounded correction.

## Acceptance criteria

- PLANNER_TRACKS_FEATURE_ACCEPTANCE-1: Every scoped story has a stable persona, acceptance criteria, dependencies, and evidence status.
- PLANNER_TRACKS_FEATURE_ACCEPTANCE-2: Failed/unrun checks cannot be summarised as complete; stale evidence is identified.
- PLANNER_TRACKS_FEATURE_ACCEPTANCE-3: The plan is usable locally without introducing another scheduler or agent service.

## Current status

This documentation supplies the initial plan; automatic evidence freshness and status aggregation are future work.

## Planned implementation

Use the story catalog and acceptance report as the source; add a small local status command only after those contracts exist.

## Verification plan

Validate missing IDs, dependency references, stale source hashes, failed runs, and summary status. Proposed test: tests/test_story_status.py.

Proposed test files above do not exist yet. See the [ordered plan](../../story-implementation-plan.md) and [persona catalogue](../../personas.md).
