---
name: renderer-robustness
description: Use before changing rendering backends, shaders, cameras, materials, geometry, sampling, caches or GPU optimisations and when investigating image differences, flicker or benchmark parity.
---

# Qualify a renderer change

Apply [ROB-01 through ROB-05](../../../docs/requirements/renderer-robustness.md)
before choosing a default. Work from the repository root.

1. Name the affected handlers and inherited consumers. Pick a real production
   frame, an independent reference and a small adversarial case. Write the
   expected equality or numerical bounds before examining the candidate.
2. Reproduce through the injected actions. Run the same waxworks render
   invocation with and without --benchmark. Save input hashes, actual plan,
   driver, API, settings, timing boundaries and raw PNGs under build/.
3. Compare decoded pixels. For movement run scripts/render_residuals.py on
   consecutive changing frames. Locate the worst pixel, trace the earliest
   differing stage and check misses as well as reported hits. Reduce failures
   to a deterministic fixture without private assets. Retain a regression test.
4. Exercise invalidation, missing hardware and interrupted work. Run
   ./run_checks.sh and the relevant device jobs. Mark unavailable devices
   unverified. Keep a failed candidate experimental.
5. Update the owning handler, the optimisation write-up and story evidence.
   Report scope, reference, maximum error, affected pixels, temporal result,
   timing distribution and outstanding gaps. Recheck each inherited consumer
   before moving an optimisation up the hierarchy.
