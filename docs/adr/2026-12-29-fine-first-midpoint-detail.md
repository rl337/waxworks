# Fine-first midpoint detail experiment

Status: accepted as an internal fixed-pose representation proof; not a supported
public asset format or an accepted character repair.

Story: `modeller_builds_primitive_blockout`, criterion 60. Existing MESH-29,
MESH-31, MESH-32, MESH-36 and MESH-37 boundaries apply.

An explicitly refined working surface can carry a brush edit that its original
vertex samples cannot reproduce. Preserve the fine authoring as the comparison
target, then assess its representation independently of its modelling quality.

The internal `_mesh_detail` module captures the known source/refinement identity
and ordered midpoint ancestry. It retains post-authoring original-index positions
and each generated point's vector residual from its authored parents' midpoint.
Reconstruction keeps fine connectivity and memberships. Generated held points
are explicitly anchored before reconstructing descendants; measured target error
includes that restoration. No coefficients are dropped.

The caller's checked refinement action supplies the conforming surface-coverage
guarantee. Point ancestry alone does not establish it. Encoding checks topology,
memberships, protected coordinates, numerical bounds and caller budgets; its
error receipt is measured against the authored input, not an authenticity or
geometry-validity certificate. Reconstruction does not certify that receipt
without the target. The private recipe uses existing injected geometry actions.

Tests include fine-only brush detail, moved generated parents with independent
second-level detail, derived face normals, cancellation/budgets, malformed input,
and a geometrically folded result that is nevertheless faithfully represented.

The private chin trial qualifies preparation and representation but rejects its
Smooth authoring. It preserves the selected character. The trial's closed solid
passes static validation while surface/form, cumulative movement and introduced
crease checks fail. This is evidence for separating topology, authoring and
representation acceptance, not for more automatic smoothing.

This proof adds no public codec action, CLI, inverse Catmull-Clark hierarchy,
lossy compression, local-frame animation transport, pressure accommodation solver
or rendering metadata backend. Those need their own evidence before adoption.
