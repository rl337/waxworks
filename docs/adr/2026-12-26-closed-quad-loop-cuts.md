# Explicit polygon topology and closed quad-strip insertion

Richard authorizes continuing the modelling lesson with loop cuts on fresh
geometry, optional naming and preserved existing sets. WRREF0039 records actual
lesson samples at427.26–440.51s and inspected official-manual illustrations.
The ring operation is supported; exact settings and anatomical dimensions remain
unqualified. Source imagery is locator-only, with retained credits and terms.

Astra advised separate authoritative PolygonMesh face cycles rather than inferring
quads from Mesh triangles or maintaining two editable face representations. Adopt
triangles/quads initially, deterministic fan delivery and Cylinder.control_mesh.
Keep the legacy Cylinder.mesh path unchanged, with exact numeric/topology regression
at12/24/32segments. Reuse captured transform/selection/membership arithmetic, keeping
polygon cycles intact. Anchor-preserving winding reversal retains the diagonal.
No broad base-class migration, Blender integration or CSG is introduced.

The initial loop follows a closed unbranched quad strip. Fraction is relative to
a directed seed and endpoint correspondence is transported across opposite edges.
Check oriented incidence, every traversed face, closure and both incident cut
faces before generation. Append one point per crossed undirected edge, sort those
edges for deterministic IDs, split each visited quad into two winding-preserving
quads, and retain original vertices/memberships exactly. Optional destinations
capture only new IDs with the existing add/remove rule. No name means no new
membership, including no interpolation-based inheritance.

Traversed quads must be simple, strictly convex and planar within
max(span*1e-9,1e-12metres), span being the largest component displacement from the
first corner. Nonplanar quads elsewhere use explicit fan surfaces. Reject unsupported
open strips, triangle termination, twisted/repeated traversal and nonmanifold or
inconsistent edges. Validate all output triangles. This does not certify global
outward orientation, collision freedom, subdivision behavior or anatomical shape.

LoopCutBudget bounds capture, polygon corners/incidence, traversal, output counts,
triangulation and memberships with cooperative deadlines/cancellation. Preflight
counts before allocating output geometry; return no partial result. This is a CPU
reference topology operation, not a GPU implementation. Future acceleration needs
its own measured kernel contract. Asset action and CLI call the same polygon API.
JSON retains editable cycles; renderer/GLB consume explicit triangulated output.

Astra's independent review found no material blocker, requested numeric guards,
tolerance-boundary tests and a post-capture source-mutation test. Those checks are
included. The fresh example shows original control edges, inserted named ring and
subsequent shaping separately from delivery diagonals. Integrated gate, measured
budget and visual outcomes belong in build/loop-cut-receipt.json. Later topology
and production work remain separate capabilities.
