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

## 7. Dated platform capability inventory — 2026-12-17

Scope: organic video upload and playback, not paid advertising or live streaming. The published API contract is useful for reproducible exports, but can differ from app/web uploads and from actual playback renditions. Accepted resolution/codec is not a promise of preserved playback resolution, bitrate, colour or HDR. Treat each feature as documented, experimental, or unknown; refresh this dated inventory and record the publishing surface/API version when choosing profiles. No uploads or playback tests were performed for this inventory.

### YouTube

- General accepted format list: MOV, MPEG-1, MPEG-2, MPEG-4, MP4, MPG, AVI, WMV, MPEG-PS, FLV, 3GPP, WebM, DNxHR, ProRes, CineForm, HEVC (H.265). This is YouTube's mixed container/codec list, not an exhaustive Cartesian product.
- SDR baseline: MP4/H.264 High, progressive, 4:2:0, variable bitrate, closed GOP, CABAC, two successive B-frames, fast-start, no edit lists. Rec.709 transfer, primaries and matrix; YouTube converts full range to limited range. Use actual matching tags.
- Resolution: published SDR recommendations span 360p, 480p, 720p, 1080p, 1440p, 2160p (UHD/4K) and 4320p (8K). Common native cadences 24/25/30/48/50/60 fps, other rates accepted. 16:9 standard landscape; square and vertical also accepted. Verified accounts can upload up to 256 GB or 12 hours, whichever is reached first; unverified accounts have shorter limits. Squares/verticals up to 3 minutes qualify as Shorts under current classification rules.
- Audio: AAC-LC, Opus or Eclipsa Audio; 48 kHz; stereo, 5.1 and supported immersive audio options. Published target rates stereo 384 kbps, 5.1 512 kbps, Eclipsa 128 kbps per channel.
- HDR: documented 10/12-bit Rec.2020 primaries/nonconstant-luminance matrix with PQ or HLG (Rec.2100). HDR help lists 720p through 2160p, while the upload bitrate guidance also lists 8K HDR; test 8K explicitly rather than assuming every device supports it. Cadences 23.976/24/25/29.97/30/48/50/59.94/60. Tested containers MOV/MP4/MKV; preferred VP9 Profile 2, AV1, HEVC; ProRes 422/4444, DNxHR HQX and 10-bit H.264 also documented. For PQ provide ST 2086 plus MaxCLL/MaxFALL where available; HDR10+ dynamic metadata optional. HDR playback on capable displays with platform-generated SDR fallback. Do not assume Dolby Vision preservation or that all HDR properties survive transcoding.
- Additional documented outputs: interactive 180°/360° VR, rectangular stereoscopic 3D, VR180 and stereoscopic 360°, with appropriate projection/stereo metadata; spatial audio for VR/360. Treat these as separate authored projection/layout profiles, not simply a crop of an ordinary beauty pass. Verify combinations (HDR+VR etc.) independently.

| Upload resolution | SDR 24–30 fps Mbps | SDR 48–60 fps Mbps | HDR 24–30 fps Mbps | HDR 48–60 fps Mbps |
| --- | ---: | ---: | ---: | ---: |
| 720p | 5 | 7.5 | 6.5 | 9.5 |
| 1080p | 8 | 12 | 10 | 15 |
| 1440p | 16 | 24 | 20 | 30 |
| 2160p | 35–45 | 53–68 | 44–56 | 66–85 |
| 4320p | 80–160 | 120–240 | 100–200 | 150–300 |

These are upload recommendations, not playback rates or strict limits. Sources: [file types](https://support.google.com/youtube/troubleshooter/2888402), [encoding](https://support.google.com/youtube/answer/1722171), [HDR](https://support.google.com/youtube/answer/7126552), [upload limits](https://support.google.com/youtube/answer/71673), [Shorts](https://support.google.com/youtube/answer/15424877), [VR](https://support.google.com/youtube/answer/6178631), [3D](https://support.google.com/youtube/answer/7278886), [spatial audio](https://support.google.com/youtube/answer/6395969).

### TikTok

- Content Posting API media specification (updated Dec 16, 2026): MP4 preferred, MOV or WebM alternatives; H.264 preferred, HEVC/H.265, VP8 or VP9 accepted; 23–60 fps; each dimension 360–4096 px; 4 GB cap; up to 10 minutes subject to creator-specific 3/5/10-minute allowances (query current creator info).
- A 3840x2160 or 2160x3840 upload fits documented dimensions; native 4K playback is not established by this rule. Vertical 1080x1920 is the proposed safe baseline, not an API requirement. Use H.264 MP4, progressive 4:2:0 Rec.709, AAC-LC stereo 48 kHz as the initial engineering candidate, not a claim that the API mandates each item.
- No official HDR input transfer/bit-depth/metadata or guaranteed HDR playback specification found in the API guide. HDR-capable playback has been reported, but treat HEVC Main10 PQ/HLG as opt-in experiments and keep the separate SDR master. No promise of Dolby Vision, HDR10+, multichannel, or interactive 360 playback.
- Native app and API duration/size limits may differ. Source: [TikTok media requirements](https://developers.tiktok.com/docs/en/content-posting-api-media-requirements).

### Instagram

- Current IG User Media Reels API: MP4/MOV fast-start without edit lists; AVC/H.264 or HEVC/H.265, progressive 4:2:0 closed GOP; 23–60 fps; width <=1920 px, width:height 0.01:1–10:1, vertical 9:16 preferred. VBR <=25 Mbps; AAC mono/stereo <=48 kHz, 128 kbps; 3 seconds–15 minutes, 300 MB maximum. The size cap is tighter than Meta's older Postman example (1 GB); use the current endpoint reference and recheck. Stories share video codec settings, with 0.1:1–10:1 ratio, 3–60 seconds and 100 MB cap.
- HDR playback/upload is documented on Reels, including PQ and HLG source formats and device-specific SDR fallbacks. Meta also announced Dolby Vision and ambient viewing environment (amve) metadata preservation for Instagram on iOS in November 2025, using HEVC Main10 phone inputs. Do not assume generic API uploads or every device preserve this metadata. Dolby Vision authoring requires correct metadata/tooling; do not synthesize or falsely tag it.
- Recommended profiles: 1080x1920 SDR Reel; separate HEVC Main10 HLG/PQ HDR experiment with verified app/API route. Explicit Stories edition if needed. No guarantee of 4K output simply because a tall upload fits width limits.
- Sources: [IG User Media](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media), [HDR Reels](https://engineering.fb.com/2023/07/17/video-engineering/hdr-video-reels-meta/), [Dolby Vision on Instagram iOS](https://engineering.fb.com/2025/11/17/ios/enhancing-hdr-on-instagram-for-ios-with-dolby-vision/).

### Facebook

- Consumer creation flow now treats video uploads as Reels and allows landscape (16:9), vertical (9:16) and square (1:1) at different lengths. This does not remove technical limits or imply parity with the Page API.
- Page Reels API: MP4 preferred; 9:16, 1080x1920 recommended, minimum 540x960, fixed 24–60 fps, progressive 4:2:0, closed GOP 2–5 seconds; AVC/H.264 and HEVC/H.265 with VP9/AV1 also accepted. AAC-LC stereo 48 kHz, >=128 kbps; 3–90 seconds (Page Story <=60 seconds). Page route's current reference does not specify a general max bitrate/file size. Older Meta format list additionally includes 3g2, 3gp, 3gpp, asf, avi, dat, divx, dv, f4v, flv, m2ts, m4v, mkv, mod, mov, mp4, mpe, mpeg, mpeg4, mpg, mts, nsv, ogm, ogv, qt, tod, ts, vob and wmv, but validate against chosen route and current spec rather than target obsolete containers.
- True HDR Reels playback documented, including device-specific SDR fallback; validate PQ/HLG input and playback on selected upload route. Meta's 2025 Dolby Vision announcement is specifically Instagram iOS, not a Facebook Dolby Vision guarantee. No universal confirmed 4K/8K playback contract in cited current Reels API. Do not assume interactive 360 support for the organic Reels route.
- Proposed full landscape SDR master through consumer uploader plus separate 1080x1920 Page Reel cut (<=90 sec if API); HDR variant experimental until route/device confirmed.
- Sources: [Page Reels API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing), [consumer Reels creation](https://z-p4-lookaside.fbsbx.com/business/help/447121939935381), [consumer transition](https://about.fb.com/news/2025/06/making-it-easier-create-videos-facebook/), [Meta format list](https://www.postman.com/meta/facebook/documentation/r56bjfd/facebook-api), [HDR Reels](https://engineering.fb.com/2023/07/17/video-engineering/hdr-video-reels-meta/).

### Threads

- Threads API: MOV/MP4 fast-start/no edit lists, H.264 or HEVC with progressive 4:2:0 closed GOP; 23–60 fps; horizontal width <=1920 px, ratio 0.01:1–10:1 with 9:16 recommended. VBR <=100 Mbps (subject to overall file size); AAC mono/stereo up to 48 kHz at 128 kbps; duration >0 and <=300 seconds, <=1 GB. Third-party tools may enforce narrower limits.
- No documented HDR input signalling or guaranteed HDR playback in the current API overview. HEVC acceptance is not an HDR guarantee. Use 1080x1920 or 1920x1080 SDR as appropriate, test HDR separately before enabling by default. No guarantee of 4K, Dolby Vision or interactive 360 playback.
- Source: [Threads API overview — media specifications](https://developers.facebook.com/documentation/threads/overview), [Threads introduction](https://about.fb.com/news/2023/07/introducing-threads-new-app-text-sharing/).

### Capability-specific implementation priorities

Maintain separate profile IDs per site, publishing route, placement, orientation and dynamic range. Begin with independently configurable SDR H.264/AAC-LC MP4 for all five platforms (Rec.709, progressive, native cadence when compatible, 4:2:0). Add YouTube high-resolution HDR and 180/360/spatial editions first where production sources permit. Then verify Instagram and Facebook HDR, including device/app compatibility; investigate TikTok and Threads HDR only with controlled tests. Do not label an accepted upload as HDR/4K playback success. Use a supported playback route and record actual rendition properties, colour shifts and perceptual results. Respect manual-upload vs publishing API limits, including account capabilities. Do not silently trim, crop, resize or drop audio channels when validation fails; report the reason and require configured alternative editions.

For bounded file sizes, derive an average bitrate budget from duration, audio and mux overhead in addition to maximum VBR caps. E.g., a four-minute Instagram API Reel with a 300 MB ceiling has a total theoretical average of 10 Mbps before overhead; reserve margin and verify actual file size. Do not simply encode at the advertised 25 Mbps instantaneous limit. Keep the original full-quality render for independent mastering.


## References

- [OpenEXR technical introduction](https://openexr.com/en/latest/TechnicalIntroduction.html) — floating point, metadata, multi-channel frames.
- [OpenEXR test images](https://openexr.com/en/latest/test_images/index.html) — extra channel names/conventions must be defined by the producer.
- [FFmpeg filter documentation](https://ffmpeg.org/ffmpeg-filters.html) — supported filters, motion estimation, colour/precision considerations.
- [YouTube upload encoding recommendations](https://support.google.com/youtube/answer/1722171) — SDR colour signalling, native cadence and recommended delivery encoding.
- [YouTube HDR requirements](https://support.google.com/youtube/answer/7126552) — PQ/HLG, colour signalling, HDR metadata and SDR conversion.
- [Netflix VMAF](https://github.com/Netflix/vmaf) — perceptual quality evaluation; use appropriate references/models and qualify limitations.

External references are starting points, not proof of implementation or platform performance.
