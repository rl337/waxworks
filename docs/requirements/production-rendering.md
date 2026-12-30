# Production rendering and delivery

## Motivation and ownership

The first complete rain film exposed gaps between a successful frame study and a
reliable unattended film run. These requirements describe the target contract;
the implementation status below is separate from that contract.

| Owner | Responsibility |
| --- | --- |
| Production CLI / operator | Preflight, queued jobs, progress, cancellation and resume |
| Renderer | Deterministic evaluation, device execution and instrumentation |
| Reviewer | Matching-quality comparisons and separate visual acceptance |
| Scene archivist | Source editions, soundtrack provenance and delivery records |

## Requirements

- **RENDER-01 — One bounded workflow:** Production MUST expose registered pyiv
  subcommands for preflight, validation, benchmark, render/resume and delivery.
  An unattended job MUST run the configured gates before full rendering and
  retain its effective configuration. It MUST declare frame range, resolution,
  quality, deadline and output location; estimate duration from representative
  measurements with uncertainty, not just the opening frame.
- **RENDER-02 — Persistent operator:** The local watcher MUST validate task names
  and typed arguments, launch the registered CLI in a fresh child process per
  job, and retain job IDs, heartbeat, phase, exit status and logs. Newly registered
  commands MUST NOT require restarting the watcher. Arbitrary shell payloads
  MUST NOT be accepted. Verify device access in the worker's execution context;
  an agent process seeing no device does not prove the machine lacks a GPU.
  Limit work to one job per machine. Require positive identification before
  sharing with a preview, and reserve both machines for unknown or mixed work.
- **RENDER-03 — Checkpoints and resume:** Completed frames and progress records
  MUST be written atomically. Resume MUST verify source/configuration hashes and
  completed-frame integrity, reject incompatible checkpoints, and render only
  missing or invalid frames. A partial file MUST NOT count as a completed frame.
  Cancellation MUST preserve complete frames and drain submitted GPU work before
  releasing its resources. Frame retention alone MUST NOT be called resumability.
- **RENDER-04 — Gate policy:** Record pass/fail for every selected frame, ray probe
  and temporal check. Numerical success MUST NOT imply visual acceptance. A job
  MAY try an explicitly configured, less aggressive optimisation after an image
  gate fails at the same quality. It MUST NOT silently reduce quality, change
  backend, retry a cancelled job, or restart a failed full sequence as a new run.
  Runtime/device failures MUST stop with actionable status and preserved evidence.
- **RENDER-05 — Delivery:** Before encoding, verify the expected frame range,
  frame dimensions, ordering and completeness. Preserve the intended soundtrack
  identity, sample rate, onset/offset mapping and duration. Encode to a temporary
  output and promote it only after checking video/audio streams, frame count,
  duration and successful decode. Check audiovisual sync separately; decode
  success alone MUST NOT establish musical synchronization or visual quality.
- **RENDER-06 — Evidence:** Keep immutable run manifests, renderer/shader source
  hashes, seeds, device/backend versions, per-frame timings, quality options,
  validation results and output hashes. Record failures as well as successes.
  Store generated evidence under ignored `build/`; promote compact records into
  a scene edition under ASSET-07. Report unavailable metrics explicitly.

- **RENDER-07 — Production units:** Units MUST retain stable identities, explicit
  source clocks and immutable completed-footage receipts. Quality, dimensions and
  source bytes MUST be verified before assembly; unavailable footage fails closed.
- **RENDER-08 — Render pass:** Concatenate complete unit footage in a declared
  deterministic order for review. The reel is derived output; its absolute offsets
  MUST NOT replace unit-local source selections in the maintained edit.
- **RENDER-09 — Layout pass:** An editable layout MUST identify unit/source ranges
  and final order separately from render identities. Initial equal-rate speed-one
  hard cuts may reject unsupported audio, transitions and retiming explicitly.
  Outputs MUST pin actual consumed source bytes and be promoted only after decode.
- **RENDER-10 — Preview-level barrier:** A unit-based production MUST complete its
  render pass and current layout pass at each quality level before advancing.
  Selection MUST report work without performing it. Layout-only changes MUST
  preserve valid rendered units; cancellation MUST preserve verified sources.

## Acceptance anchors

1. RENDER-01–02: Run a short job through the real watcher/CLI; observe heartbeat,
   child execution, phase transitions and terminal result. A newly registered
   subcommand works without watcher restart; unknown tasks/arguments are rejected.
2. RENDER-03: Interrupt after several frames; resume without rerendering valid
   frames. A truncated frame is replaced; changed scene, shader, seed or sampling
   settings reject reuse. Verify image equality with an uninterrupted short run.
3. RENDER-04: Inject a validation failure, runtime failure and cancellation.
   Only the configured validation failure selects a compatible candidate; no
   failed gate is relabelled as acceptance.
4. RENDER-05: Reject missing frames and wrong audio; verify final streams, count,
   duration and decode. Review scored contact/onset alignment and film transitions.
5. RENDER-06: A reviewer can associate every delivery with exact sources, inputs,
   settings and measurements without relying on a running process or chat history.

## Original film checkpoint — before reliability implementation

The private rain production completed 5,184 frames at Normal/128 with 90
matching-quality image checks and an encoded, decode-checked soundtrack MP4.
Registered CLI jobs, a persistent watcher, atomic frame writes, source snapshots
and bounded GPU work exist. This is production-specific evidence, not proof that
the public renderer supports the entire film pipeline.

The new overnight runner retains frames but requires a new job ID: automatic
resume and its interruption/recovery tests were incomplete at that checkpoint. Dedicated final
stream/frame-count verification, per-pass GPU profiling and full audiovisual
review were also open. The implementation update below supersedes the mechanical
recovery/delivery status; visual and musical-sync acceptance remain separate.

## Out of scope

No automatic publication, scene-source promotion, backend substitution or new
simulation model is implied by a rendering request. Commit/push authorization
continues to follow the user's task scope.

Workflow: [production rendering](../../.cursor/skills/production-rendering/SKILL.md).
Related: [performance](rendering-performance.md), [asset workspaces](asset-workspaces.md),
[validation](validation-and-ci.md).

## Reliability implementation update

New runs use content-hashed frame receipts and immutable identity checks. The
private `render-overnight --resume-id ID` command resumes its selected variant;
legacy runs without receipts are refused. Audio defaults to the archived v5
camera-following WAV, pinned by hash before rendering. Encoding verifies every
frame, decodes/counts delivered video and checks audio format/duration before
promoting the MP4. Musical-sync and visual approval remain separate.

Diagnostic per-pass profiling uses serialized Metal command buffers with preserved
attachments. It must pass paired image checks and report overhead; it is not the
normal production scheduling mode or hardware utilisation telemetry. Native
low-overhead counter sampling remains planned. See the recovery story and
[release milestones](../release-milestones.md) for scope and remaining gates.
