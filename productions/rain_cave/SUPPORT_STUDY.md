# Block and plank supports

References inspected: Ernest Maier's CMU Shape Guide
(https://ernestmaier.com/cmu-shape-guide/) and West Fraser's dimensional framing
lumber guide (https://strengthinlumber.com/what-is-dimensional-framing-lumber/).
Common two-core nominal 8 × 8 × 16 inch blocks are modelled at actual 7⅝ × 7⅝ ×
15⅝ inches. The dressed 2 × 12 plank is 1½ × 11¼ inches, cut to 1.65 metres.
The Cromwell 8×8×16 regular-weight CMU drawing additionally supplies 1 5/16-inch
face shells and 1-inch end/centre webs. Core corner radius (18 mm), 2 mm
chamfers and the shallow end recess are reference-inspired artistic parameters.
Drawing: https://d85bc6ea86296c327d7f-fc14fae93feb1cf1ff31873061ee8f7d.ssl.cf1.rackcdn.com/528/159/8x8x16.pdf References are linked; no third-party imagery is copied.

`support_props.py` owns typed, explicit meshes. Concrete cores are genuine through
openings, with chamfered lips and slight edge irregularity; the material includes
aggregate variation and pores. The weathered plank uses the existing exposure
model with bevels, cupping, twist and explicit checks. Vessel feet are seated on the
highest sampled contact around their base to prevent intersections with the warp.

Placement: 18 dinging bottles on one plank spanning two upright blocks; four tins
on three side-laid blocks (1–2–1); eight wind bottles on four blocks (1–3–3–1),
with the single-bottle blocks upright. Instrument identities and impact samples are
preserved; release paths follow the relocated contact points. Close-up framing is
widened for the new group extents. Label rotations use the seeded scene generator;
tins use the original illustrated wrap labels, including information panels.

## Preview lighting

The solid shadow map excludes glass. A bounded hollow-cylinder proxy uses the same
RGB absorption coefficients as the camera-path glass shader for coloured shadow
transmission, subtracting the hollow air interval from the glass path. Rotated
paper labels block transmitted light. A local base-contact term and a directional
sky approximation keep contacts readable in shade. These are explicitly preview
approximations: silhouettes do not exactly follow bottle shoulders, diffuse sky is
not fully integrated, and there is no caustic focusing or energy gain. Direct sun
and cloud attenuation gate the directional contribution. The camera-path shader
also applies support shadows when a ray terminates on opaque receivers.

## Verification

`check_supports.py`: actual sizes and open cores, support counts, bounded foot gaps,
30 distinct label rotations, and unchanged score impact samples. The independent
64-ray BVH/brute-force check passes (maximum 623 nodes visited, within the 1024
traversal budget). `run_checks.sh` passes. Browser compilation and all three group
views inspected. Live rendering remains noisy; the existing cached multisample
preview is available, and the cache version has been invalidated for this layout.

Placement refinement: seeded rejection sampling uses each platform's full usable
footprint, with 12 mm clearance from its edge and between container footprints.
There are no fixed rows or evenly spaced slots. Membership in each musical group
and support occupancy stay fixed. Sampling is bounded to 4,000 attempts per object.
