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
Optional fields are `description`, `card`, `frame_rate` and `duration_seconds`.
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
| `build` | Relative generated input/output below build; absence warns rather than invalidating sources |

`relocation` contains boolean `ready` and explanatory `notes`. Readiness asserts
that authoring tools tolerate either managed root; the validator does not prove
arbitrary script semantics. `publication` contains boolean `reviewed` and `notes`.
It records redistribution review of the whole source tree, including third-party
references. Update it when adding unreviewed content. It is not a publication action.

## Existing productions

| ID / title | Current maintained source | Registration / blockers |
| --- | --- | --- |
| `first-light` / First Light | `local-assets/productions/001_tasklight/` | Legacy layout; fixed masthead path, parent-relative Issues decal, cross-production Lowbank tin; reference-image rights review remains open |
| `riverbed-resonance` / Riverbed Resonance | `local-assets/productions/rain_cave/` | Legacy layout; fixed production root and parent depths, external v1 scene/score edition; maintained reference/score rights review remains open |

First Light's current masthead depends on Riverbed Resonance for the Lowbank tin.
The reciprocal visual contribution is not a dependency on First Light's source.
The `scenes/001_tasklight/` and `scenes/rain_cave/` trees are public briefs and
review notes. They are not relocated or duplicated. Scene editions and v4/v5
score provenance retain their original IDs and source paths. Reed Bed is still
an unregistered planning directory, which discovery reports explicitly.

Both real manifests validate with warnings at their current locations. Neither is
marked ready to move or publish; migration must rebind path-dependent code and
review redistributed inputs first. A generic move of a portable production is
implemented and tested, rather than pretending these legacy scripts are portable.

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
