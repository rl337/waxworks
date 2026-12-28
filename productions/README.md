# Public production sources

This is the managed public source root. Private counterparts live under
`local-assets/productions/`. Create a production with `waxworks projects init`,
inspect with `projects list/show`, and check it with `projects validate`.

Each production has a stable ID and a `production.json` manifest, `README.md`,
and source, assets, notes, scores and editions directories. Rendered outputs stay
under outer `build/productions/<id>/`. Production Cards are separately curated
under `docs/sphinx/productions/`; source relocation does not change their URLs.

`waxworks projects move ID --to public` previews a relocation. `--apply` moves
files only after validation. Review rights and dependencies first. Git staging,
commits, pushes and deployment remain manual. Moving something private does not
remove it from public Git history or a previously deployed website.

Public productions:

- `001_tasklight/` — First Light, with original apothecary labels.
- `rain_cave/` — Riverbed Resonance, with source score editions and render records.

Both retain legacy layouts and stable IDs. Public `scenes/` folders contain
historical briefs. Generated outputs stay in the shared workspace build root; rebuild Riverbed audio
from the Submediant project sources before playback or movie assembly. `delivery-history.json` is only
historical provenance.
See `docs/reference/production-structure.md` for the source inventory.

## Project configuration and injection

We recommend the default two-collection layout for your own workspace.
The CLI finds both collections automatically when present. Repeating
`--project-dir` adds collections alongside these defaults.

Each collection is a Python package. Public projects live in `productions/`
and private projects in `local-assets/productions/`. Each collection owns one
`__init__.py`. Each project keeps `project_config.py` beside `production.json`.
The CLI scaffolds both files as needed. Keep the project folder free of package
initialisers so a move carries the config without requiring a Python-safe name.

```sh
waxworks projects list
waxworks projects status
waxworks projects status riverbed-resonance
waxworks --project-dir /path/to/collection --project-dir /another/collection projects status
```

Only supply trusted collections. The CLI appends these directories to the
Python path for the command and its child processes. Extra roots participate
in lookup and cannot be moved by the project manager. Duplicate IDs are
ambiguous. Listing reads metadata only. Status executes Python and returns
a nonzero exit code if any selected project fails. The `injectable` flag means
pyiv returned the actual config instance. Hardware and asset availability
are separate checks. A null `timeline_renderer` means no film adapter is bound.

```python
from waxworks.di import ProjectConfigs, build_injector
from waxworks.rendering.render_contract import Renderer

projects = build_injector().inject(ProjectConfigs)
graph = projects.injector("first-light")
renderer = graph.inject(Renderer)
```

In a project module, subclass `waxworks.di.ProjectConfig` as `ProjectConfig`
and override `get_renderer_class`. For a film, also implement
`get_timeline_renderer_class`. Keep imports device-independent and initialise
GPU resources in the worker. Call `super().configure()` when adding bindings.

## Render and benchmark production frames

```sh
waxworks render first-light --frames 0
waxworks render snowdrift --frames 103,96 --watcher
waxworks render snowdrift --frames 103,96 --watcher --benchmark
waxworks render riverbed-resonance --frames 24 --watcher --benchmark
```

The project config selects the renderer and quality settings. Both modes use
the same prepared FrameScene and frame callback. Omit --watcher to run locally.
Add --benchmark for one warm-up per implementation and four timed passes in
request order. Snowdrift requires the private checkout and also runs controls.
The other two projects measure repeatability alone.

See build/productions/<id>/{renders,benchmarks}/<job>/timeline/ for PNGs,
frames.jsonl and the summary. Compare pixel hashes for the selected renderer.
Frame timings separate rendering from PNG output and exclude worker startup.
These samples skip movie encoding and delivery checks.

First Light is a NumPy still with only frame 0. On a fresh checkout run
build_scene.py, build_masthead.py and build_optical_preview.py from
productions/001_tasklight in that order to prepare the scene inputs.
The first photon bake requires Node. Subsequent runs reuse the photon maps.
