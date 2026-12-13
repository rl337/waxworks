# Dependable rendering: first implementation evidence

## Scope

Preserve the accepted Riverbed Resonance images while adding recovery, delivery
verification and useful attribution. No new optical approximation or reduced
quality is introduced. Normal remains 128 samples and two glass paths.

## Measured study

Apple M5 Max, 960 × 540, ten frames in adjacent pairs at 0, 64, 100, 148 and
212 seconds. All candidates use the same images, seeds and effect budgets.

| Mode | Ten-frame wall time | Result |
| --- | ---: | --- |
| Three in-flight slots | 34.480 s | Pixel-identical to accepted film |
| One in-flight slot | 30.125 s | Pixel-identical to accepted film |
| Serialized pass diagnostics | 37.239 s | Pixel-identical to paired ordinary render |

One slot was 1.145× as fast on this set (12.6% less elapsed time). This is a
bounded measurement, not a whole-film or cross-machine claim. It trades some
cheap-shot throughput for improved glass-heavy throughput. The overnight candidate
uses one slot, still subject to the full matching-quality image gate. The
three-slot implementation remains available for explicit studies.

Diagnostic overhead was 8.0% in aggregate; it varies substantially with scene.
Pass splitting changes scheduling and tile storage, so these measurements must
not be confused with low-overhead native counter sampling. Glass shading dominated
the expensive views; opaque work dominated the inexpensive tin views.

An initial diagnostic run failed image parity because a parameter binding was
not restored across a new render-pass boundary. That result is retained. The
corrected run restores the binding and produces exact pixel parity on all pairs.

Metal command-buffer timestamps are read only after completion, as required by
[Apple's timestamp documentation](https://developer.apple.com/documentation/metal/mtlcommandbuffer/gpuendtime).
Overlapping command-buffer elapsed times can overlap; their sum is not unique GPU
busy time. Native stage-counter sampling is a later improvement; Apple documents
its stage-boundary constraints in
[Sampling GPU data](https://developer.apple.com/documentation/metal/sampling-gpu-data-into-counter-sample-buffers).
GPU wait is not utilisation, and allocated device bytes are not peak system RAM.

## Recovery and delivery

The watcher ran a real Metal cancellation/recovery study. It retained a valid
frame, rejected a deliberately truncated PNG, cancelled with sample work in
flight, drained submissions, resumed and produced four frames identical to the
accepted film. The resulting MP4 passed full video decode/count, dimensions,
frame rate, audio stream format and duration checks. The pinned source was the
v5 camera-following stereo WAV, SHA-256
`b4882b02297706d29feda68fcb08afc7794f2a7e8e081b260e95e1dbf243f770`.

Generated evidence (private local paths):

- `build/benchmarks/dependable-20261213-075653-0bd6ecc7/report.json`
- `build/benchmarks/recovery-20261213-075654-0f81ac41/report.json`
- Failed diagnostic retained at `build/benchmarks/dependable-20261213-075306-95f6c2d3/`

Core deterministic tests cover identity mismatches, missing receipts, corruption,
unchanged-frame preservation, cache dependencies, finite timing distributions and
weather seekability. Private tests also exercise real short FFmpeg delivery and
image-gate rejection. Full musical and visual acceptance remain separate.

## Living environments groundwork

Core weather keys define world XYZ wind in metres/second, rain in mm/hour, cloud
fraction and seconds. The immutable timeline integrates rainfall analytically and
samples seeded spatial gusts without replaying prior frames. Static and
weather-dependent cache domains are explicit. The Reed Bed working brief and
180-second weather source live in the private production workspace. There is no
claim of a fluid solver, material wetness response or GPU vegetation integration.

## Final gate result

The registered overnight command completed its full 90-image gate with the
single-slot candidate, then encoded and verified a four-frame delivery using the
pinned spatial WAV. This was a bounded acceptance run, not a full-film rerender.
Evidence: `build/renders/rain-cave-overnight-20261213-080022-e73f371d/`.

The preserved v5 spatial full-film MP4 was independently decoded again: 5,184
frames, 24 fps, 960 × 540, 216 seconds, with successful audio decode. Evidence:
`build/benchmarks/dependable-full-film-delivery.json`. It remains unchanged.
