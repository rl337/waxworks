# Retained-surface support boundaries and explicit displacement

Status: accepted implementation decision. Requirements MESH-28–29; story
modeller_builds_primitive_blockout, criteria38–39.

An evaluated, cut surface can lack the planar closed quad strip required by the
existing loop-cut contract. Reconstructing quad intent from triangle delivery
would weaken that contract. General coplanar dissolve would add polygon-boundary,
metadata and n-gon concerns merely to insert a shaping boundary.

Add an explicit closed-surface plane split instead. Capture once, classify once,
allocate intersections by source-edge identity, and retain both fragments with
shared IDs and no interior cap. Keep old IDs/sets; new points inherit no groups.
Crossed nonplanar quads use an explicitly selected existing delivery diagonal.
This allocates evaluated geometry and is not a deferred modifier, quad-strip loop
cut, simplifier or CSG kernel. At this decision CSG remained owned by Efficio;
the later direct request and native-binary-mesh-union ADR supersede that ownership
for the new Waxworks union operation.

Add indexed polygon displacement as a separate functional operation: one finite
metric vector per captured source ID, zero outside the declared selection, with
membership determined by selection participation. Preserve face cycles and reject
collapsed delivery geometry. Do not imply a rig binding, automatic field
evaluation, inversion repair or absence of self-intersections.

Application actions and JSON CLI commands share these methods. Existing bounded
capture, metadata and output validation apply. Generic conservation/atomic-failure
tests are separate from privately authored visual studies. Source-informed
correspondence and pivot choices belong in those private recipes, with explicit
uncertainty and independent geometry/visual checks. Public examples expose only
original neutral primitives. GPU execution and attribute transport remain open.

The architectural advisor recommended this limited operation pair over general
dissolve or a broader weighted-transform system. The primary agent retains
implementation and acceptance ownership.
