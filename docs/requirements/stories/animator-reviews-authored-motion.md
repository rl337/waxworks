# Peter Docteur authors and reviews motion

| Field | Value |
| --- | --- |
| id | `animator_reviews_authored_motion` |
| persona | `peter_docteur` — Peter Docteur |
| role | Animation director |

## Narrative

As Peter Docteur, I want to animate original procedural assets with explicit
transforms and timing, so I can build a performance from scratch. I author a
motion clip, inspect deterministic playback, revise a candidate without changing
my approved source, and record my review decision.

## Acceptance criteria

- ANIMATOR_REVIEWS_AUTHORED_MOTION-1: Clips identify their target placements,
  time units, duration and interpolation; invalid targets and timing fail explicitly.
- ANIMATOR_REVIEWS_AUTHORED_MOTION-2: Evaluating the same clip at the same time
  gives the same transforms without modifying the source geometry or motion.
- ANIMATOR_REVIEWS_AUTHORED_MOTION-3: Endpoint and intermediate playback match
  authored timing; review requires an explicit decision, not merely passing tests.

## Current status and implementation plan

Not implemented. Define typed motion clips and tracks, a deterministic evaluator,
and local playback. Preserve constructor injection and separate authoring from
rendering. Film/pose extraction is outside core scope; no plugin system is implied.

## Verification plan

Proposed `tests/test_motion_review.py`: public API tests for endpoint/midpoint
transforms, invalid timing/targets, repeatability, source preservation and explicit
review transitions. Add playback evidence separately from numerical tests.

This replaces retired story `animator_reviews_extracted_motion` following the
scope change; its old criteria are not considered satisfied by the replacement.
See the [plan](../../story-implementation-plan.md) and [personas](../../personas.md).
