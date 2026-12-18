---
name: production-management
description: Track research passes, per-object acceptance and reopened checks. Check shared build paths and cache independence. Create, inventory, validate or move public/private production source packages through waxworks projects. Use whenever starting a new creative project, film, still, scene or production study, and for production manifests, legacy registration, dependency declarations or relocation, with Git handled manually.
---

# Production management

At shot design time, follow PROD-16 and RENDER-07. Record a specific
`subject` and absolute `start_frame` for every shot in
`$project/shot-framing.json`, including stills, studies and landscape-only
work. Name what the viewer should follow, including any handoff. For example,
use "Worker leaves the poppy and passes the incoming bee". A camera move,
a placeholder or coordinates alone cannot identify the subject. Split a
continuous take into visual beats when attention changes. Author any portrait
crop keys alongside the subject. Check every timed section, run
`waxworks projects validate ID`, and review the framing at entrances, exits
and transitions before approving the shot.


Read `docs/requirements/production-management.md` (PROD-01–10) and
`docs/reference/production-structure.md` before changing source locations.

1. Inspect `waxworks projects list` and `show ID`. A public scene brief/card is not
   the private working source. Preserve permanent IDs and published URLs.
2. Initialize every new production before authoring sources (PROD-08): run
   `waxworks projects init ID --title ... --author ...`, then validate the scaffold.
   Omit visibility to use the private default. Add `--visibility public` only when
   the user explicitly requests public sources for this production. Do not ask
   for a visibility decision when none was specified: proceed privately. A demo,
   website image or eventual release does not authorize public sources.
   Use the standard source/assets/notes/scores/editions roles and outer build outputs;
   do not substitute a freeform directory or handwritten scaffold. Continue an
   existing registered project without reinitializing it. For legacy registration,
   describe actual paths and declare fixed-path blockers honestly.
3. Run `projects validate ID`; inspect warnings as well as the exit code. Strict
   mode treats warnings as failures. Declare cross-production references by ID;
   never hide private inputs under workspace paths or symlinks.
4. Before moving, stop source writers and inspect `projects move ID --to public|private`.
   Review the inventory, rights declaration and dependency visibility. Repair
   actual portability problems before setting relocation.ready. Do not flip flags
   merely to silence a refusal. Dependency sources move separately and explicitly.
5. Apply only the requested move with `--apply`, optionally pinning its preview with
   `--expect-digest`. The command handles no Git operations. Leave staging, commits,
   pushes, history cleanup and website publication to the operator. Moving private
   is not removal from existing public history.
6. Keep First Light and Riverbed Resonance at their registered legacy paths until
   path/dependency migration is proven. Do not move accepted editions or generated
   films as a side effect of registration. Run management tests and the full gate.

## Reference media and portable paths

Follow the [three reference passes](../parameterized-assets/SKILL.md#three-reference-passes)
for modelling research. Reuse a source ID across passes when appropriate.
Keep the dated observations, affected controls and review evidence in the
object notes so the manifest stays within its supported schema.

Apply PROD-09–10 whenever researching or rebinding production inputs. Record a
reference's stable ID, permalink and specific modelling purpose in production.json.
Keep downloads only at outer build/references/<production-id>/; record cache_path
relative to build and optional download_url. Never stage downloaded references in
either repository, even if redistribution would be permitted. Missing caches are
optional and must not cause implicit downloads. Preserve original authored assets.
When migrating existing references, verify cached bytes before removing the source
copy; leave Git staging and history operations manual.

Resolve runtime sources with ProductionManager.source and declared inputs with
ProductionManager.dependency. Test renamed copies and changed root depth. Keep
archived score sources and recorded old paths immutable; describe them as provenance,
not current entry points. Report startup/import checks separately from GPU renders.

## Cross-project handoffs

For HAND-01–04, read `docs/requirements/production-handoffs.md` and the artifact
exchange section of `docs/sphinx/production-management.rst`. Use shared project
actions to verify a descriptor, then consume with its exact digest into private
working sources. Select authored payloads only; never import downloaded reference
media. Record new outputs with explicit parent keys, clocks and spatial mappings.
Use a new edition for changed bytes. Export into a new build directory and pass
that directory as the producer root. Inspect saved receipts offline before using
them. Report verified root bytes separately from ancestor provenance. Do not
execute producer code or alter accepted historical handoffs to retrofit metadata.
Git and publication stay manual; snapshots and generated cards are follow-ups.

## Shared disposable build policy

Apply PROD-11–12: resolve default outputs through `ProjectActions.build_path` or
`ProductionManager.build_path` into workspace build/productions/<stable-id>. Public
and private locations share that directory. Never move outputs with sources,
declare build-scoped source dependencies, or require an old cache for validation.
Reuse only matching source/configuration/tool identities; rebuild missing/stale
outputs with the owning recipe. Keep required non-media handoff inputs in source
editions with verified receipts or manifest inputs (path, role, SHA-256). They are
inputs to this project even when another project generated them. Never promote
scratch or downloaded references to source to hide an absent rebuild recipe.
Check every source role, input and dependency for nested build or cache folders.
Keep reference cache_path as optional metadata. Use an isolated workspace to
test cold-cache validation, stable paths across moves and missing/corrupt input
rejection. Distinguish that from actually running a full renderer rebuild.

Keep rendered sound out of Git. Rebuild from Submediant project sources into
`build/productions/<stable-id>/`. Retain source scores and provenance.

## Research pass tracking

For [SCENE-09 through SCENE-13](../../../docs/requirements/reference-scene-workflow.md#iterative-reference-research),
use the production's existing notes or a linked checklist. Start with the
[Pass 0 inventory](../parameterized-assets/SKILL.md#pass-0--whole-production-review).
Keep stable row IDs, object and shot scope, dependencies and one decision
per pass. Link dated iterations and the observations supporting each decision.
Keep references in the manifest under PROD-09 and generated media under build.

At each boundary reconcile accepted, accepted approximation, excluded and open
counts against the inventory. Explain every approximation and exclusion.
A reviewed row can still be open. Preserve superseded decisions and record
what reopened them. Report the open IDs, shared causes and the next targeted
checks. Resume that work before advancing. After Pass 3, review the assembled
production in motion for continuity, shared lighting, contact and render cost.

## Check renderer discovery (PROD-13)

Keep __init__.py at the collection root. Never edit the Python path in a
project. Inventory first, then use waxworks projects status ID on trusted
code. Verify the exported ProjectConfig, concrete renderer and optional
timeline binding separately. For frame jobs compare ordinary and measured
output using the [robustness checklist](../renderer-robustness/SKILL.md).

Use projects init --kind film for a new film. Check projects list --active and
use projects activate ID or projects deactivate ID for background work (PROD-14).
Only activate trusted sources. The watcher loads their Python preview bindings.

PROD-15: Use $project/<relative> for source roles and $build/<relative>
for production output. Quote these literals in shells. Keep configured absolute
parents outside authored data. Never serialize resolved host paths, even as JSON
keys. Keep external web references as URLs. Do not rewrite immutable receipts.

For PACK-18 and GAL-13, require explicit or inherited Exhibit metadata for
production objects and annotate configured resource and constituent fields with
Dependency. Reuse the binding consumed by the scene. Verify the recursive
closure, reverse usage, omitted alternatives, attribution and visibility before
staging. A gallery selection is not an approved production release.
