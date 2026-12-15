# Renderer consistency and robustness

A fast renderer can hide a missing intersection or a flickering edge.
These constraints extend PERF-05, PERF-06 and PERF-11 through PERF-16 for
every new backend, shader, material, geometry path and optimisation.

- **ROB-01** Backend maintainers MUST declare supported optimisations on the
  narrowest proven handler. List inherited support with its owner. Document
  activation conditions, invalidation, quality risks and evidence per entry.
  Experiments MUST stay out of defaults until qualified. Check with
  tests/test_backend_chain.py and the Pages build.
- **ROB-02** Project authors MUST exercise the same production frame callback
  for ordinary and measured work. Pin scene, camera, clock, seed, resolution,
  samples, colour conversion and quality. Record actual API, device, plan,
  fallback and separate setup, render, output and wall times in the comparison.
  Reject mismatched inputs. See tests/test_timeline_benchmark.py.
- **ROB-03** Reviewers MUST define pass criteria before timing. Require exact
  decoded pixel equality for lossless changes. For numerical differences,
  justify scene-specific bounds on magnitude, affected area and temporal
  residuals. Include adjacent changing frames for motion claims. Preserve
  failures as reproducible inputs and offline regression cases. See
  tests/test_render_residuals.py.
- **ROB-04** Renderer authors MUST test relevant boundary cases against an
  independent reference. For traversal, include grazing hits, shared edges,
  silent misses and changing geometry. Report replay limits and unresolved
  cases. Exercise unsupported requests, cancellation, corrupt results and
  explicit fallback where applicable. See tests/test_ray_battery.py,
  tests/test_moving_geometry.py and tests/test_optical_batch.py.
- **ROB-05** Release reviewers MUST distinguish offline results from device
  evidence, disclose untested combinations and limit adoption to demonstrated
  workloads. A failed check MUST block promotion of that change. Record the
  reproducer, outcome and remaining gaps in the renderer story or review.

Follow the [review procedure](../../.cursor/skills/renderer-robustness/SKILL.md)
and [renderer story](stories/developer-selects-native-renderer.md).
