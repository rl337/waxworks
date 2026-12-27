# Explicit centre-visible filled bisect

Status: accepted capability design; scene agreement reviewed independently.
Requirements: MESH-16, MESH-19, DEV-05, DEV-10, DOC-02–04.
Story: modeller_builds_primitive_blockout, persona harlan_jessop.

The next directly observed tutorial operation is one filled +X temple cut, keeping
negative X. Existing bisect rejects the fresh QuadSphere's nonplanar crossed quads.
Explicit triangulated delivery preserves the already documented piecewise-planar
surface, but its cross-section contains genuine small concavities: 338 boundary
points, 44 negative local turns, worst −0.00291 radians. Raising convex tolerance
would hide an unsupported geometry case. Changing/smoothing the sphere would
alter the source to satisfy a tool restriction.

Retain convex mode unchanged. Add explicit cap_mode="star" to filled bisect and
its shared action/JSON CLI. Use the existing deterministic boundary-vertex mean
(computed relative to a boundary origin, then projected) as a candidate centre.
In its local plane frame normalize radial vectors, require all adjacent signed
radial wedges to have one strict sign with magnitude above 1e-12, and require the
principal angular increments to total exactly one revolution within 1e-8 radians.
These predicates qualify visibility from this centre and a non-overlapping fan;
they do not support every star-shaped polygon. No kernel search or fallback.

Existing single-loop, unique seam, winding, count, cancellation/deadline and final
closed vertex-link checks remain. Invalid modes fail even on no-op/open requests;
valid modes have no capping effect with fill=False. Zero/ambiguous wedges,
centres outside their visibility kernel, crossed/multiple loops and holes reject.
No global source self-intersection or anatomical correctness is claimed.

Astra advised on this restricted explicit extension and on tests for concave
acceptance, wrong-centre rejection, winding-two star polygons, degeneracy,
transformed/scaled frames, actual sphere delivery and resource/named-set behavior.
The initial reference path explicitly triangulates before bisect. The subsequent
injected-layout/local-cut ADR adds an opt-in local piecewise path, preserving
uncrossed quads rather than converting the entire production surface.
Original shape and the unchanged jaw are retained. The tutorial plane x≈0.79R is
an image-derived estimate; Waxworks' 1e-9 m tolerance is numerical, distinct from
the displayed Blender threshold0. One cut is reproduced, with no automatic mirror,
jaw cut, neck, joining or previous rejected scene imported.
