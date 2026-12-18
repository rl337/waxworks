# Manage production source locations

- ID: `librarian_manages_production_sources`
- Persona: `mina_ashton` — production archivist
- Supporting perspectives: Fangore (injected service), Pete (safe filesystem operation)

As Mina, I want to find First Light and Riverbed Resonance by name, see what their
sources depend on, and know whether a production can move between private and
public source roots. I want an explicit move to retain source bytes and stable
identity while leaving all Git decisions to me.

## Acceptance

1. Discover registered, malformed and unregistered source directories without code execution.
2. Create a documented standard private scaffold; validate paths, dependencies and metadata.
3. Preview and apply a portable production's private/public round trip through pyiv CLI,
   preserving bytes, ID, card URL, Git metadata and generated outputs.
4. Reject unsafe paths, collisions, stale previews, duplicate IDs, cycles, private
   dependencies, unreviewed public inputs and declared non-portable legacy sources.
5. Register the two real productions in place; report actual migration blockers,
   without claiming public briefs contain their working sources.

Implementation: `waxworks.production.project`, `waxworks.production.manager`,
`waxworks.commands.projects`, Config hooks. Tests: `tests/test_production_management.py`.
Actual private manifests are reviewed separately; CI uses synthetic owned sources.

## Initialization, references and portability

As Mina, I start each new production through the project command before adding
sources. My work stays private unless I explicitly ask for public sources. I keep
research links and what they informed, without putting downloaded photographs in
source history. When folders change, my scene still finds its declared inputs.

6. PROD-STORY-6 (PROD-08): Initialize every new production with the CLI, validate
   the scaffold, and default to private. Public needs an explicit instruction;
   continuing an existing production does not recreate it.
7. PROD-STORY-7 (PROD-09): Record reference IDs, permalinks and purposes in the
   manifest; optional downloads remain under build/references/<id>. Missing cache
   files are allowed, validation performs no network requests, and downloaded
   reference media in maintained sources fails validation. Original artwork stays.
8. PROD-STORY-8 (PROD-10): Resolve production IDs and declared dependencies after
   directory renames and public/private moves; reject traversal, symlinks,
   undeclared dependencies and private-input leaks. Frozen provenance is unchanged.

Evidence: `tests/test_production_management.py` exercises source resolution,
reference metadata/cache exclusion and CLI round trips. `tests/test_operator_commands.py`
covers injected command dispatch. Private copied-source checks verified 13 startup,
import and shader-generation cases; those are not full GPU-render acceptance.
The rule to initialize before authoring and explicit user intent are agent/review
obligations, not something a filesystem test can prove. Git stays manual. Temporary
fixtures clean up after tests; real private productions and caches are preserved.

Public promotion evidence: both First Light and Riverbed Resonance were explicitly
authorized and moved through ProjectActions with pinned plan digests. Both public
source trees validate with zero warnings; shared labels and the frozen v1 edition
are included, downloaded references and generated deliveries remain in build.
The copied-source relocation check still passes at public-root depth. This is
source publication, not a new rendered-film acceptance.

## Shared disposable builds

As Mina, I keep required source inputs with the production and share disposable
build output by stable ID across public and private locations.

9. PROD-STORY-9 (PROD-11): Resolve the same build path before/after relocation;
   retain compatible output bytes, then delete build and validate sources strictly
   with no warnings. Reject a build-scoped dependency or path traversal/symlink.
   Reject nested build and cache paths in source roles, inputs and workspace or
   private dependencies even when the target exists. Block moves with stray caches.
10. PROD-STORY-10 (PROD-12): Retain an imported input with its hash; reject missing
    and corrupted bytes even if a build cache exists. Source validation performs
    no build or network operation. Real renderer rebuild coverage remains separate.

Evidence: `tests/test_production_build_policy.py` through shared ProjectActions.

PROD-STORY-10 (PROD-12) also requires cold validation without rendered audio.
Reject audio files in public production sources and rebuild sound in Submediant.

## Check project injection

As Mina I can run `waxworks projects status` for trusted projects or select a
single ID. Each row reports whether pyiv resolves that project's own config.
Broken or missing modules have an error and leave the remaining rows visible.
An injectable project may have no timeline. Listing remains metadata-only.
The CLI accepts repeated `--project-dir` options before the command and restores
the caller's import path afterwards. See `tests/test_project_config.py`.

## PROD-14 · Preview selection

As Mina, managing background previews, I want to shelve a draft without losing
cached work. I can activate or deactivate either collection by ID and list active
projects without importing code. A new film starts active, a study or still idle.
Completion stops previews. An enabled watcher revisits selection between batches,
rotates peers at the lowest incomplete tier and yields to foreground work.
Unsupported projects must be observable and must not block other projects.

## PROD-13 and PROD-14 · Portable timelines

As Mina, I can resolve each public timeline by stable ID, check its frame
extent against the production clock and identify preview support without
allocating a device or requiring a configured remote destination.

## PROD-15 · Portable paths

As Mina, I can relocate a project and resolve the same source and output
references under their configured parents. I cannot use a different scope,
host path, traversal, unrecognised variable or symlink to bypass those parents.
A new JSON artifact with an absolute provenance key fails before snapshotting.


## PROD-14 · Monitor long-running previews

I can see the current batch and its verified cache count separately. A
slow shot survives while the worker reports every minute, even with no
frame boundary. Five minutes of silence terminates the lease. Foreground
preemption and an explicit pause remain immediate.

## PROD-16 · Shot subjects

When a creator adds a shot, preserve its intended subject alongside its
start frame. Accept an empty untimed draft scaffold. Reject missing or
placeholder subjects and timing sections without a corresponding shot.
Exercise a landscape film in `tests/test_production_management.py`.
