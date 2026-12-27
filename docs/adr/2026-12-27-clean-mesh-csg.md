# Deferred CSG with qualified triangle results

Status: accepted ownership and acceptance contract; implementation planned.
Requirements: MESH-01, MESH-07–08, MESH-14, MESH-23–24, DEV-05/10, DOC-05.
Story: modeller_builds_primitive_blockout, persona harlan_jessop, criteria24–25.

## Decision

The user permits CSG in Waxworks when resolving it produces a clean triangle
mesh. This supersedes only the exclusive external CSG ownership in the
2026-12-11 polymorphic-mesh and2026-12-26 tutorial-foundation decisions.
Waxworks may own deferred Boolean recipes and their qualified evaluated meshes.
Efficio remains a sibling; no Efficio/CAD runtime dependency follows from this
permission. A backend and any dependency require their own evidence-based choice.

Keep recipes distinct from allocated geometry and evaluate explicitly, preserving
source operands. Domain recipes remain injector-agnostic; application actions
receive a local numerical kernel through constructor injection. No global
provider lookup, implicit fallback or Blender integration is introduced.
Exact recipe/result interfaces and persistence are not settled by this decision.

## Clean-mesh acceptance

Qualify three independent properties: valid triangle data; a manifold consistently
oriented solid boundary; and fidelity to the requested Boolean. Verify vertex
links, self-intersections, shell relationships, internal interfaces and operation
inside/outside/boundary correspondence. Finite data and a plausible volume alone
do not establish correctness. Require finite positive area and a documented
quality threshold using relevant operand/component scales; small legitimate
features cannot be erased by a large scene extent. Allow coplanar triangles and legitimate
multiple solids/cavities. Orient cavity boundaries relative to the represented
solid rather than demanding positive signed volume for every surface shell.
Report signed shell contributions as well as net solid volume.

Empty intersection/complete subtraction is an explicit successful empty result,
separate from failure and today's nonempty Mesh. Never fabricate geometry.
Report declared tolerances, unsupported cases, components and nesting. Never
silently delete fragments, remesh or smooth a failed result into apparent success.
Bound capture, execution, validation and delivery. A blocking native kernel needs
an effective stop boundary before claiming hard cancellation/deadline support.
Cancellation, limits, unsupported geometry and empty success remain distinct;
partial diagnostics must not be returned as qualified solids.

Preserve named sets through evidenced partial source correspondence. Generated
intersection vertices acquire no automatic groups; explicit names use MESH-14.
Define operand group-name collisions before combining them. Unsupported metadata
or ambiguous lineage must not be represented as preserved. Render-only UV/normal
splits stay separate from canonical topology and preserve its surface.
Clean triangles are a construction result; acting/rigging deformation, useful
subdivision flow and later retopology remain independent acceptance criteria.

## Minimal topology and painted surface requirements

The user clarified that clean also means economical nonredundant interface loops,
edges and faces, with retained shape requirements expressed through paint/fields.
An opaque blue sphere unioned with a red box must not gain accidental purple faces
or strange normal interpolation. Preserve source-surface attribution and declared
field interpolation; do not average categorical values or hard paint boundaries.
Cut/new surfaces need an explicit ownership rule. Conflicting source constraints
are reported rather than silently discarded.

One shared geometric seam may require different face-corner colours/normals on
its two sides. Render-only vertex duplication can express that discontinuity
without duplicating the canonical solid boundary. Do not weld those attributes
merely because positions share a geometric vertex. Conversely, attribute splits
must not introduce redundant canonical faces or loose seams.

Use measured simplification and error bounds, preserving necessary curvature,
creases, paint boundaries and protected constraints. No claim of globally minimum
triangle count is made. Clean output forbids needless interfaces and scraps;
necessary triangulation edges are not redundant. Field transport, normal handling,
minimality and actual exported shading require separate fixture evidence.

## First bounded implementation

Evaluate one local CPU backend for robustness, licensing, dependencies and failure
semantics. First qualify small known-outcome overlap, disjoint, containment,
cavity and empty cases. Tangency/coincidence must pass declared semantics or be
explicitly rejected. Then expose a bounded union of the tutorial's captured
sphere and jaw, with independently validated geometry and matched source views.
Do not implement general Boolean/CAD infrastructure merely to name this slice.

The actual teaching sequence at09:30–10:00 in Julien Kaspar's Blender Studio
[lesson04](https://studio.blender.org/training/stylized-character-workflow/5d3a1bb1d4efee8f4fb28c06/)
shows a Boolean Union with the cylinder operand. Equal operand vertex counts are
not required. No mesh, tutorial step or actor changes as part of this decision.

## Evidence and limits

The architect reviewed the contract, emphasizing valid cavities/empty outcomes,
independent operation fidelity, metadata collisions and canonical/render topology.
Public requirement/story/workflow/doc checks validate consistency only. No CSG
engine, modifier, action, CLI, numerical acceptance or visual acceptance exists
as a result of this ADR. Existing bisect tests do not qualify Boolean operations.
