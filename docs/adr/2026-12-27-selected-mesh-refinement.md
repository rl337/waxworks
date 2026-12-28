# Select edge eligibility for conforming refinement

Status: implemented, acceptance evidence reported by the check gate.
Requirements MESH-31, MESH-25; story modeller_builds_primitive_blockout criterion52.

A nonlinear deformation sampled only at long, thin triangle corners can create an
unwanted near-fold even when the continuously mapped original surface is smooth.
Conforming refinement must run on the undeformed source before reevaluating the
field. Subdividing the already-mapped triangles preserves the error.

Extend the existing injected SurfaceKernel/refine_mesh path with optional explicit
VertexIndices. Both endpoints must be eligible for an edge split. One shared
midpoint inherits eligibility for later passes. Incident faces use the same point
even with unselected vertices; no additional closure midpoints are required by
this algorithm. Selection promises edge eligibility, not unchanged outside faces.
Omission preserves global behavior; empty selection is identity. Validate IDs at
capture. Original coordinates/order/IDs/named sets remain exact; new points join
named metadata only through an explicit capture name. Face/edge ancestry remains.

Report eligible-region lengths and unsatisfied eligible-edge count separately
from whole-mesh quality. Existing atomic count/depth/cancellation bounds remain.
The CLI exposes the same action through --vertices. Core has no reference-file,
Blender-runtime, implicit-download or new GPU dependency.

Original synthetic closed-strip tests compare nonlinear-map sampling with analytic
normals/interior heights, including a regular control and refinement-after-mapping
negative control. Private real-patch measurements qualify selected tolerances
separately; neither the feature nor a passing solid check certifies character
likeness. Genuine corners and inherited defects require separate diagnosis.
Astra reviewed the contract and implementation evidence before the head trial.

The private expanded/oblique fixtures also exposed unnecessary induced-edge work
from vertex-union requests. Explicit split_mesh_edges now supplies one-pass pair
selection using the same unchanged red/green templates. The checked action
independently validates requested midpoints, metadata, parent-face coverage and
orientation. Bounded raw-pair validation precedes canonicalization. This is a
standard mesh operation; source-specific adaptive policies remain private and
must qualify their sampled error, stopping and total budgets independently.
