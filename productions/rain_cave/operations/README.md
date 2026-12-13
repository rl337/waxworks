# Production command entry point and persistent watcher

The public `waxworks` CLI already uses pyiv CommandRunner and WaxworksConfig.
The private production scripts were standalone argparse programs. This local
entry point now exposes them as pyiv CLICommand subclasses, using a
ProductionConfig subclass of WaxworksConfig and an injected LocalProcess service.
The public package does not acquire private creative assets or hard-coded scene
commands. The existing underlying scripts remain compatible.

Start this watcher once from a normal Terminal with GPU access:

```sh
local-assets/productions/rain_cave/operations/start_watcher.command
```

It uses the existing `build/ci/metal` queue, lock, logs and heartbeat. Stop the old
watcher first if it is still running; the shared lock prevents two workers.
Existing standalone benchmark processes may continue, so wait for them to finish
before queuing another GPU workload. Starting this watcher does not enqueue work.

For every job it launches a fresh `operations/cli.py` process. That entry point
parses the current registered command tree, builds the injector and dispatches
the selected command. The injected process service replaces the child with the
fixed scene script using execv, keeping cancellation and timeout signals in the
same process group. No shell is invoked. Adding or updating a registered command
requires no watcher restart. Changes to the watcher itself still require restart.

## Agent submission

```sh
.venv/bin/python local-assets/productions/rain_cave/operations/watcher.py --submit benchmark -- --variant hardware-rays --frames 85
.venv/bin/python local-assets/productions/rain_cave/operations/watcher.py --submit references -- --quality normal
.venv/bin/python local-assets/productions/rain_cave/operations/watcher.py --submit render-film -- --quality normal
.venv/bin/python local-assets/productions/rain_cave/operations/watcher.py --status
```

Normal means 128 optical samples; High means 256. These named modes are exposed
by references and render-film. A film writes to a fresh quality/job-ID directory
and includes the original soundtrack. To resume one, submit a new job with the
old `--render-id`; the renderer verifies its source/settings manifest first.
Never mix samples or changed source revisions into previous checkpoints.

An optional `--timeout-seconds` before `--` sets the watchdog budget, between one
second and seven days. The default is seven days; completed tasks return promptly.
Queue requests contain id, task, optional args (an argument array), and optional
timeout_seconds. Job IDs and command tokens are validated. The watcher accepts
new command names structurally, while the freshly loaded CLI rejects unregistered
commands and invalid options. Requests cannot choose an executable or script path.
Old id/task-only requests remain valid, although render-film now defaults to Normal.

The entry point also works directly:

```sh
.venv/bin/python local-assets/productions/rain_cave/operations/cli.py --help
.venv/bin/python local-assets/productions/rain_cave/operations/cli.py benchmark --variant hardware-rays --frames 1
```

To add a task, define a ProductionCommand subclass with an explicit name,
argument schema and fixed invocation, then add it to COMMANDS. Commands can also
use injected services directly. Adding a class does not authorise the agent to
submit unrelated or destructive operations; user task scope still applies.

These files live outside native/, so they do not alter the frozen renderer source
fingerprint used by existing benchmarks. The old native/watcher.py remains
untouched for reproducibility; use this operations watcher going forward.

## Canonical repository command tree

The public entry point now delegates to this local tree:

```sh
.venv/bin/python -m waxworks.cli production help
.venv/bin/python -m waxworks.cli production benchmark --variant hardware-rays
.venv/bin/python -m waxworks.cli production render-film --quality normal
.venv/bin/python -m waxworks.cli production render-frames -- --frames 1 --samples 128 --output build/renders/manual-test
.venv/bin/python -m waxworks.cli production watch
```

The operations watcher also launches `python -m waxworks.cli production ...` for
each queued job. It refuses a queued `watch` task to avoid nesting workers.

| Existing entry point | Canonical subcommand under `waxworks production` |
| --- | --- |
| native/metal_preflight.py | preflight |
| native/diagnose.py | diagnose |
| native/render.py | render-film, references, or render-frames -- OPTIONS |
| native/scene_package.py | prepare-scene -- OPTIONS |
| native/build_shader.py | build-shader |
| native/check_port.py | check-port |
| native/watcher.py and operations/watcher.py | watch -- OPTIONS |
| native_experiments/run_suite.py | benchmark |
| native_experiments/study.py | experiment-study -- OPTIONS |
| native_experiments/ray_geometry_audit.py | audit-rays |
| native_optimization/study.py | adaptive-study -- OPTIONS |
| aging/study.py | aging-study |
| aging/render_components.py | aging-components |
| export_server.py | export-server |
| debris_particles.py | build-debris |
| camera_optics.py | camera-optics |
| glass_study.py | glass-study |
| build_label_atlas.py | build-label-atlas |
| ../001_tasklight/build_scene.py | build-tasklight -- OPTIONS |

Old production scripts are retained as compatibility implementations, including
frozen native sources whose hashes are already embedded in render checkpoints.
Tests with unittest.main remain test-runner entry points. Imported geometry and
scene-construction helpers are not independently promoted to CLI jobs. The
published Python API preview example remains an executable API example; the
corresponding operator command already exists as `waxworks assets preview`.
