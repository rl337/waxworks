# Reed Bed export plan

Proposed first implementation of the [mastering and delivery design](adr/2026-12-17-video-mastering.md).
The [picture cues](reed-bed-cues.csv) cover frames 0 through 5,471 at 24/1 fps.
The full film runs 228 seconds. Keep the production timeline authoritative.

## 1. Prove the source on 144 frames

Use three two-second windows, starting at 19, 142 and 212 seconds. Check storm
highlights, bee hairs and wings, then falling seeds against fine ground texture.
Add a synthetic linear ramp with known values above 1 and a moving edge.

- Trace each render path from lighting through shutter accumulation to display
  conversion. The lookup in scripts/reed_shutter.py receives quantised samples.
  Capture floats upstream, preserve the authored sample times and weights,
  and apply the display transform only after accumulation. Record unsupported
  paths explicitly. Keep existing MP4 previews usable for editorial review.
- Compare lossless half and full float RGB OpenEXR at 3840×2160. Verify
  unclipped highlights, finite values, gradients and motion against the float
  reference. Measure render, transfer, write and decode time, peak memory and
  bytes per frame. Project storage and transfer for the whole film before
  launching it. Half RGB alone is about 254 GiB uncompressed for 5,472 frames.
- Produce two SDR looks and a diagnostic HDR transform from identical source
  hashes with rendering disabled. Review at speed and at full resolution.
  Stop here for a choice of look, precision and storage budget.

## 2. Make the source resumable

Use the production manager for paths below the configured build root. Keep
recipes in source control and promote approved archives to durable storage
with checksum verification before clearing disposable builds.

Record version, source and settings hashes, backend, seed, colour space,
exposure, camera, frame index, rational timestamps, shutter samples, available
channels and frame checksums. Reject missing, duplicate or corrupt frames.
Interrupt a batch and prove only missing or invalid outputs are regenerated.
Keep current batch sizes, heartbeat monitoring and 480p then 1080p idle order.
Trial linear previews separately with space limits and pause/resume.

## 3. Separate the export decisions

Use shared actions behind the CLI. Keep three independent inputs.

- **Edition** selects picture ranges, crop keyframes and matching audio edits.
- **Look** controls exposure, contrast, highlight roll-off and display transform.
- **Delivery profile** selects route, dimensions, codec, bitrate, colour tags
  and audio format. Recheck route limits before encoding and publishing.

Cache by upstream receipts and the settings of each stage. Changing bitrate
only repeats encoding. A revised score reuses picture. A new camera angle or
shutter requires a render. Use FFmpeg for final encoding and ffprobe plus
decoded-frame checks for validation.

## 4. Review and deliver

| Priority | Edition | Proposed outputs |
| --- | --- | --- |
| 1 | Full film | 3840×2160 Rec.709 SDR for YouTube and large-screen review, 1920×1080 web review |
| 2 | Full film | Separate Facebook landscape and Threads landscape profiles, subject to route validation |
| 3 | Pollination excerpt | 1080×1920 SDR for Instagram Reels, TikTok, Facebook Page Reels and Threads |
| 4 | Experiments | YouTube HDR after display and SDR fallback review. Immersive editions require a separately authored camera render |

Start with progressive 24 fps H.264 4:2:0 MP4 and AAC-LC stereo at 48 kHz.
Keep the lossless Submediant source. Confirm the approved mix revision and
start offset, verify sync against lightning, flower contact and seed return,
and check the decoded ending for drift or padding. At 48 kHz each frame spans
2,000 samples per channel. The full programme spans 10,944,000 per channel.

Try frames [2880, 3840) for a 40-second vertical study. Follow the flower,
flight and landing with explicit framing and safe areas. Review the score
cut separately. If framing fails, try a different edit before re-rendering.

For every output verify duration, cadence, dimensions, colour tags and actual
range, audio sync, file size and playback. Inspect shadow detail, banding,
wing motion and crop continuity. Save a receipt with hashes, tool versions,
profile and review outcome. Upload is a separate approval step.

Defer temporal filtering and extra passes until an observed defect warrants
them. Benchmark depth, motion, IDs and variance independently before adoption.
Test disocclusions and frame boundaries before enabling any temporal pass.
