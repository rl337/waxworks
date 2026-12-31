# Private shared mission clock for unit previews

Status: accepted for a bounded private cinematic mockup; flight engineering and
final edited visual acceptance remain open.

The production-unit story and RENDER-06 already separate source footage, render
assembly and layout. A multi-camera mission also needs physical event time:
independent source-frame numbers cannot establish simultaneous observations.

Keep one production-owned evaluated world and exact rational source-to-mission
mapping. Scene placement, spacecraft pose, mounted cameras, weather sampling and
system-map diagnostics consume that mapping. Physical exposure is a separate
quantity from output cadence. Source windows are chronological within each unit;
an edit may deliberately select them in another order.

The private adapter reuses the established UnitActions, checkpoint, encoder and
leased worker contracts. Raw-footage cache identity excludes edit selection but
includes world, cameras, mapping, weather interpretation, quality and runtime.
The immutable request identity fences publication against changes to inputs or
weather generation. A complete review identifies one manifest and clock; retain
the previous complete review until a replacement passes its checks.

This does not add a public ephemeris API, flight solver, scheduling abstraction
or simulation format. Private numerical and visual receipts qualify the selected
mockup separately. Sampled clearance is not a continuous collision proof; ideal
optical readability does not establish detector performance. Impulsive paths
need an independent propulsion design before any feasibility claim.
