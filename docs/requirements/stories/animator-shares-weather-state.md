# Share reproducible weather between environment systems

- ID: `animator_shares_weather_state`
- Persona: `peter_docteur` — authored-motion animator

As Peter, I want vegetation, debris, clouds and future wet-surface responses to
read the same weather timeline. Scrubbing or resuming a render should not change
the state at a particular time or require replaying earlier frames.

## Acceptance

- World-space wind uses metres/second, rain millimetres/hour, clouds a fraction,
  and time seconds. Inputs reject nonfinite values and unordered keys.
- Random-access samples are independent of traversal order and frame rate.
- Seeded spatial gusts modulate authored wind without flipping its direction.
- Rainfall accumulation is integrated from the authored timeline, not render steps.
- Weather-dependent cache keys change when relevant inputs change; unrelated camera
  changes do not invalidate static surface properties.

Implementation: `waxworks.environment.weather` and `waxworks.production.cache_keys`.
Evidence: `tests/test_weather_timeline.py`, `tests/test_production_checkpoints.py`.
This is groundwork. GPU field evaluation, vegetation/ray geometry coupling,
material absorption/drainage and a new production remain subsequent acceptance gates.
