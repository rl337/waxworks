# Native scene renderer migration

Status: native offscreen scene backend executes on the Apple M5 Max through the
Terminal watcher. Five corrected 64-sample reference frames have been reviewed;
full-quality convergence and full-film acceptance remain pending.
The inspection renderer is not used as a fallback.

## Hardware gate

From a normal Terminal at `/Users/richard/dev/waxworks`:

```
.venv/bin/python local-assets/productions/rain_cave/native/metal_preflight.py
```

This probes device access, runtime shader compilation, GPU dispatch and exact
readback, with a completion deadline. The JSON result is saved under
`build/renders/metal-preflight.json`. Runtime compilation may work without the
separate offline compiler. If offline compilation is required, the installed
Xcode reports that its Metal Toolchain component must be downloaded using
`xcodebuild -downloadComponent MetalToolchain`.

Terminal preflight passed on the Apple M5 Max: runtime compilation, dispatch and
readback verified. The offline compiler is now available and compiles all scene
stages using `-fmodules-cache-path=/tmp/waxworks-metal-module-cache`. Agent GPU
device discovery remains unavailable. No sandbox bypass or CPU fallback is used.

## Completed preparation

`scene_package.py` memory-maps the existing buffers, validates their declared
sizes and audio duration, and produces deterministic subframe camera, plant
texture and debris states. It preserves camera interpolation, quantized grass
motion, ground moisture, and particle respawn boundaries from the accepted
preview. This prepares data, not rendered images.

## Required native implementation and acceptance

1. Offscreen Metal render pipelines: 3.58M-vertex raster scene, depth prepass,
   geometry buffers retained across frames, shared shaders behind injected backend.
2. Port authored surface shading, shadow map, label atlas and environment cube.
   Preserve existing limitations (static reflection cube, approximate shadows).
3. Port the 115,744-triangle BVH dielectric tracer including shell interfaces,
   Beer absorption, Fresnel/TIR, shared bottle interactions and labels.
4. Apply grass deformation, detailed particle meshes, timed impact drops and
   restrained runoff from the same evaluated scene time; no wall-clock timing.
5. Integrate 256 decorrelated pupil/film/shutter samples in linear floating point;
   resolve tone mapping once. Preserve optical DOF and 180-degree shutter.
6. Run opening, glass close-up, tin close-up, wet overcast, and clearing-sky parity
   frames. Check orientation, labels, glass edges, focus and water timing; measure
   warmed synchronized GPU throughput and peak memory before estimating full job.
7. Use a standalone resumable process with bounded GPU batches, cancellation,
   atomic PNG checkpoints, versioned manifests and explicit failed/stalled states.
8. Encode 5,184 frames at 24 fps to H.264 and mux original stereo audio into AAC;
   validate decode, 216-second duration, frame count and impact synchronisation.

Do not overwrite or mix the old WebGL frame checkpoint with new Metal frames.

## Reference-frame command

```
.venv/bin/python local-assets/productions/rain_cave/native/render.py --references --samples 64 --output build/renders/metal-reference-64
```

This renders opening, glass, tins, wet overcast and clearing-sky frames at 0, 8,
64, 100 and 212 seconds. Inspect them before a full job. The command writes PNGs,
a source/settings fingerprint, progress/error JSON and per-frame timings. Ctrl-C
stops between GPU samples; completed frames remain available. A new output
directory is required when source/settings fingerprints change.

After parity is accepted, the full job command is:

```
.venv/bin/python local-assets/productions/rain_cave/native/render.py --frames 5184 --samples 256 --output build/renders/rain-cave-metal-256
```

This is a standalone process with idle-sleep inhibition, not a browser task.
After all frames exist it encodes H.264/AAC with the original score and performs
a decode check. Camera/label/cubemap orientation and alpha blending still need
live GPU visual acceptance. The shared GLSL material/optical equations are
translated by a deliberately narrow scene-local generator, not a general shader
compiler; unsupported syntax must fail the Metal compiler.

Verified without GPU: five animated scene samples produce finite particle data;
all six sample budgets preserve deterministic disk bounds and shutter strata;
all shader entry points compile; Python modules compile.

## First GPU visual review

The first 64-sample references executed successfully but failed visual parity:
black background, missing vegetation/pebbles and reduced procedural detail. Do
not start the full sequence yet. `diagnose.py` renders material-ID, base-colour
and shaded-finiteness views at 16 samples and checks full GPU buffer uploads
byte-for-byte. Diagnostic outputs go to `build/renders/metal-diagnostics/`.

## Terminal watcher

The project-local watcher follows the fixed-task request/result pattern inspected
in PaleBlueDot and BoulderRoll's `tools/ci/` scripts. It is independently written
for this production. Start it once from Terminal:

```
.venv/bin/python local-assets/productions/rain_cave/native/watcher.py
```

Or double-click `native/start_watcher.command`. This explicitly starts a Mac-side
worker with Terminal's device access; it does not change agent sandbox permissions
or install a background service. Keep that Terminal process running. Ctrl-C stops
it and signals its active job; completed render checkpoints remain intact.

The accepted task names are `preflight`, `diagnose`, `references`,
`references-quality` (five 256-sample frames), and `render-film` (5,184 frames
at 256 samples, then soundtrack encoding). Requests
cannot supply commands, executable paths, shell text or arbitrary flags. Submit the full film only after reviewing the quality references. Tasks
use the current local source, so fixes can be tested without restarting the worker.

Agent or user submission:

```
.venv/bin/python local-assets/productions/rain_cave/native/watcher.py --submit diagnose
.venv/bin/python local-assets/productions/rain_cave/native/watcher.py --status
```

Requests live in `build/ci/metal/pending/`; active requests move atomically into
`running/`. `results/` stores per-job logs and completion JSON. `latest.json`
records the last job, and `heartbeat.json` includes timestamp and active task even
while work runs. An old heartbeat indicates a stalled/stopped worker, regardless
of the last job's state. Duplicate workers are rejected by an OS file lock.
Interrupted jobs are recorded rather than automatically retried on restart.

Verified: task allowlist and malformed-input rejection, expected sandbox device
failure captured as a failed task, log/result output, heartbeat and clean shutdown.
The user-started Terminal instance has now completed GPU diagnostics and all five
reference frames successfully.

## Corrected GPU reference review

Job `20261212-165149-6acb2a81` completed all five 64-sample views. Separating
opaque material shading and dielectric shading into dedicated fragment entry
points restored the sky, vegetation, pebbles and procedural surface detail. Full
geometry uploads matched CPU data byte-for-byte. The precise cause of the former
combined-shader failure is not established.

Outputs: `build/renders/metal-reference-20261212-165149-6acb2a81/`.
Frame times at 0, 8, 64, 100 and 212 seconds were respectively 12.04, 13.73,
0.81, 0.81 and 11.59 seconds. These are reference timings, not a full-film ETA.
The contact-sheet review confirms restored scenery, readable label placement,
dark bottle edges, defocused background and changing illumination. It does not
establish pixel-exact browser parity or final 256-sample convergence.

`check_port.py` checks opaque/optical separation, deterministic aperture and
shutter sampling, and clip-depth conversion. The full MP4 has not started.

After updating the watcher task list, stop the old worker with Ctrl-C and run:

```
.venv/bin/python local-assets/productions/rain_cave/native/watcher.py --start-quality
```

This queues the quality test after acquiring the worker lock. Once its images
are reviewed, submit `--submit render-film` from another process. The full-film
job has a seven-day ceiling and retains completed frames for resume in
`build/renders/rain-cave-metal-256/`; do not edit render inputs during the job.
Stopping the worker stops its render child. Encoding includes the original
216-second stereo soundtrack. No full-film task is queued automatically.
