# Recover a film render and measure its cost

- ID: `producer_recovers_film_render`
- Persona: `pete` — local production engineer
- Supporting perspectives: Quinn Avery (equal-quality evidence), Fangore (reusable contracts)

As Pete, I want an interrupted render to retain trustworthy work, replace damaged
frames and finish with the intended score. I want representative measurements so
I can choose a quality mode and schedule without guessing from the opening shot.

## Acceptance

1. A fresh job pins renderer/scene/reference/audio identities and image settings.
2. An interrupted sequence resumes without rewriting valid completed frames.
   Missing receipts, truncated PNGs and changed content require rerendering;
   changed source, seed or quality refuses reuse. Concurrent writers are excluded.
3. Image gates fail closed before full rendering or delivery. Cancellation drains
   submitted GPU work. A short recovery test cannot authorize a full film.
4. Delivery checks every required PNG, verifies the WAV hash and format, encodes
   atomically, decodes/counts video frames and checks decoded audio duration.
   These mechanical checks do not imply perceptual or musical-sync approval.
5. Normal and diagnostic profiling compare the same representative adjacent frames
   and settings. Reports preserve failed measurements and instrumentation overhead.

## Implementation and evidence

- `src/waxworks/production/`: renderer-independent checkpoint identities, atomic
  persistence, dependency keys and distributions.
- Private rain pipeline: registered `production render-overnight --resume-id`,
  `production recovery-study` and `production reliability-study` commands.
- `tests/test_production_checkpoints.py`: corrupt/partial/mismatched frame recovery,
  identity refusal, cache invalidation and measurement semantics.
- Private `native_pipeline/test_sequence.py`: interruption, real short encoding,
  full decode and gate failure. Metal watcher study records live device evidence.

Old frame-only jobs are not automatically adopted. Retain the original completed
film and its edition; recovery applies to jobs created with verified receipts.

## RENDER-07 · Shot framing

When a producer requests a portrait review, recover the intended subject
from each shot and evaluate framing on the original presentation clock.
Check the worker entrance at frame 3108 in Reed Bed, including a review
starting mid-shot. Reject missing composition keys and out-of-bounds crops.
Verify that landscape pixels remain unchanged in `tests/test_shot_framing.py`.
