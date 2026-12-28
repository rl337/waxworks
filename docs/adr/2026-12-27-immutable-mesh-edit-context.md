# Immutable selection-based mesh editing

Status: accepted first slice (MESH-37; primitive-blockout criterion58).

A tutorial action inventory distinguishes the observed gesture, inferred modelling
purpose and native operation/unsupported gap. Whole-course metadata is not evidence
that its media or actions were reviewed. Source-specific action observations and
human-building recipes remain private; generic editing belongs in core.

Provide PolygonMesh.edit() and AssetActions.edit_mesh() returning an immutable
MeshEdit. It contains only captured polygon geometry/metadata and canonical active
IDs. Every selection/transform/naming returns a new context; materialize returns
fresh polygons. The first selection is all, select replaces it, and names/boxes
resolve at selection time. Later transforms/set storage retain active IDs.
Use existing selectors/algebra and explicit evaluated pivots, default origin.

Delegate existing functional transforms and named-set operations; do not introduce
another executor, Config lookup, callback/command registry, history or persistence
format. This layer is eager internally, even though its public values are immutable.
Service-backed modifiers stay at their existing typed boundaries after explicit
materialization. Direct old mesh APIs remain unchanged.

Include one topology operation with an actual identity contract: the existing
closed-strip loop cut preserves old IDs/coordinates/sets and appends new loop IDs.
It intentionally replaces active selection with just those new IDs, irrespective
of prior selection and capture-name union/removal. The seed edge uses current IDs
and drives traversal independently of active vertex selection. Unsupported strips
and budget stops are atomic. Other topology selection transport is not inferred.

Loop-cut wrapper work shares a cooperative wall deadline, forwarding remaining
seconds to the existing operator and checking post-result capture. Transforms
retain their existing count-bounded semantics; there is no chain-wide timer.
No GPU/backend speedup is claimed.

Astra reviewed the selected-context architecture, application/domain boundary and
the append-only loop-cut extension before implementation. Original offline action,
branching, membership, pivot, direct-API and existing-CLI tests qualify this slice;
private course studies and visual acceptance are separate. General sculpted-path
feature authoring remains unimplemented, rather than becoming a named wrapper
around a failed point map.
