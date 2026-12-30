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

6. RENDER-02. A confirmed SparkStation preview can share the watcher with
   one Mac diagnostic. Unknown or mixed workloads retain exclusive access.
   Preserve per-job status, deadlines, logs and cancellation. Verify no
   overlap within a slot and no use of stale preview metadata.

## Implementation and evidence

- Production operator test_slots.py covers admission, timeout and isolation.
  Live dual-device scheduling requires restarting the operator loop.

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


Cold-checkout evidence: neutral temporary production configs exercise real
ProjectConfigs injection and TimelineRenderer command assembly at nondefault
quality/radius values, preserving worker/settings across schedules. Separate
legacy-production checks run when those checkouts exist; absent checkouts are
explicitly unavailable integration evidence, while present malformed checkouts
fail normally. No private production source is required for the shared contract.

The trusted Remnant blocking edition has explicit launcher entries for the maintained
`film-v002/blocking_preview.py`, `film-v003/blocking_preview.py` and
`film-v004/blocking_preview.py` editions under
`local-assets/productions/remnant/editions/`; this
does not authorize arbitrary private scripts. Its CPU inspection preview binds
through the existing TimelineRenderer and shared idle selection. Private
character, remote encoding/recovery and visual review evidence remain in the
production; they are not public renderer or final-film acceptance.
