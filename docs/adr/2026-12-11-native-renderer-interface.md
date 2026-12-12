# Native inspection rendering through DI

Status: implemented; user-run Apple M5 Max study passed native Metal parity/timing.

The HTML inspector renders in WebGL, not Python. Keep it working while introducing
an independent Python request/result contract. Bind Renderer through
WaxworksConfig.get_renderer_class; RenderService receives it by constructor.
Prefer Metal by default. Select the deterministic Python reference explicitly
through a Config subclass for offline checks or requested CPU execution. WebGL
is reserved for browser/gallery preview rendering and validation. Missing Metal
access is an explicit error, without auto-detection or hidden fallback.

The first implementation is a bounded, constant-surface inspection renderer.
Both backends receive existing Mesh and SceneLook objects, share validated
perspective projection and float32 prepared triangles, and implement smooth
normal/headlight shading with approximate nearest-surface transparency. Material
textures, authored lights, clipping, shadows, refraction, layered transparency
and animation are explicitly unsupported. The existing WebGL preview has a
separate feature set and is not redirected to this renderer yet.

Use PyObjC's optional Metal binding rather than an application server or compiled
Python extension. Metal compute shades pixels from prepared triangles, in bounded
16-row dispatches. This is a correctness foundation, not a production acceleration
claim: it scans triangles per pixel. A future tiled raster pipeline must be justified
by measured timings. Pipeline/queue are reused within a renderer instance; scene
buffers currently upload on each request. No C geometry kernel is introduced.

Measure synchronized device execution and readback separately from setup, upload,
CPU preparation and encoding. Fixed study thresholds are established in
scripts/render_study.py before GPU evaluation. Missing device access fails clearly.
The host reports an Apple M5 Max, 40 GPU cores and Metal support; the current
restricted process returns no default or enumerated Metal devices. This does not
mean the physical machine lacks a GPU. Standalone Metal compiler validation is
also unavailable because the optional Xcode Metal Toolchain is absent.

The subsequent user-terminal run passed all 18 samples: 128×128 warm Metal around
14–15 ms versus Python around 28 ms; cold Metal around 154 ms. Glass/steel matched
exactly; amber differed by one channel byte. This verifies the narrow study,
not general rendering quality, memory use or browser/native visual parity.
