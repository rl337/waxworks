---
name: acceptance-tests
description: Prove Waxworks user stories through local public entry points and observable artifacts. Use for acceptance tests, CLI integration, recipe start/resume, and migration verification.
---

# Acceptance tests

Extracted from MechaHarness user-story guidance and its development-acceptance
contract. Requirements: `docs/requirements/development-workflow.md` (DEV-02–DEV-04).

- Freeze expected outcomes and preserved invariants before implementation.
- Act through the real local CLI or public API; assert output schemas, dimensions,
  artifacts, errors, and state transitions. A successful process exit alone is
  insufficient. Do not reproduce production control flow inside expected values.
- Bind deterministic doubles through Config. Use real local files when filesystem
  packaging/output is the behavior under test. Keep network inference out of tests.
- Test the complete relevant walk: setup, action, caller guidance/resume where used,
  completion evidence, and cleanup. Exercise meaningful rejection/failure paths.
- Reuse fixture matrices for input variants. Keep each story's narrative distinct.
- Run `./run_checks.sh`. Treat host-observed checks as evidence; model opinions may
  inform review but cannot override a failed deterministic gate.
- Report completed, failed, or incomplete/needs-guidance accurately. List untested
  rendering and visual paths separately; no pixel-quality claims from unit tests.

Use [user-stories](../user-stories/SKILL.md) for traceability and
[data-driven-tests](../data-driven-tests/SKILL.md) for fixture structure.

Track criterion-level coverage in `docs/story-implementation-plan.md`. Treat
browser appearance and authored-motion playback evidence as separate gates; passing numerical
tests cannot close those criteria. Keep proposed test paths labelled as proposed.

For production films, apply RENDER-03–06 and PERF-09–11 through
[production rendering](../production-rendering/SKILL.md). Exercise interruption,
resume, truncated-frame replacement, incompatible-manifest rejection and GPU
resource lifetime on short jobs before claiming unattended recovery. Compare
optimisations at matching quality; evaluate quality reductions separately.
Include representative adjacent frames and check soundtrack streams/timing.
Keep numerical parity, full decode and audiovisual review as separate outcomes.
