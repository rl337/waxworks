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
