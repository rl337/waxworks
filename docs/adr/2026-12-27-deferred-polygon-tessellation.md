# Deferred boundary-only polygon tessellation

Status: implemented narrow MESH-30 slice; criterion42. Astra advised the design.

The tutorial neck is a32-sided capped cylinder with64authored vertices. Legacy
native fan caps add two authored controls and cannot merely be hidden at export.
One PolygonMesh now supports additional qualified simple strictly convex planar
5..256corner faces. Preserve existing3/4rules, exact centre-fan defaults and IDs.
Explicit PolygonCaps/CylinderCaps construction strategies provide the new caps.

BoundaryOnlyTessellation captures a source snapshot and versioned v0fan policy.
It reports logical counts before allocating delivery. The shared action/JSON CLI
returns an independently captured TessellationResult containing geometry,
source-face lineage and canonical source identity. The boundary-only policy adds
no vertices; authored sets and empty names remain exact. Temporary validation
triangles are not a stored delivery cache. No new service registry or provider.

N-gons use a translated/scaled local-plane and all-edge half-plane certificate,
with coordinate precision rejection, length limits, resource preflight and
cooperative checks. Existing triangles/quads retain their diagonal behavior.
Selected edits requalify n-gons; invalid planarity/convexity fails without source
mutation. Unqualified bisect, plane split, symmetry, loop cut and subdivision
reject n-gons deliberately. Export/render use explicitly resolved delivery.

Do not let rendering tessellation redefine subdivision controls or silently
change interpolated paint fields. Central rings, concavity, holes, optimized
triangulation, attribute transport and n-gon-consuming subdivision need separate
contracts. Preserve old production editions; the new private neck edition maps
old rimIDs1..64 to new0..63 and removes only the two cap centres.

Evidence: tests/test_mesh_tessellation.py covers actual action/CLI, coverage,
winding, volume, lineage, sets, capture ownership, explicit transforms, invalid
faces, unsupported operators, cancellation, budgets and deterministic JSON.
Private source/export/browser/cold-rebuild receipts qualify tutorial fidelity.
