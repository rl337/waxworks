Production reliability
======================

The Riverbed Resonance pipeline now has a recovery workflow for new renders.
It remains a private production integration, not a general scene-rendering API.

A completed frame is reusable only when its receipt, content hash and decoded
size match the run identity. Changes to sources, scene, reference images, audio
or quality refuse reuse. Older runs containing only PNGs cannot be adopted
silently. Encoding checks every frame and the soundtrack, then decodes the
result before promoting the temporary MP4.

In the production checkout, the registered commands are::

   waxworks production recovery-study --job-id recovery-check
   waxworks production reliability-study --job-id pass-study
   waxworks production render-overnight --job-id new-render
   waxworks production render-overnight --job-id resume-job --resume-id new-render

The recovery study deliberately interrupts a four-frame delivery, damages one
checkpoint, resumes it and verifies the result. The profiling study compares
representative adjacent frames at matching Normal/128 quality. Its serialized
pass timings are diagnostic: extra pass boundaries and waits have measurable
overhead, and cannot be treated as ordinary production speed or GPU utilisation.

Normal is 128 samples; High is 256. The current gated overnight path accepts
Normal. Full decode, numerical image checks, musical synchronization and visual
acceptance are separate outcomes.

Living environments groundwork
-------------------------------

A deterministic weather timeline is the next shared authoring foundation. It
samples world-space wind, rain and cloud cover at arbitrary times and positions,
with seeded spatial gusts and analytic rainfall accumulation. Scrubbing or
resuming does not require replaying previous weather samples. Material wetness,
GPU vegetation response and dynamic ray-visible geometry are subsequent work.

Units, render pass and layout pass
-----------------------------------

A production unit owns an independent footage clock and a source revision. Units
can represent different cameras, locations or crews. Their declaration order
sets the order in the render-pass reel; clock offsets do not imply a shared
mission epoch or sort the footage.

At each preview level, the unit pipeline completes these stages:

1. The production-owned renderer finishes each unit's RGB PNG sequence and calls
   ``UnitActions.publish_unit`` with ordered paths relative to the run root.
2. The render pass concatenates every declared unit into one review movie.
3. The layout pass selects unit-local frame intervals in the authored cut order
   and produces the final-video preview. Cuts can repeat or reorder footage.
4. Only after both movies verify does the idle adapter advance to the next level.

Author cuts as half-open source intervals: ``start`` is included and ``end`` is
excluded. ``UnitProduction.compile_layout`` reports the equivalent positions in
both the render reel and the final preview. The layout encoder reads verified
original frames, preserving exact cuts without another compression generation.
Editing only the layout reuses the unit footage and the render-pass movie.

The maintained plan uses schema ``waxworks.unit-production/1``. Its fields are
``id``, ``units`` (``id``, ``clock``, ``source_sha256``), ``levels`` (``id``,
``width``, ``height``, ``settings_sha256``), and ``layout`` (``rate``, ``clips``).
Each clip has ``unit``, ``start`` and ``end``. Clocks use the existing
``ArtifactClock`` schema. All rates must match. Source and settings digests must
cover the production's maintained render inputs; assembly does not infer them.

Application code injects ``UnitActions`` and ``MovieEncoder`` through
``WaxworksConfig``. A production can return a ``UnitPreview`` from its existing
``TimelineRenderer.idle_preview`` hook, with a production-owned ``UnitRenderer``.
The producer and assembler run beside the source frames on the same execution
machine. The renderer must stop writing completed sources before publication and
respect the run writer lock while assembly is active. Source-frame recovery
belongs to that renderer. There is no automatic remote transfer or active-project
switch. Existing private timeline adapters remain unchanged.

For already rendered footage, the public CLI calls the same actions::

   waxworks units status plan.json --root build/productions/example/units \
       --encoder /absolute/path/to/ffmpeg --encoder-sha256 SHA256
   waxworks units render-pass plan.json --root build/productions/example/units \
       --encoder /absolute/path/to/ffmpeg --encoder-sha256 SHA256 --height 480
   waxworks units layout-pass plan.json --root build/productions/example/units \
       --encoder /absolute/path/to/ffmpeg --encoder-sha256 SHA256 --height 480

``status`` reads and validates without creating files or encoding. Automatic
selection holds the first unfinished quality level. Explicit assembly commands
operate on the requested available level; layout still requires its render pass.
The initial contract supports forward speed-one hard cuts, matching RGB PNG
sources, silent H.264 MP4 review movies, and a 1080-pixel height ceiling. Shared
queue adapters should use 480/1080 levels. Audio, transitions, mixed frame rates,
retiming and 4K preview levels are rejected rather than inferred.

The default encoder requires Pillow and an explicitly provisioned FFmpeg binary
whose SHA-256 matches the supplied pin. Nothing is downloaded. Assembly checks
source bytes as they are consumed, rechecks source receipts before publication,
then fully decodes the movie, preserves its native presentation timestamps and
checks represented times against the exact frame clock. Shifted or irregular
timelines fail verification.
A completion receipt is published last. Cancellation or a deadline reaps children
and removes temporary movie output; retry restarts encoding from verified frames.
Assembly budgets are at most 120 seconds, so large source sequences may require
an explicitly designed future batching path. A codec double in offline tests is
structural evidence, not a delivered movie or visual acceptance.
