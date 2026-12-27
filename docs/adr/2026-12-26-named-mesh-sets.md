# Mesh-owned named sets and explicit membership updates

Richard requests persistent named regions, set algebra and optional capture by
creation/edit operations, so later shape or appearance work can reuse selections.
Reusing a destination accumulates by union; inverted membership subtracts. Names
are opt-in. New vertices do not automatically inherit arbitrary memberships.
Existing set members follow supported topology changes, and deletion removes
members from every group. These are hard selections, separate from influence
weights and shader attribute domains.

After investigation and Astra consultation, add one owned Mesh.vertex_sets mapping
of names to immutable VertexIndices. Copy/normalize input mappings at construction;
capture validates the current canonical values and freezes a sorted representation.
Direct raw-list insertion is malformed. Legacy geometry remains mutable, so direct
reordering cannot promise semantic correspondence. Persistent element identities
are unnecessary for the current topology-preserving operations and explicit deletion.

Use VertexSet(name) for current snapshot lookup; vertex_set(name) retrieves fixed
IDs. No bare-string selector or expression language is introduced. VertexIndices
provides union/intersection/difference/symmetric_difference and |, &, -, ^, using
bounded canonical merges. Set algebra alone registers no name. with_vertex_set
adds/removes from a destination and returns fresh geometry. Existing affine
methods optionally capture their resolved input selection; identity and stationary
vertices still participate. Selection resolves before membership updates. Missing
destinations start empty and explicit empty sets remain present.

Batch metadata remains host-owned. Capture named sources, resolve names to IDs,
compile metadata updates, then send geometry/matrices/IDs without names to the
injected kernel. Bound unique captured inputs plus every output by aggregate
membership and set-entry limits, counting empty groups too. Compute resulting
memberships before kernel execution, allowing removal to fit a smaller quota.
Mutable output mappings are independent; immutable membership values may be shared.

Implement one narrow deletion: remove selected vertices and incident triangles,
retain all other vertices including isolated survivors, preserve face order/winding,
and remap every set with explicit old-to-new correspondence. Pure deletion has no
affected output IDs; a supplied destination survives remapping or becomes empty.
Keep the existing nonempty mesh contract. No hole repair, orphan cleanup, loop
cutting or general attribute propagation is implied. Asset action and CLI share
this exact implementation.

JSON preserves named memberships as optional name-to-array data. GLB extras use
each mesh's single primitive POSITION index domain, expanding membership to all
copies after UV splits. Geometry, UV correspondence and sets use the same snapshot.
These Waxworks extras do not establish external-editor restoration. OBJ emits a
fixed omission notice. Existing renderers consume the same geometry without
interpreting names. No WeightedMesh migration or GPU implementation is introduced.

Astra independently reviewed the implementation and requested strict capture
values, incremental constructor bounds, captured-state export and a reconstruction
preservation audit. Those corrections and regression checks are included. Final
integrated gate results belong in build/named-sets-receipt.json. Remaining tutorial
capabilities require direct operation review and their own contracts before use.
