# Separate owned joint surfaces from binding and topology experiments

## Context

Remnant's current Liam has squat crossings. A prior binding policy removes
sampled crossings but introduces substantial geometric distortion. Local
short-edge contraction leaves the original crossing failures, and recomputing
the old binding policy on that adjacency worsens physical-scale distortion.
Those failures do not justify blaming tiny triangles alone or trimming another
smoothing mask. The modeller needs explicit geometry ownership before retessellation.

## Decision

Keep the default character, control motion and binding unchanged. Implement the
first local surface as an owned triangle patch with explicit boundary, collar,
source correspondence and compact semantic control groups. A patch is a composed
part; the character subclass supplies its geometry edits through the existing
validated rest/pose boundary. This prototype retains its original tessellation.
It is not a replacement topology or a subdivision cage.

For the bounded groin prototype, positive physical-edge conductance gives three
harmonic displacement fields with fixed collar and disjoint pelvis/thigh-root
handle regions. Record conditioning and solve residuals, maximum-principle bounds
and physical gradients. Keep geometry fields separate from skin weights. A
parent-scoped correction cannot silently mutate binds, profiles or outside parts.

Use fixed bind-space bases and explicitly defined body-frame control drivers for
exportable experiments. Preserve failed amplitudes and keep them out of actor
defaults. Bounded source geometry and export equivalence do not establish anatomical
agreement or a successful joint repair. Retessellation and revised deformation
ownership require a new frozen candidate and comparison.

## Alternatives and consequences

Uniform remeshing first would not resolve which surface or binding controls the
fold. Calling a remeshed triangle patch an acting cage would obscure missing edge
flow and editing semantics. Repeated binding-mask adjustments conceal interacting
failures. The owned patch gives stable source/control/pose correspondence and
editable geometry without claiming that three handles resolve the anatomy.

The initial one- and three-millimetre anterior trials preserve weights and remain
bounded, but retain squat crossings. Neither is accepted as a repair. Next work
must reconsider control/layout or explicit edge flow, not increase amplitudes
within the closed trial.

## Validation

ANAT-01–08, MESH-03/05/07/08 and criterion20 of
[the regional anatomy story](../requirements/stories/animator-accepts-regional-anatomy.md)
apply. Private checks cover correspondence, semantic constraints, fixed boundary,
handle independence, indexed/morph transfer rejection and decoded morph playback.
Report source, topology, contact, interpolation and visual verdicts separately.
No public joint-editing API, physical calibration, DCC acceptance or acting-quality
claim is introduced by this private production proof.
