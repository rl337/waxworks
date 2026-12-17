# Waxworks

A local-only agentic modelling, rendering, and animation suite, starting from
original procedural meshes, reusable typed Python assets, and geometry tools.

Current capabilities: parameterized assets and scene manifests; reusable textures,
shaders, lights, cameras, and worlds; a portable container mesh viewer with OBJ
export; and local MechaHarness recipes through a pyiv CLI.
General rendering and animation authoring are next steps. There is no Blender
adapter, MCP server, or configured inference provider in Waxworks.

## Install and check

Use Python 3.12 (tested patch version in `.python-version`):

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,docs]' -r scripts/gallery-requirements.txt
./run_checks.sh
```

Checks use installed dependencies, never implicit sibling checkouts: Ruff, offline
pytest/doctests, source/wheel builds, an isolated wheel/resource smoke check, and strict Sphinx API/example/link checks.
No graphics application, live model, credentials, or inference service is required.

## Local workflow

```bash
waxworks info
waxworks assets list
waxworks assets instantiate --asset-id waxworks.desk_lamp --param lit=true
waxworks assets instantiate --scene-id waxworks.lamp_pair
waxworks assets preview-containers --output build/container_study
waxworks assets build-pack --include-obj
waxworks generator start --recipe-id waxworks.parameterized_asset \
  --inputs-json '{"asset_id":"waxworks.desk_lamp","parameters":{"height_m":0.5}}'
```

Open `build/container_study/index.html` for the self-contained mesh viewer. A
manifest describes construction and interaction; it is not a finished glTF export.
Recipes accept caller guidance through `waxworks generator resume`, then compile
locally. `waxworks generator --help` lists run inspection and control commands.
Meta-object parameter docs: `python -m pydoc waxworks.assets.minimalist_office_look`.

## Recommended project setup

Use the same two collections as Waxworks. Keep shared projects in
`productions/` and private work in `local-assets/productions/` under your
workspace. The CLI automatically searches both when present. This checkout
ignores `local-assets/` in Git. You can track it in a separate private repository.

```sh
waxworks projects list
waxworks projects status
waxworks --project-dir /path/to/another/collection projects list
```

Use `list` to inspect manifests. Run `status` only on trusted projects because
it loads their Python configs. Repeat `--project-dir` to add more collections
alongside the defaults. See [project setup](productions/README.md).

## Layout

| Path | Purpose |
| --- | --- |
| `src/waxworks/` | Assets, looks, mesh preview, CLI, DI, local recipes |
| `tests/` | Offline tests, doctests, and asset fixtures |
| `scenes/` | CC0 office reference and renderer-independent rain-cave brief |
| `scripts/` | Distribution and documentation validation |
| `docs/` | Requirements, architecture, references, roadmap, migration record |
| `.cursor/` | Project rules and workflow skills |
| `local-assets/` | Private production sources with independent local Git history |
| `projects/` | Existing ignored creative work; retained in place |
| `build/` | Ignored previews, model files, checks, and generator state |

[Personas](docs/personas.md) · [Documentation](docs/index.md) · [Agent guide](AGENTS.md) ·
[Migration record](docs/migration.md)

## Public documentation

The Sphinx site follows Submediant’s documentation conventions: API docstrings,
tested Python examples, generated CLI help, and checked stable page anchors.
Run `./run_checks.sh`, then open `build/docs/html/index.html`.

The Pages workflow publishes passing main builds to
[the configured documentation URL](https://rl337.org/waxworks/); PRs produce
preview artifacts. Initial publication requires GitHub Pages to use GitHub Actions
and a push to main. See the [documentation contract](docs/requirements/documentation.md).

Personal meshes, shaders, textures, decals and scene sources belong in [local-assets/](docs/reference/local-assets.md).
Shared originals belong in `assets/`, demos in `examples/`, and generated outputs
in `build/`. See [production workspaces](docs/requirements/asset-workspaces.md).

## Architecture and licensing

Python-first authoring and APIs, with profiled native C kernels and GPU rendering
behind injected interfaces: [performance contract](docs/requirements/rendering-performance.md).
General rendering backends are planned, not yet implemented.

Software: [MIT](LICENSE). Original Waxworks creative assets: [CC BY 4.0](LICENSE-ASSETS.md).
Third-party assets retain their recorded terms and attribution.

[Asset-pack builds](docs/sphinx/asset-packs.rst) export six container GLBs with PBR
materials, source definitions and CC BY attribution. OBJ is optional; procedural
grain is retained in source definitions and is not yet baked into the GLBs.

Asset-pack releases use the manual **Build or publish asset pack** GitHub Action.
It defaults to an artifact-only build; publication is an explicit input. Pushes
and PRs do not publish assets.
