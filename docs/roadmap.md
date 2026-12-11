# Roadmap

## Implemented

- Typed asset definitions, validated parameters, scene placement, and game manifests.
- Typed textures, shaders, lights, cameras, worlds, and scene-look production.
- Container mesh construction, OBJ export, and a portable HTML/WebGL preview.
- Reproducible container GLB packs with PBR materials, source snapshots, CC BY
  attribution, hashes and optional OBJ; procedural texture baking is pending.
- pyiv CLI/Config and a local MechaHarness parameterized-asset recipe.

## Next

1. Design and implement local rendering from the existing geometry and scene-look
   contracts, with injected Python reference/GPU backends, explicit output settings
   and measured latency/quality budgets (see requirements/rendering-performance.md).
2. Add procedural animation authoring and playback with explicit timing.
3. Add bounded preview/review/repair operations, checkpoints, cancellation, and run provenance.
4. Turn the rain-cave brief into a validated scene with agreed foley timing and assets.

Keep new personal creative work under `local-assets/` (preserve existing `projects/` paths), derivatives under `build/`, and
small redistributable examples in the tracked tree.

Film/pose extraction is excluded from core scope; future plugin adoption is deferred.
