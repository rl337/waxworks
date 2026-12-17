# Video mastering and platform-specific delivery

Date: 2026-12-17  
Status: Proposed — design direction agreed; implementation, measurements and visual acceptance pending.

## Context and decision

Waxworks already authors lighting, camera motion, physical shutter integration and production timelines. Submediant supplies the authored score. The next capability is delivery mastering: transforming a finished render into independently tunable masters for social platforms, mobile screens, televisions and other displays. Rendering a production again simply to change its saturation, output colour space or encoding is wasteful.

Preserve the full scene-linear lighting result and sufficient ancillary data to support optional motion-aware processing. Separate rendering (including physical motion blur), mastering and delivery encoding. Use FFmpeg for supported conventional filters and encoding; use Waxworks-owned preprocessing only where renderer knowledge or precision requires it. A production can define and version multiple masters without changing its authored timeline or underlying render. No automatic uploading or publication is implied.

This is an implementation-agent handoff, not a claim that any of these new features already exist. Reconcile it with the current local production and preview watcher before implementing. See [production rendering](../requirements/production-rendering.md), [production management](../requirements/production-management.md), [performance](../requirements/rendering-performance.md) and [roadmap](../roadmap.md). Preserve the RENDER-01–06 gates and PROD-11–12 cache/source boundary.

## 1. Render frame contract

Archive one authoritative scene-linear image sequence at a selected render resolution and frame cadence. Prefer losslessly compressed OpenEXR with RGB (and alpha where needed), floating-point precision and declared colour primaries/white point. Evaluate half versus full float against real scene range, underflow, overflow and error; retain full float where required. High values above nominal white must survive export without clamping, irreversible tone mapping or display gamma. For example, linear intensities 0.1, 1 and 15 must remain distinguishable. Physically computed relative radiance is not automatically calibrated display luminance: use a documented exposure/reference-white mapping when mastering HDR. Retain render-time exposure or exposure intent explicitly, not by undocumented pixel modification.

Use a versioned frame/sequence manifest (initial proposal: JSON) plus optional typed image channels. Frame-global metadata is distinct from dense per-pixel data:

| Data | Proposed representation | Purpose |
| --- | --- | --- |
| Sequence ID, source hashes, renderer/backend, settings, seeds | JSON manifest | Provenance, cache identity and reproducibility |
| Frame index, rational frame rate/timebase, presentation timestamp, shutter open/close and temporal sample weights | JSON, integer ticks or rational seconds | Timing, protection of existing shutter integration |
| Image dimensions, linear primaries/white point, transfer, alpha association and exposure | JSON/EXR metadata | Unambiguous colour and coordinate interpretation |
| Camera view/projection at relevant sample times | JSON, documented coordinate conventions and units | Reprojection and disocclusion handling |
| Beauty RGB(A) | EXR float/half, lossless compression | Required source image |
| Depth | Optional float channel in metres, document camera-space Z vs ray distance, invalid/background sentinel | History rejection and reprojection |
| Motion vectors | Optional signed float X/Y channels, full-resolution pixel displacement, define direction and sample time, pixel centre and axis conventions | Forward/backward reprojection of moving content |
| Surface/object identity and validity | Optional integer ID and validity masks | Reject unrelated surfaces, cuts or invalid correspondence |
| Coverage/opacity, sampling variance and sample count | Optional typed channels, document normalization and estimator | Distinguish subpixel/mixed surfaces and random noise from genuine motion |

Channel names, schemas, units and conventions are to be frozen and validated during implementation, not assumed to be industry-standard names. Explicitly flag missing channels and invalid, transparent, reflective, volumetric or motion-blurred/mixed pixels: a single depth or vector may not describe all contributing surfaces at those pixels. Use conservative rejection or optional richer representations only when justified. Frame-global camera motion alone cannot describe deformation (e.g. a bumblebee's wing). Do not infer confidence purely from metadata availability.

Preserve the authored shutter integration: do not replace current production subframe sampling, average display-encoded samples, or simulate an extra shutter in the default mastering pass. Existing flattened images can support SDR delivery but cannot reconstruct clipped HDR highlights. Older cached runs must be identified by their actual capabilities.

## 2. Rendering cost and preview watcher

Capture inexpensive frame metadata and retain the existing linear beauty buffer before display conversion by default where supported. Optional auxiliary channels must be individually selectable and declared in the job. Reuse first-hit, motion, accumulation or variance information already computed during tracing where feasible; never assume the metadata is free. Extra buffers, readback, synchronization, compression, I/O and potentially extra geometry passes have costs. A full float 4K (3840 x 2160) RGB frame is about 95 MiB before compression; a two-component full-float vector field adds about 63 MiB. Measure actual compression and filesystem impact.

Benchmark matched scenes with beauty-only vs each requested channel vs all channels; record render GPU/CPU times, readback, encoding, disk bytes, peak memory, throughput and image parity on supported backends. Include moving geometry, reflection/refraction, DOF and occlusion. Avoid rerendering merely to populate unavailable optional channels unless explicitly requested. Default preview channel tiers after measuring overhead; do not silently sacrifice quality or switch backend.

Integrate with the existing background/idle preview workflow, retaining its current priority and configured 480p/1080p progression:
- Render/cache linear preview frames at configured resolutions, with metadata/capabilities.
- Produce ordinary previews and selected mastering-profile previews from those cached frames when ready.
- Temporal stages schedule their required adjacent frames/windows; do not declare a filtered frame complete while required neighbours are invalid. Handle boundaries and cuts.
- Prioritize interactive rendering and approved production jobs, then idle preview/master work; honor pause, resource limits, cancellation, resume, free-space checks and atomic promotion.

Use shared disposable build paths resolved through existing ProjectActions/ProductionManager mechanisms (conceptually $build/productions/<stable-id>/). Production-authored paths are relative to configured roots such as $build or $project, never embedded machine-absolute paths. Public/private source moves must not change cache identity. No generated frames, video, sound or volatile cache contents in Git; keep recipes, profile sources, compact edition records and hashes. An optional separately managed archival copy of raw master frames is appropriate if remastering without rerendering years later is required; ordinary build caches are disposable.

Render cache keys include source/configuration/backend identity, render resolution, sampling/shutter, colour representation and auxiliary channels. Master/cache keys include input frame receipts, window dependencies, mastering profile and filter versions; encoded output additionally keys on encode/audio parameters and tool versions. Changing saturation, SDR/HDR mapping or delivery codec must not invalidate a matching render cache. Changing an upstream render invalidates dependent masters only. Validate hashes, completeness and format before reuse.

## 3. Modular mastering pipeline

Use ordered, typed, non-destructive modifiers configured per production/delivery profile, behind constructor-injected services. A Python reference path is preferred initially; justify native/GPU work with matched-quality profiling. Record each modifier's domain (scene-linear, display-linear, perceptual/encoded), precision and input/output requirements. Order is a starting point, not a rigid rule for algorithms with different domains:

1. **Validate and normalize inputs**: verify scene-linear interpretation, timing, frame receipts and alpha handling. No lossy intermediate files.
2. **Temporal cleanup (optional)**: reproject motion-compensated history and reject inconsistent depth, surface, colour, validity and cuts. Reduce stochastic noise and residual shimmering only; preserve authored shutter blur, moving geometry, lighting changes, fine wing motion and scene transitions. Generic FFmpeg temporal denoising is useful for control comparisons, not a guarantee of motion-aware filtering. Avoid ghost silhouettes, trails and smears from averaging different surfaces. Keep native cadence unless a delivery requirement warrants conversion; prefer renderer subframe data for genuine temporal integration when available.
3. **Spatial processing**: reframe or crop according to an explicit composition/safe-area policy; resize with suitable low-pass filtering (area, bicubic, Lanczos or other measured kernels). Linear-light averaging avoids gamma-domain brightness errors. Compare sharpness, ringing and fine-detail flicker, especially vegetation, wings, water and thin geometry. Respect pixel aspect ratio; avoid creating fictitious detail with upscaling.
4. **Target look**: independently control exposure, contrast curves, black/shadow lift, midtones, highlight roll-off, saturation and local contrast. Preserve creative intent; no blanket saturation increase simply because the destination is YouTube. Apply a deliberate mobile-viewing variant if evidence supports it.
5. **Colour/display transform**: tone-map and gamut-map scene-linear values into the target display range, primaries and transfer function; document reference white and HDR peak assumptions. Avoid unintended clipping or incorrect full/limited-range conversion. Preserve a neutral reference.
6. **Output finishing**: resolution-specific restrained sharpening, optional debanding and appropriate dithering at precision reduction. Dither can consume bitrate; evaluate against real banding and compression. Avoid halos, over-smoothed textures and artificial grain as a universal fix. Apply filters in their appropriate domain.
7. **Delivery**: convert chroma format/bit depth and encode once at the end, tag primaries, transfer, matrix and range to match the actual pixels. Preserve soundtrack identity, timeline origin and A/V synchronization; avoid unrequested audio alteration. Validate streams, timestamps, duration, frame count, metadata and complete decode before atomic promotion.

## 4. Initial profiles

| Profile | Proposed intent |
| --- | --- |
| Reference | Scene-linear EXR sequence, no display look baked in; lossless, reproducible source |
| YouTube SDR landscape | Rec.709 primaries/transfer/matrix, progressive native frame rate, intended dimensions; correctly mapped/tagged range, compatible H.264 MP4 baseline and controlled bitrate/quality |
| YouTube HDR | BT.2020 signalling with PQ or HLG, 10-bit or better, appropriate mastering transform and metadata; verify HDR recognition and SDR fallback separately |
| Mobile social SDR | Independent 9:16, 1:1 or landscape versions as appropriate; explicit reframing and safe areas, mobile readability and tested compression; choose platform-supported resolution, frame rate and codec |
| TV / large screen | Native cadence and appropriate SDR/HDR target; validate gradients, shadow detail, motion and ringing at larger viewing sizes |

MP4 is a container, not a dynamic range definition. An SDR MP4 and an HDR MP4 can derive from the same source sequence. HDR requires a calibrated display transform, supported codec and suitable metadata, not merely an HDR label. Exact platform encoding limits and recommended formats are versioned research inputs; verify current official guidance when implementing or changing profiles.

## 5. Integration boundary

Use FFmpeg/ffprobe for compatible frame I/O, resampling, ordinary colour/filter operations, final encode and inspection. Examples to evaluate include zscale, tonemap, deband, unsharp, hqdn3d and atadenoise. Check installed build capabilities and pixel formats, precision, range and colour tags at each boundary; an implicit conversion can lose HDR or introduce banding. FFmpeg's motion-estimation filters derive vectors or use documented side-data; generic filters do not automatically consume arbitrary EXR motion/depth/ID channels. Do not promise that a JSON sidecar or arbitrary EXR channel will make minterpolate geometry-aware. Implement a Waxworks-side reader and motion-aware preprocessing if justified, then pass the appropriate image sequence/stream to FFmpeg. Test masks/auxiliary streams separately if using filters that accept them. Do not expose a public API until its actual interface and limitations are documented.

## 6. Research, rollout and acceptance

Use established personas to seed implementation stories: Pete (production engineer, bounded cache and mastering workflow), Fangore (injected integrations), Dace (display look), Peter Docteur (motion preservation), Mina (derivative identity and provenance), Quinn Avery (independent evidence). Formalize story IDs, requirement IDs, coverage entries, public action-layer acceptance tests and applicable skill/rule updates before feature implementation, in accordance with AGENTS.md. Do not mark proposed behavior as implemented.

Ordered work:
1. Audit current render buffer/export and idle-preview implementation; measure source range, inspect tone mapping boundaries, freeze schema and build-path conventions. Establish existing behavior and baseline fixtures.
2. Export, validate and recover linear frame packages. Prove values above 1 survive; compare two different SDR looks and HDR outputs from identical source hashes without a renderer invocation. Validate corrupt/missing channels and legacy compatibility. Profile costs before making auxiliary channels default.
3. Build typed mastering profiles, deterministic stages and action/CLI integration. Verify cache invalidation, adjacent-frame dependencies, cancellation and recovery with the real preview workflow. Prove 4K and lower-resolution output, colour metadata, timing and A/V sync.
4. Establish a benchmark reel from available original productions (Reed Bed and Riverbed Resonance candidates), plus synthetic gradients, colour patches, moving edges and known vectors. Include hair/grass, wings, moving clouds, water/caustics, fog, dark/highlight scenes and smooth pans. Compare neutral baseline and prefilter candidates at matched delivery resolution/frame rate. Verify no double shutter blur, ghosting, exposure pumping or frame-to-frame flicker. Record quality/cost tradeoffs, not a claimed universal winning kernel.
5. Run optional controlled private platform experiments only with explicit upload/access authorization and supported playback retrieval. Verify the actual playback rendition, codec, resolution, frame rate and dynamic range; wait for full processing rather than comparing initial low-quality renditions. Use reproducible local encode simulations as controls, not exact replicas of proprietary transcoders. Retain profiles, tool versions, input/output hashes, metrics and comparison frames. Avoid scraping or bypassing platform access controls.
6. Use VMAF/SSIM/PSNR where applicable against aligned, equivalently mastered references; distinguish source-to-master intentional creative changes from encode degradation. Evaluate banding, clipping, chroma shifts, edge/ringing, temporal stability and motion fidelity separately. HDR needs suitable HDR-aware metrics or a documented display transform, not unqualified SDR VMAF. Review actual display sizes, phone daylight/dim use, HDR/SDR display behavior and larger screens. No universal metric thresholds until baseline evidence supports them. Keep numerical gates distinct from human visual approval.

Record findings and explicitly chosen profile parameters in maintained sources, link verified delivery receipts from production cards where applicable, and rerun representative tests when platform behavior changes. No actual render, mastering pipeline implementation, benchmark or upload is performed by this ADR.

## References

- [OpenEXR technical introduction](https://openexr.com/en/latest/TechnicalIntroduction.html) — floating point, metadata, multi-channel frames.
- [OpenEXR test images](https://openexr.com/en/latest/test_images/index.html) — extra channel names/conventions must be defined by the producer.
- [FFmpeg filter documentation](https://ffmpeg.org/ffmpeg-filters.html) — supported filters, motion estimation, colour/precision considerations.
- [YouTube upload encoding recommendations](https://support.google.com/youtube/answer/1722171) — SDR colour signalling, native cadence and recommended delivery encoding.
- [YouTube HDR requirements](https://support.google.com/youtube/answer/7126552) — PQ/HLG, colour signalling, HDR metadata and SDR conversion.
- [Netflix VMAF](https://github.com/Netflix/vmaf) — perceptual quality evaluation; use appropriate references/models and qualify limitations.

External references are starting points, not proof of implementation or platform performance.
