# Animator retimes growth

- ID: `animator_retimes_growth`
- Persona: `peter_docteur` — time-lapse animator

As Peter, I want to slow growth for a visitor while wind and camera motion continue.

## Acceptance

- Show real time and time-lapse without captions. Ease lighting and wind rates together without sudden brightness jumps. Preserve accumulated water between storm passes and through the zoom at dawn.
- LIVE-01 — Sample presentation seconds, biological age and physical seconds independently at shutter subframes. Hold one clock while another advances. Reject reversed or invalid keys.
- Render the same sample after a seek, restart and shuffled traversal. Compare times, positions and frame hashes. Check both sides of every rate change for velocity jumps.

See [the exploration plan](../../living-environments.md) for evidence and open work.

### LIVE-01 · Reed Bed exposure

As Peter, I want the camera to pan smoothly during accelerated growth and
keep the worker readable in flight without changing the timing of the score.

- Keep 24 output frames per second. Use adjacent viewport motion on both
  sides of a frame, including across segment boundaries. Bound lost tracks
  at eight samples. Preserve the exact first pose at scene handoffs.
- Evaluate real scene times for the shutter. Sample the worker's wings
  independently. A random seek must use the same schedule as sequential play.
- Separate instantaneous and exposed outputs. Check quiet, pan, storm,
  growth, flight and return samples before accepting the full cut.
- Detect high motion at job start. Recheck new, replaced and missing
  seconds on both sides of file boundaries. Reuse unchanged measurements
  and hold the schedule steady throughout the job.
