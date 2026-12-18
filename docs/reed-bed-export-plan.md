# Reed Bed export plan

Picture delivery and remaining checks for the [mastering and delivery design](adr/2026-12-17-video-mastering.md).
The [picture cues](reed-bed-cues.csv) cover frames 0 through 5,471 at 24/1 fps.
The full film runs 228 seconds. Keep the production timeline authoritative.

## Silent picture workflow

Install the repository environment and `scripts/gallery-requirements.txt`.
From the checkout with the active preview cache, run any of these commands.

```sh
python scripts/reed_master.py audit youtube --hdr
python scripts/reed_master.py encode threads --proof --start 3792 --stop 3864
python scripts/reed_master.py encode instagram --proof --exposure -0.25
python scripts/reed_master.py encode youtube --hdr
```

The default edits are listed below. Frame ranges are absolute and stop-exclusive.
Audit groups missing, stale, SDR-derived or undersized sources. Encoding reads
current EXRs, checks hashes and header values, applies the authored portrait
crop, then grades linear Rec.709 D65. Full portrait and YouTube require 2160p
sources. HD requires at least 1080p. Only proofs allow upscaling. Neither
mode uses fallback stills, MP4s, quality badges or provisional audio.

Adjust `--exposure` in stops, `--contrast` about 18% grey, `--saturation`,
`--shoulder` for the start of highlight roll-off and `--sharpen` for output
detail. SDR uses limited-range Rec.709 H.264. YouTube `--hdr` requires
scene-linear inputs and maps diffuse white to 0.25 before Rec.2020 HLG
encoding in 10-bit HEVC. The painted weather key retains extended values
before conversion with its existing power curve. Its lighting and atmosphere
masks remain 8-bit. Check the resident CUDA path on hardware and review
the grade on an HDR display before approving it.

Each revision stores `masters/<edition>/picture.mp4` and `receipt.json`.
The receipt records source hashes, look, framing, decoded stream checks and
per-frame review flags. Inspect possible holds, black frames, clipping,
exposure changes, discontinuities, fast movement, rapid portrait pans and
the full-film loop seam by eye. The motion estimate uses a small luma proxy.
Subject visibility and intentional lightning flashes need editorial judgement.
The decoder checks every timestamp, frame count, duration, progressive scan,
colour tags, range metadata, codec and dimensions. Publication to the cache
requires the chosen sources to remain current. Increment the recipe version
when changing the transform or encoding algorithm.

### Lightning exposure

The master meters the opening storm through frame 911 by default. It reads
linear RGB after framing and before the static look. The base EXRs, shutter,
night adaptation and preview watcher are unchanged. The last flash can finish
recovering across the cut into growth. The remainder of the film uses the
authored lighting.

```sh
python scripts/reed_master.py encode threads --proof --start 385 --stop 433
python scripts/reed_master.py encode threads --proof --start 385 --stop 433 --no-auto-exposure
python scripts/reed_master.py encode youtube --hdr --ae-hdr-limit 0.75 --ae-recovery 20
```

The default log meter weights the 99.9th percentile at 75% and mean luminance
at 25%. A rise exceeding 0.35 stops above the preceding six-frame median
triggers compensation. The first two frames retain their exposure, then the
response eases in over four frames, holds for two and recovers over 18.
Overlapping responses take the strongest reduction. SDR is limited to 1.5
stops and HLG to 0.85. The delay preserves the initial peak, so use the
highlight shoulder to control that peak separately.

Use `--ae-region LEFT TOP RIGHT BOTTOM` with normalised crop coordinates.
See `--help` for weights, threshold, sensitivity, durations and limits.
Durations use the 24 fps production clock. Audit includes up to 31 preceding
frames for storm clips. Missing or stale history blocks automatic metering.
The receipt separates these inputs in `source.pre_roll` and records
`source.auto_exposure` and absolute frame adjustments in `source.exposure_ev`.
Changing response settings produces another edition from the same sources.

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
shutter requires a render. Use FFmpeg for final encoding and an independent PyAV
decode for validation.

## 4. Review and deliver

Use the five names in `waxworks.production.delivery.ExportTarget`.
Prepare two edits and three output sizes. Share files when encoding and
validation requirements agree.

| Targets | Edit | Size |
| --- | --- | --- |
| `youtube` | Full film, 3:48 | 3840 × 2160 |
| `linkedin`, `threads` | Full film, 3:48 | 1920 × 1080 |
| `instagram`, `tiktok` | Pollination excerpt, 0:40 | 1080 × 1920 |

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
