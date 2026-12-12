# Fangore selects a local renderer

- ID: `developer_selects_native_renderer`
- Persona: `fangore` — Fangore
- Role: Rendering integration developer

As Fangore, I want to select a local CPU or macOS GPU renderer through Config,
so the application consumes the same mesh, look and image contract on each backend.
I begin with a constant-surface sphere study, choose a backend, render a PNG, and
inspect its provenance and timing. If the device is inaccessible or work exceeds
my budget, I receive an explicit failure rather than an undisclosed fallback.

## Acceptance

1. Default Config selects Metal; an explicit Python override reaches RenderService
   through constructor injection. WebGL remains scoped to browser previews.
2. CPU output is deterministic, uses the authored camera/material, and exposes
   checkerboard transmission in glass and amber. Source objects are preserved.
3. Invalid geometry, unsupported features, cancellation and work/time limits fail
   without returning a partial image. Resubmitting a corrected request succeeds.
4. Metal renders the identical request using local GPU work; record cold/warm
   setup, preparation, upload, completed GPU work, readback and encoding.
5. Compare 128×128 glass, amber and steel studies: mean channel error <=1 byte,
   <=1% of channels differ by >8; CPU/cold GPU <=30s and warm GPU <=5s.
   Review images separately. No production speed claim follows from these budgets.

## Evidence

Implementation: `src/waxworks/rendering/`, `WaxworksConfig.get_renderer_class`.
Offline evidence: `tests/test_native_rendering.py` (criteria 1–3).
Real-device evidence: `.venv/bin/python scripts/render_study.py --metal` writes
PNGs and a report under `build/render-study/`. The user-terminal M5 Max run passed
18 samples, including criterion 4 and the study parity/timing portion of 5.
The restricted agent process still cannot enumerate the device.
The report marks visual review pending and peak-memory measurement absent.
These gaps are not waived by passing offline tests. Delete only generated study
outputs when cleaning up; source inputs are never modified.
