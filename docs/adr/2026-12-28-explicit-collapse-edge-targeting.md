# Fixed source-edge eligibility for endpoint collapse

Status: accepted contract; private feature-repair acceptance is separate.
Story: `modeller_builds_primitive_blockout`, criterion45. Requirements: MESH-33,
MESH-36. Entry points: PolygonMesh.collapsed_edges, AssetActions.collapse_mesh,
SurfaceKernel.collapse and assets collapse-mesh.

Vertex protection guarantees survival/position, not a particular collapsed edge.
A permitted endpoint can instead be deleted into a protected shorter neighbor.
An explicit edge request is needed to isolate a local modelling experiment.

Add optional `edges`: None preserves legacy global selection, including the old
injected invocation. An empty list/tuple selects none but still validates and
returns a fresh identity. Nonempty bounded raw pairs must be existing captured
source edges with distinct builtin integer IDs. Normalize orientation/order and
deduplicate only after checking the raw request bound. Source IDs remain until
final compaction; an edge with a deleted endpoint is never retargeted to its
survivor. An originally requested edge whose endpoints survive may still be
considered with current incident geometry. Choose deterministically by current
length then source IDs. All length/protection/link/area/orientation/cluster/static
solid guards remain authoritative; inadmissibility never permits a neighbor.

Record canonical requested pairs, actual ordered deletion/retention steps and
per-target outcomes. Expose small outcome categories rather than stable internal
branch reasons: collapsed, not-short, protected, rejected-by-validity-checks,
removed-by-another-target-collapse, count-limit. A count-limited target is not
claimed otherwise admissible. Remaining-short-edge diagnostics concern only the
allowlist when explicit; pairs there and in target outcomes use source IDs.

For explicit calls, capture the source and requests before delegation. Verify the
injected method accepts targeting before execution; do not catch arbitrary kernel
TypeError as a capability signal. Independently replay returned steps against the
fixed source allowlist and current edges; verify per-step simplicial/affected links,
area/orientation and cluster radius, protected survival, count/point bounds, complete
coordinates/faces, source-face ancestry and named memberships. The kernel retains
complete static-solid qualification; replay is not a second global intersection
certificate. Post-validation uses the same cumulative deadline.
A backend returning a valid collapse of an unrequested edge is rejected. Omitted
selection retains existing injected-kernel compatibility. No change to MeshEdit
active selections, automatic matching, edge-set inheritance or target retargeting.

Original neutral action/CLI/functional regressions cover a shorter unrequested
neighbor, captured request mutation, endpoint removal without retargeting,
malformed/over-budget requests, ineligible targets, protection, count/cancellation,
injected legacy/incorrect backends and deterministic request ordering. The private
head retries use one original edge per region and retain all form criteria.
