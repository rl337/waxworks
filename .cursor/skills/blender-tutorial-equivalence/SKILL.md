---
name: blender-tutorial-equivalence
description: Map observed Blender tutorial tools and UI settings to qualified Waxworks operations before executing tutorial steps. Use when following Blender modelling or sculpting lessons, interpreting tool hints, or qualifying a missing equivalent.
---

# Translate tutorial actions into qualified modelling operations

Required for Blender tutorial execution under MESH-25. This is an agent workflow,
not an automatic runtime gate or a requirement to clone Blender. Read the
[tool map](references/tool-map.md) and the production's `notes/tutorial-tool-map.md`
before executing a new operation family. Keep this project skill authoritative.

## Read what the instructor is actually doing

Identify the actual operation/brush type, not just its friendly name. Record the
lesson/version, active object and selection, coordinate frame, pivot and symmetry.
Translate relevant UI state into expected geometric behavior before authoring
the intention:

- Radius units and footprint: screen pixels, evaluated/world size, radius versus
  diameter, nominal boundary versus falloff/tail. Account for view zoom.
- Strength and pressure toggles; spacing, stroke method, event cadence and repeat
  passes. A large cursor is not proof of a large achieved displacement.
- Falloff, working plane/orientation/offset, normal sampling, front-facing filters,
  pinch/magnify, accumulation and original-surface options where applicable.
- Temporary Smooth/invert modifiers, protection masks, topology/remesh settings,
  and changes to those settings during the sequence.

Use visible labels, tooltips and versioned API/source contracts to explain the
controls. A brush called Elastic Hook may actually be Snake Hook/Falloff. Values
such as zero pinch need their actual semantics; do not assume they are neutral.
View changes, selection, resizing and undo are separate actions, not extra dabs.
Unreadable settings stay unknown; investigate those needed to interpret behavior.
Keep observed controls separate from inferred intent and authored stroke paths.

## Reconcile tutorial and installed versions

Use the user's chosen installed Blender; do not install a tutorial-era version
to avoid resolving differences. Keep tutorial runtime, saved-file version and
actual execution version separate. For each affected tool, record a three-way
bridge: tutorial identity/settings and meaning → installed counterpart/migration
and changed semantics → Waxworks operation/options and qualified response.
Inspect relevant versioned documentation/source and actual migrated properties.
A renamed brush or successfully loaded file does not prove preserved behavior.
Record numerical-control translations and unresolved historical details rather
than claiming an unavailable runtime was tested. Respect explicit installation
constraints; this workflow grants no installation permission.

## Resolve the mapping before dependent execution

For each required operation, find a mapping covering its version, settings range,
geometry prerequisites, frame/input adapter, and delivery policy. Reuse covered
qualification without repeating expensive benchmarks.

If the needed behavior is not established:

1. Inspect documentation/source or the installed reference implementation and
   explain the missing semantics. Continue independent tutorial research.
2. Qualify the relevant behavior on small original fixtures. For uncertain brush
   response, use simple slabs with known bumps/corners, neutral controls and
   stroke prefixes before tuning a character. Measure achieved geometry, not
   merely equal numeric settings or similar screenshots.
3. Implement or revise a reusable Waxworks capability/explicit option when
   needed, following the existing functional API and injected actions. Preserve
   existing defaults unless a change is explicitly intended and tested.
4. Record the supported mapping, controls, evidence and exclusions. Only then
   execute the dependent tutorial step within that scope.

A missing equivalent blocks dependent tutorial execution, not investigation or
tool development. Do not conceal a substitute inside an intention name. An
explicitly authorized native alternative can proceed within its authorization;
mark it as such, never as equivalent. Preserve accepted historical checkpoints
and existing authorization without repeatedly asking permission. General
permission to continue a lesson does not establish tool equivalence.

## Qualify behavior and delivery separately

Declare comparison inputs, units, geometry/frame, parameter range, outcome and
measurement tolerances before running. Distinguish imported numerical precision,
cursor/world conversion, first-event behavior, sampling/spacing and warmup from
the deformation kernel. Use held-out cases when extending a measured scope.

Record raw response separately from caps, guards, accommodation and any pressure
fallback. Compare footprint, signed displacement/profiles, accumulation and
attachment as relevant; retain topology/selection/protected-part checks. A raw
field match does not establish equal delivered shape under different safeguards.
Source path/pressure can remain unknown despite a qualified operator mapping.

When sequence interpretation remains uncertain, prefer a short synchronized
tutorial micro-replay in installed Blender and Waxworks. Start both from the
same owned clean blockout and execute explicit comparable actions, retaining a
matched checkpoint after each. Compare silhouettes/sections and isolate the first
departure. Keep each tool's modelling output independent; a Blender checkpoint
may be a reference without becoming native construction input. This complements
simple operator fixtures and does not require a parallel run through the whole
course or establish recovered instructor gestures.

Keep failed comparisons and corrected adapter revisions. Never silently alter
geometry, event counts, controls or thresholds to obtain agreement. If calibration
changes, retain the original measurement and label the corrected experiment.

## Maintain the reusable mapping

Use the entry fields/statuses in [the map](references/tool-map.md). Put general
tool semantics and reusable public evidence there; source-specific settings,
private receipts and lesson actions belong in `notes/tutorial-tool-map.md`.
Include evidence identities and rebuild instructions; disposable build output
alone is not a maintained qualification dependency.

For each executed step, link the mapping and explain the UI-to-intention
translation. Keep tool equivalence, native sequence completion and reference
likeness distinct. Reopen the mapping for materially different versions,
settings, geometry or adapters. Record useful lessons here and in the map so
later tutorials benefit; do not turn one production's workaround into a default.

Apply the reference-led visual-improvement workflow for attributed evidence and
matched tutorial/result views. This skill grants no new external access,
downloads, installations, commits or publication permission.
