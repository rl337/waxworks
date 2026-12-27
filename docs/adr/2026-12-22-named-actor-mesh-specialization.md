# Specialize named actors through owned mesh edits and actor-relative motion

## Context

The private Remnant cast needs actual per-character geometry and own-bind motion.
A roster or a parameter dispatcher alone cannot express future character-specific
construction. Reusing the original actor's world-space root and ankle trajectories
also gives a shorter actor incompatible reach and contacts. Regional rest transport
can expose joint folds that a passing neutral pose does not establish as safe.

## Decision

Prove the approach in the registered private production before exposing a public
actor API. An abstract human actor owns shared assembly and validation; male and
female family nodes express the structural extension points; named leaves override
real rest-geometry and pose-corrective hooks. The first two leaves are Liam Lin and
Olena Kovalenko. The family nodes do not imply completed sex-specific anatomy.

Keep an immutable identity definition with a shared skeleton and explicit surface
states. Rest mesh edits declare material revision, owner/state, vertex indices,
bind-material metre deltas, displacement bounds and provenance. Shared application
rejects malformed, foreign or protected-region edits. Pose edits use a distinct
hook before skinning, leaving the rest mesh unchanged. Export fixed corrective
bases explicitly and reject unsupported arbitrary pose hooks. These are trusted
Python subclass contracts, not a sandbox against arbitrary subclass code.

Construct target binds first and solve the existing motion controls on that actor.
Map root height relative to source/target ankle height and leg-span ratio; map
stance width relative to each actor's half hip width. Scale translation/lift once.
Preserve timing and angular control semantics. This is kinematic retargeting, not
physical similarity or demonstrated dynamic balance.

Apply any explicit binding candidate after rest construction. Keep construction
weights separately. Scope a candidate to the tested character/state, with exact
protected/exterior preservation and bounded sparse-weight validation. Separate
binding trials from authored pose correctives and retain failed experiments.
Passing neutral, sampled contact, crossing and decoder checks does not establish
continuous collision freedom, realistic tissue, facial likeness or acting quality.

## Alternatives and consequences

A public character registry would add dispatch without proving geometry ownership.
Duplicating whole builders would obscure common anatomy and complicate repairs.
The protected edit contract supports local specialization while preserving common
construction; large topology changes require a separately designed contract.

Keeping old world trajectories would conceal target reach failures. Actor-relative
mapping makes target dimensions operational but still requires full per-case
validation. Global smoothing can repair one pose while introducing another defect;
local candidates must pass transition and whole-passage checks before adoption.

## Validation

ANAT-01 criterion 19 in [the regional anatomy story](../requirements/stories/animator-accepts-regional-anatomy.md)
requires genuine subclass geometry, immutable identity/state separation, protected
ownership, own-bind contact checks and explicit gaps. Production-local checks cover
those contracts. Production reports distinguish source-space audits from decoded
export playback and separate development probes from later sampled checks. Public
actor authoring, external DCC playback and full acting acceptance remain open.
