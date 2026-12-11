# Migration to local Waxworks

Date: 2026-12-11. Source: the current working tree in the sibling `blender`
repository, including modified and untracked implementation, tests, and resources.
The source directory was read only; file hashes and Git status were checked after
migration. Waxworks retains its existing Git history and origin
`git@github.com:rl337/waxworks.git`. No commit or push was made.

## Final scope

The final direction is reusable local code with no Blender or MCP integration.
113 of the 122 initially selected source files remain, with additional local
validation and project guidance. The initial Waxworks foundation's source/output
separation, safety guidance, and ADR convention were retained; its placeholder
status pages were updated to describe real capabilities.

| Area | Migrated |
| --- | --- |
| Typed domain | Asset definitions, parameter binding, dimension expressions, scenes, placements, collision/interactions, game manifests |
| Meta objects | Textures, shaders/materials, lights, cameras, worlds, looks, parameter docstrings and doctests |
| Curated catalog | Lamp/crate, office definitions and look, six container shapes and look |
| Geometry | Container mesh construction, OBJ export, offline HTML viewer, bundled JavaScript materials |
| Video | Initially migrated; subsequently removed from Waxworks core by scope decision |
| Local orchestration | pyiv CLI, `WaxworksConfig`, constructor injection, local MechaHarness asset recipe and start/resume |
| Tests | Reusable asset/container/scene-object tests and fixtures; extraction tests subsequently removed |
| References | CC0 office photograph and provenance; renderer-independent rain-cave brief |
| Project guidance | Relevant requirements, architecture, references, rules, workflow skills, and source/output conventions |

Package/module names, imports, Config, CLI, recipe IDs, controller labels,
manifest schema IDs, fixtures, viewer resources, and active documentation now use
`waxworks`. There is no compatibility alias for the former namespace. Previously
produced manifests and persisted runs were not imported; regenerate them for the
new namespace.

## Left in the original repository

- All MCP servers, entry points, configurations, and live-service settings.
- Blender scene realizer, `.blend` files/backups, Blender-specific architecture
  inspiration, and external application tooling.
- Sculta scripts and generated scene experiments; these are outside the fresh
  local implementation direction.
- `automata/`, `main/` legacy models, and the complete `Untitled/`/N14E archive.
  Archive-rejection code and its small negative JSON fixture were retained.
- Secrets, `.env/`, virtual environments, caches, generator state, generated
  renders/GLB/SVG/PNG outputs, and the source `.git/` directory.

The old repository had no top-level CI workflow to migrate. The obsolete Solidity
workflows are removed and `.github/workflows/python-checks.yml` runs the shared
`run_checks.sh` gate for PRs into main and manual dispatch.

## MechaHarness workflow import

The sibling MechaHarness working tree was inspected separately. These are adapted
workflows with Waxworks paths and local-only scope, not a copy of MechaHarness's
internal acceptance runner or its provider integrations.

| Waxworks skill | Source guidance |
| --- | --- |
| `user-stories` | `.cursor/skills/user-stories/SKILL.md` |
| `acceptance-tests` | User-story skill plus `docs/reference/graph-templates/development-acceptance.md` |
| `data-driven-tests` | `.cursor/skills/data-driven-tests/SKILL.md` |
| `di-config-ownership` | DI skill and `.cursor/rules/di-first.mdc` |
| `development-lifecycle` | Agentic-recipe skill and `gastronomic-guided-development` / `development-acceptance` reference docs |
| `agentic-recipes` | `.cursor/skills/agentic-recipes/SKILL.md` |

There were no separately named acceptance-test or development-lifecycle skills in
that checkout; the relevant procedures were extracted from the sources above.
Existing Waxworks story paths remain authoritative. Unavailable MechaHarness
`sync-suites`/`sync-guide` commands are not prescribed here. Skills live in
`.cursor/skills/` and are indexed from `AGENTS.md`; duplicate source `.agents`
skills were identical and were not copied into a second maintained tree.

## Verification

`./run_checks.sh` runs full source/test/script lint, 61 offline pytest cases
(including meta-object doctests), an sdist/wheel build, and isolated wheel checks.
The wheel check resolves the installed console entry point, generates all six
container OBJ files, validates renamed payloads and embedded HTML/JavaScript,
and ensures runtime paths resolve to the caller workspace rather than installation
files. New acceptance cases prove local recipe execution, injected catalog
replacement and disabled inference. Extraction checks were subsequently removed.

Published `pyiv==1.1.1` and `mechaharness==0.18.0` are used rather than implicit
sibling-source imports. Python 3.12.16 and direct development/build dependencies
are pinned. The default gate needs no live inference or graphics application.
Dependency installation is a separate setup operation.

## Remaining gaps

- General local scene rendering and animation authoring are not implemented.
  Typed look production and container preview are working foundations for them.
- No local model inference backend is configured; accidental inference fails
  explicitly. Local recipe guidance is caller-supplied.
- The browser viewer's generated resources and geometry are tested, but interactive
  WebGL/Canvas appearance was not visually revalidated during this migration.
- Procedural animation authoring and the rain-cave production are future work.
- CI configuration is present but has not run remotely because nothing was pushed.
- Transitive dependencies are not fully locked yet.

## Scope revision: procedural creation

Human film/pose extraction, its command, tests, optional dependencies, requirements
and workflow were removed on 2026-12-11. Waxworks generates and models from
scratch; extraction may be considered later as a separate plugin. The original
Blender checkout is unchanged. No plugin interface is shipped by this revision.
The extraction API anchors and story are intentionally retired before publication.
