# Production source structure

A production is a maintained source package with a stable ID. Its location says
whether the working copy is public (`productions/<directory>/`) or private
(`local-assets/productions/<directory>/`). This does not describe Git tracking state
or prove that previously published copies are private.

Standard packages contain:

| Path | Purpose |
| --- | --- |
| `production.json` | Identity, title, kind/status, attribution, units, paths and dependencies |
| `README.md` | Human entry point and reproduction notes |
| `source/` | Authored scene, camera, animation and production-specific code |
| `assets/` | Maintained local meshes, materials, labels and their provenance |
| `notes/` | Research, experiments, decisions and review notes |
| `scores/` | Maintained soundtrack/composition inputs and provenance |
| `editions/` | Pinned source/configuration/validation records; not a dump of rendered media |

Outputs belong under `build/productions/<id>/<run>/`; existing productions retain
legacy build locations. Shared components can remain outside the package when
explicitly declared. Moving a source package never moves those dependencies.

## Manifest version 1

`schema` is `waxworks.production/1`. Required fields are `id`, `title`, `kind`
(still/film/study), `status` (draft/active/complete/archived), `author`, `licenses`
(software/artwork), `units` (`metres`), `coordinates` (`right-handed-z-up`),
`layout` (standard/legacy), `paths`, `dependencies`, `relocation` and `publication`.
Optional fields are `description`, `card`, `frame_rate`, `duration_seconds` and `references`.
Unknown fields and nonfinite time values are rejected. `card` is a relative
`productions/*.html` permalink and does not follow the source folder on a move.

`paths` maps the five roles above to bounded relative paths. All five directory
roles are required for a standard package; legacy packages can declare only the
roles they actually have, including a specific maintained source file.

Each dependency has `scope`, `target` and `purpose`:

| Scope | Target meaning |
| --- | --- |
| `production` | Stable production ID, resolved from both roots |
| `workspace` | Relative public/shared input below checkout root (not productions, local-assets, build or metadata) |
| `private` | Relative shared input below local-assets, excluding cross-production references |
Build outputs are resolved separately; `build` is not a dependency scope.

`relocation` contains boolean `ready` and explanatory `notes`. Readiness asserts
that authoring tools tolerate either managed root; the validator does not prove
arbitrary script semantics. `publication` contains boolean `reviewed` and `notes`.
It records redistribution review of the whole source tree, including third-party
references. Update it when adding unreviewed content. It is not a publication action.

## References and runtime paths

`references` is a list of objects with `id`, `permalink` and `purpose`; optional
`download_url` points to a direct file and `cache_path` is relative to outer build,
restricted to `references/<production-id>/...`. IDs are unique within the production.
Use HTTP(S) URLs without credentials. The cache is optional; validation does not
fetch references. New scaffolds have an empty list. Older manifests may omit it.
Downloaded reference media must never be checked into either repository. Validation
rejects recorded cache filenames found in sources and media under reference folders;
it cannot infer the origin of every arbitrary renamed binary.

Use `ProductionManager.source(id, relative)` for existing maintained paths and
`dependency(id, scope, target, relative)` for declared inputs. Both reject missing
paths and symlinks; dependency resolution checks visibility. Resolve again after
moving a production instead of retaining old absolute paths.

## Existing productions

First Light and Riverbed Resonance retain their legacy working directory names.
Their active launchers resolve stable IDs and workspace roots. A copied-source
study checks renamed private directories and Riverbed at public-root depth, including
CLI, watcher, pipeline startup and First Light's shared tin dependency. These are
startup/import checks, not a new full-film render. Original score handoff code and
v1 edition paths remain frozen historical provenance.

First Light is public at `productions/001_tasklight/`, including its original
Issues/Concern label artwork. Riverbed Resonance is public at
`productions/rain_cave/`, including its frozen v1 scene and score sources under
`editions/v1`. Neither production has a private source dependency. The explicit
user-authorized moves were applied through the production actions after validation.
The seven downloaded reference files remain under build/references; manifests
retain URLs and purposes. Rebuild the spatial soundtrack from Submediant sources into the shared build directory.
Delivery-history fingerprints are provenance only; generated outputs are disposable. Existing private studies can register in place using the legacy layout.

## Commands and transaction boundary

Use `waxworks projects list`, `show ID`, `validate [ID] [--strict]`,
`init ID --title TITLE --author AUTHOR [--visibility public]`, and
`move ID --to public|private [--apply] [--expect-digest HASH]`.

Move previews include directory/file paths, file SHA-256 hashes and size totals.
Explicit apply rechecks inputs while holding `build/production-management.lock`,
reserves an empty destination and performs a same-filesystem rename. Existing
locations are never overwritten, and there is no copy/delete fallback across
filesystems. Stop builds or editors that write the source first; this lock does
not lock arbitrary renderers or user processes. After an interrupted management
process, inspect whether its PID is still active before removing a stale lock.

No Git command is invoked. The operator reviews and stages changes in each
repository manually. The manager cannot erase public Git history, withdraw
published packages, move private remotes, deploy Pages or fix arbitrary imports.

## Shared build identity and required inputs

`projects build-path ID [relative]` resolves `build/productions/<id>/` without
creating it. This workspace directory is shared by both visibility roots and does
not change on a move. Manifest `build` dependencies are rejected. Missing outputs
do not produce source-validation warnings. Owning build recipes rebuild missing
or incompatible outputs; the resolver and validator do not run recipes. Legacy
render-study output locations are historical/explicit run locations, not source
dependencies or a promise that every legacy renderer uses the new default.

Optional `inputs` entries contain `path`, `role`, `sha256`. Paths are relative to
maintained production sources, including score sources and handoff metadata. Missing
or changed payloads fail validation. Do not use inputs for build/cache/reference
paths. Handwritten legacy source recipes are not automatically made reproducible
by declaring metadata; test actual rebuilds separately.
