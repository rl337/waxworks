# Polygon normal domains and explicit smooth fans

Status: implemented MESH-35, story criteria47–49; architecture reviewed by Astra.

The fixed-head audit showed a visible normal-weighting difference. Source review
found Blender ordinary mesh/BMesh angle weighting and separate face/corner fans,
while the current generic Waxworks builder uses triangle-area weights. Tutorial
Dyntopo smooth shading is off in inspected frames, so angle weighting is not a
universal source-display explanation or permission to reshape the head.

Add PolygonNormals as a captured immutable modifier on PolygonMesh, evaluated by
a constructor-injected PolygonNormalKernel and shared action/CLI. Preserve old
normal defaults. Use locally scaled Newell polygon normals and unsigned corner
angles before deterministic triangle delivery. Allow convex projected nonplanar
quads with explicit diagonal, reject reflex/folded/ambiguous corners and undefined
weighted sums. No metric area threshold or fallback. Qualified n-gon capture rules
remain unchanged. Reject edges with more than two owners; report winding seams.

Fans follow face-corner connectivity. Flat faces and explicit sharp edges stop
connections; disconnected sheets stay separate and a single dart does not force
an artificial split. Output explicit corner normals and polygon/corner/fan lineage
through CornerNormalMesh, without duplicating canonical vertices or groups. Bind
geometry and policy identities separately and together. Independent action guards
verify backend output preservation, counts, unit normals and lineage. Reconstruct
policy partitions with a separate union-find pass and qualify each fan normal
against its polygon-angle sum within1e-6per component. Coherent but incorrect
normal fields and policy-violating fan merges/splits must reject. Share one
cooperative evaluation/validation context; bound actual corner/group expansion.

Normal flags/edges belong to the captured stage. There is no implicit transport
through topology changes, automatic sharp-jaw rule or coupling to subdivision
creases. Test finite subdivided quads before delivery while retaining sparse cages.
The head is already sculpted triangle geometry and remains so. This is not exact
limit normals, Blender runtime parity, a generic WeightedNormalmodifier, rich
attribute transport, GPU qualification or visual completion of the tutorial.

No GPL implementation is copied. Versioned source review and original analytical
fixtures inform independently authored mathematical behavior. Private production
comparisons and canonical-source preservation are separate from reusable tests.
