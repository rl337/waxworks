# Production source management

## Purpose and ownership

The operator owns production identity, source location and explicit relocations.
The manager validates metadata and the filesystem. Authors declare dependencies,
portability and redistribution rights; the manager does not infer those from code.
Git history and publication remain manual operations outside this interface.

## Contract

- **PROD-01:** Managed source roots MUST be `productions/` (public) and
  `local-assets/productions/` (private), with a versioned `production.json` and
  README in each production. ID MUST be stable and unique across roots, separate
  from title, directory name, historical scene IDs and Production Card URL.
- **PROD-02:** A standard production MUST define source/assets/notes/scores/editions
  roles, author, software/artwork licences, units, coordinates, lifecycle state,
  declared dependencies, relocation readiness and publication-review state.
  Legacy manifests MAY describe existing paths without moving them. Generated
  outputs stay in outer `build/`; metadata, secrets and runtime caches are not sources.
- **PROD-03:** Validation MUST reject malformed metadata, unsafe paths, missing
  maintained inputs, duplicate IDs and dependency cycles. Missing rebuildable
  outputs MUST NOT affect source validity or produce warnings. Discovery MUST report unregistered and malformed
  directories without executing their contents. Strict validation MUST fail warnings.
- **PROD-04:** Cross-production dependencies MUST use IDs; other declared inputs
  MUST identify workspace/private scope and a bounded relative path. A public
  production MUST NOT depend on private maintained inputs. A move MUST preserve
  dependency visibility and reject making a public dependent's input private.
- **PROD-05:** Moves MUST preview the source, destination, complete source inventory,
  digest and blockers by default. Explicit apply MUST revalidate under a management
  lock, preserve source bytes and identity, refuse destination collisions and
  cross-filesystem fallback, and leave dependencies, outputs and permalinks in place.
  An expected digest MUST reject edits since preview. Symlinks, nested Git metadata,
  credentials and generated caches MUST block a move. No recursive cleanup is implied.
- **PROD-06:** Tools MUST NOT run Git, modify ignore rules or stage/commit/push,
  execute production scripts or publish documentation. Public-to-private relocation
  MUST NOT be described as erasing history or retracting previously published media.
  Publication review is a declaration, not automatic legal or secret-content analysis.
- **PROD-07:** Register First Light and Riverbed Resonance at their current private
  locations. Preserve existing scripts, imports, scene editions and accepted film.
  Fixed-path and external-dependency migration MUST be explicit before declaring
  these legacy sources relocatable. Stop builds/editors writing a tree before moving;
  the management lock serializes CLI mutations, not arbitrary external processes.

- **PROD-08:** Every new creative project (film, still, scene or production study)
  MUST be initialized with `waxworks projects init` before authoring its maintained
  sources. Initialization MUST default to private; agents MUST use public visibility
  only when the user explicitly requests it for that production. A public repository,
  documentation/demo purpose, or planned public release does not imply permission
  to make sources public. Do not create freeform production directories or hand-write
  a replacement scaffold. Reuse an existing registered production when continuing it;
  legacy registration remains PROD-07. Validate the initialized scaffold before
  adding production content. Git operations remain manual under PROD-06.

- **PROD-09:** Downloaded reference media MUST NOT be committed to public or private
  production repositories. Record each reference in `production.json` with a stable
  `id`, `permalink` and specific `purpose`. Optional `download_url` and `cache_path`
  locate the original download and an ignored cache relative to outer `build/`,
  under `references/<production-id>/`. Source validation MUST reject known cached
  media copied into a production and media in its reference directories. Missing
  downloads MUST NOT invalidate a production or trigger network requests. Original
  authored meshes, labels, scores and numerical render baselines are not downloaded
  reference media. Removing working files does not erase existing Git history.
- **PROD-10:** Runtime production paths MUST resolve stable production IDs and
  declared dependencies through the workspace manager, never fixed directory names
  or checkout-depth assumptions. Launchers MUST locate the checkout independently
  of public/private source depth. Preserve frozen provenance paths as historical
  records; do not rewrite archived handoffs to make them look freshly generated.
  Verify relocation using isolated source copies before declaring readiness.

## Acceptance

`tests/test_production_management.py` exercises real pyiv commands, Config overrides,
public/private round trips, unchanged Git/output bytes, stale plans, collisions,
symlinks, privacy/dependency order, cycles, invalid schemas and legacy blockers.
No test requires private media. Metadata-only registration is not proof that a
legacy renderer can build after relocation.

Source structure: [production structure](../reference/production-structure.md).
Workflow: [production management](../../.cursor/skills/production-management/SKILL.md).

- **PROD-11:** Public and private productions MUST share the workspace build root.
  Resolve production outputs as `build/productions/<stable-id>/`, independent of
  source directory, title or visibility. Moves MUST neither move nor invalidate
  otherwise compatible outputs. Build outputs are disposable: source validation
  MUST succeed with an empty build directory. Manifests MUST NOT declare build
  artifacts as source dependencies. Reuse requires matching source/configuration/
  tool identities; missing or incompatible outputs MUST be rebuilt by the owning
  build operation, never repaired by copying a cache into sources. Validation
  MUST NOT render, fetch or synthesize. Historical evidence paths are not runtime
  dependencies; legacy render output paths require explicit migration.
  Source roles, maintained inputs and workspace/private dependency targets MUST
  reject build, cache, caches, .cache and tool cache components at any depth,
  ignoring case. Stray cache directories MUST block strict validation and moves.
- **PROD-12:** Rendered sound MUST stay out of Git and source manifests. Build it
  from the Submediant project sources into the shared production build path.
  Playback and muxing must report missing audio. Cold source validation must
  succeed without it. Required non-media handoff inputs are maintained sources. Their only copy MUST
  NOT live in build. Declare retained inputs with relative source path, role and
  SHA-256 (or verified handoff receipts); validation MUST reject missing, changed,
  linked or unsafe inputs. Preserve original handoff/provenance records. Build
  outputs, downloaded references and scratch data MUST NOT be declared inputs.
  Automatic rebuild claims require a demonstrated recipe with retained inputs;
  missing external producer inputs MUST be reported honestly, not treated as an
  available cache or silently substituted.
- **PROD-13:** Workspace owners MUST keep one package per collection with
  an __init__.py. Default to productions/ and local-assets/productions/
  when present. The CLI alone MUST scope additional trusted --project-dir
  roots to the command and its children. Inventory MUST avoid executing
  project code. Each new project MUST export a concrete ProjectConfig in
  project_config.py with a renderer binding. Status MUST distinguish pyiv
  injection from timeline support and device availability. Frame-producing
  projects MUST bind a TimelineRenderer and follow ROB-02. Verify with
  tests/test_project_config.py and tests/test_timeline_benchmark.py.

- **PROD-14:** Projects MUST support an optional boolean active flag, defaulting
  off for legacy sources. New films start active. Completion or archival overrides
  activation. Idle previews MUST prioritise missing 480p work across both managed
  roots before 1080p and retain cached results across activation changes.
  Reed Bed MUST fill uncovered seconds at 480p before replacing registered
  fallbacks. Complete 480p EXR, then 1080p and 2160p. Validate frame identity,
  pixel integrity and dimensions before publication. Track playable coverage,
  EXR completion and genuine scene-linear frames separately.
  Explicit invalidations MUST preserve playback fallbacks, support half-open
  ranges by frame or second and allow a single tier. Foreground spark-preview
  and idle batches MUST share publication checks. A superseded second MUST
  remain pending even when an older job returns. A compatible higher tier
  MAY satisfy a lower one through resampling.
  Reed Bed remote rendering MUST send 60-second heartbeats independently of
  frame completion. Stop after 300 seconds of silence, preserve existing
  batch sizing and distinguish live frame counts from verified cached output.

- **PROD-15:** Resolve filesystem references from configured absolute parents.
  $project denotes the registered source directory and $build the production's
  disposable output directory. The suffix MUST be a canonical relative POSIX
  path. Existing role-relative names retain their implicit scope. Reject
  absolute paths, traversal, symlinks, home and arbitrary variable expansion.
  Source roles cannot select build storage. New JSON handoffs MUST reject
  machine-local path keys and values, including nested provenance maps.
  Preserve existing immutable receipts. URLs are not filesystem paths.

- **PROD-16 — Shot metadata:** Every new shot in a film, still or study MUST
  have a nonblank, descriptive `subject` in `$project/shot-framing.json`,
  independent of output format. The `shots` array MUST start at frame zero
  and use increasing integer `start_frame` values on the picture clock.
  If timing sections exist, match each section start exactly once. Only
  untimed draft scaffolds may have an empty list. Reject missing subjects
  and placeholders. Keep historical sources without shot lists readable.
  A 9:16 track uses `aspect: [9, 16]` and `center_x` pairs of absolute frame
  and normalised horizontal centre, starting at each shot's opening frame.
