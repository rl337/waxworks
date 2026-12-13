# Animator retimes growth

- ID: `animator_retimes_growth`
- Persona: `peter_docteur` — time-lapse animator

As Peter, I want to slow growth for a visitor while wind and camera motion continue.

## Acceptance

- LIVE-01 — Sample presentation seconds, biological age and physical seconds independently at shutter subframes. Hold one clock while another advances. Reject reversed or invalid keys.
- Render the same sample after a seek, restart and shuffled traversal. Compare times, positions and frame hashes. Check both sides of every rate change for velocity jumps.

See [the exploration plan](../../living-environments.md) for evidence and open work.
