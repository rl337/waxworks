# Supplied-direction inward shells

MESH-39, modeller_builds_primitive_blockout, criterion67.

The planar-head lesson duplicates an eyeball sphere, separates its hemispheres,
rotates them and adds inward thickness. Generic automatic-normal Solidify would
introduce more policy than this construction needs. Use one captured triangle/quad
disk, positive metric thickness and explicit unit outward directions instead.
Spherical directions are supplied by the private recipe, not inferred as anatomy.

Keep outer coordinates, IDs and historical sets. Append inner copies, reverse
inner faces and close one simple boundary with quads. A destination name captures
only generated inner IDs under existing membership rules. Expose deferred counts
and explicit materialization through PolygonMesh and AssetActions. No kernel or
provider lookup is introduced; this is a pure CPU construction with existing
static solid qualification. Reject malformed input and invalid output atomically.

Fixture tests precede tutorial use and exercise planar and radial geometry,
rotated/mirrored/exported delivery, bad fields/thickness/topology, over-thick
collapse/inversion, immutable capture, sets and budgets/cancellation. Existing
intersection predicates are reused, not weakened. There is no automatic-normal,
even-thickness, arbitrary offset, GPU or generic Blender modifier claim. This
increment has an API action; a CLI adapter is an explicit gap. Source metadata
and head/eyelid proportions remain private. No external implementation copied.
