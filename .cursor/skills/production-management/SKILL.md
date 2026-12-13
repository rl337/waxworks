---
name: production-management
description: Create, inventory, validate or move public/private production source packages through waxworks projects. Use for production manifests, legacy registration, dependency declarations or relocation, with Git handled manually.
---

# Production management

Read `docs/requirements/production-management.md` (PROD-01–07) and
`docs/reference/production-structure.md` before changing source locations.

1. Inspect `waxworks projects list` and `show ID`. A public scene brief/card is not
   the private working source. Preserve permanent IDs and published URLs.
2. Default new work to `projects init ID --title ... --author ...`; use the standard
   source/assets/notes/scores/editions roles and outer build outputs. For legacy
   registration, describe actual paths and declare fixed-path blockers honestly.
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
