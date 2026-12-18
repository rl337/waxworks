# Operator budgets living scene

- ID: `operator_budgets_living_scene`
- Persona: `pete` — render engineer

As Pete, I want to know whether the animated patch fits the workstation before final production.

## Acceptance

- LIVE-07 — Compare identical frame inputs at macro, wide, visitor and impact views. Record backend, resolution, samples, cold and warm time, peak memory and cache identities.
- Compare ray and visible geometry at shutter time. Cancel and resume a short sequence, invalidate edited dependencies, and estimate 5,760 frames from measured shot costs. Stop on missing capability or budget.

See [the exploration plan](../../living-environments.md) for evidence and open work.

### Moving ray geometry

- At the same shutter instant, derive visible positions and ray triangles
  from a single pose. A moved object must stop blocking the old light path
  and appear along the new reflected path.
- Compare refitting fixed connectivity with a fresh build. Rebuild on changed
  indices or object order. Reject invalid geometry before replacing good state.
  Revisit an earlier pose and compare the resulting intersections.
- Report CPU and Metal separately. Require device hit tests before claiming
  native parity. A rendered CPU preview cannot establish GPU performance.

For LIVE-07, exercise the Metal trace command path offline with a simulated
device. Check old and new paths after refit, topology changes and a failed
submission followed by retry. Keep native results separate from simulation.
