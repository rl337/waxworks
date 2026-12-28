# Building a body that moves

Start with one movement and a strip of visible skin. Work backwards to the
structures that could produce that movement, then build forwards from the
skeleton. This gives each piece of anatomy a job and a way to test it.

Use this chapter across species. Keep a companion chapter in the production
with its coordinate conventions, source files, supporting evidence and known
approximations. Use the [regional contract](requirements/anatomy-physiology.md)
for numerical targets and the [review form](../.cursor/skills/anatomy-physiology-development/review.md)
for individual experiments.

## 1. Choose a movement that exposes the problem

Define what the camera must see. For a hip, try a side view of weight transfer
and a rear view of the transition into a squat. Mark the frames where support
changes, the limb reverses direction and the subject returns to rest. Keep
one movement and one view out of fitting. Choose representative and extreme
body proportions before tuning anything.

Draw a dependency chain for the patch. For example, a pelvic landmark sets a
muscle origin. The origin and a moving insertion constrain a path. The path
and its cross-sections determine the envelope. Contact with neighbouring
tissue redistributes that envelope. A sliding outer layer carries part of the
displacement into the skin. A visible dent can start anywhere along this chain.

## 2. Build the reference body

For a human visual comparison, build a custom reference-person instance before
judging deformation. Match relevant skeletal proportions and regional resting
tissue distribution with evidence-bounded controls, separating muscle and
non-muscle contributions where supported. Record unknowns and missing controls.
An occupation label or internal study preset cannot supply that match. Fit
camera/pose separately and freeze morphology across comparison poses. Control
and candidate use the same custom instance; reserve views and reopen failed
calibration separately.
Internal simulation bodies test failure and robustness, not automatic agreement
with a photographed person. The enduring actor keeps its own build.

Validate payload dimensions, encoding and physical units before binding measured
parameters. Keep acquisition crop and aggregation explicit: an atlas ROI cannot
silently become a complete muscle or an individual person's anatomy. Recheck a
volume-controlled mesh independently, but keep its enforced volume residual
separate from shape acceptance. A conditional point model in an ultrasound image
plane is not a tissue simulation; temporal synchronization alone does not supply
spatial registration or persistent material elements.

For sensor trials, keep numerical decoding, continuity and signal-quality checks
separate from measurement interpretation. Channel order, units, gains, offsets
and processing provenance need explicit evidence; plausible magnitudes do not
establish them. Record actual timestamp spacing rather than assuming the stated
nominal rate. Trial-specific extrema and supplied processing may depend on a
held-out trial, so they cannot silently become training-only calibration. Freeze
whole trial IDs and document quality screening before fitting. A source baseline
trial is not automatically physiological rest or zero load.

For a native-signal response experiment, freeze the subject/trial split and fit
scaling and coefficients from calibration trials only. Balance unequal trial
lengths explicitly, retain a training-only constant baseline and report task
results as well as aggregates. Associated source code can clarify channel names
without proving acquisition-binary provenance or physical units. Added image
coverage from the same capture remains one source; timestamp matches outside a
numeric record must not be turned into synchronized samples or a clock correction.

Ask narrow questions. Where does the attachment begin and end? Which side
of a prominence does the tendon pass? Which structures can slide relative
to one another? Use two independent descriptions to establish relationships.
Use registered images or measurements to constrain distances. Record what
the source actually shows, including side, pose, scale and loading. Preserve
the original observation separately from the fitted value.

Choose a root frame and label axes, handedness and units. Fit rigid landmarks
first. Compare unused landmarks before adjusting local contours. Store length,
breadth and depth independently where the evidence permits. Fit each segment
in its own frame, then articulate it. Verify left and right by transforming
a known landmark into world space and back. Check joint centres through the
whole motion before attaching soft tissue.

## 3. Give structures appropriate geometry

| Structure or behaviour | Representation to try | First check |
| --- | --- | --- |
| Rigid support | Registered bone surface with named landmarks | Joint congruence and clearance in motion |
| Long tensile structure | Rod with path, material coordinates and cross-sections | Endpoints follow footprints while guides slide |
| Broad attachment or sheet | Shell with local thickness and fibre directions | Side, orientation, tension and slack |
| Compressible interface | Local compliant patch with a rest gap | Load and recovery during approach and release |
| Bulk tissue or cavity | Closed oriented envelope with a volume target | Closure, inversion and per-frame volume |
| Visible skin | Persistent surface samples over sliding layers | Silhouette, sliding and continuity |

Bind an attachment to a triangle and barycentric weights or a distributed
footprint in bone space. For a triangle with vertices A, B and C, the anchor
is aA + bB + cC with nonnegative weights summing to one. Re-evaluate after
posing. Remap and recheck the footprint if topology changes. A sliding guide
may move along a surface. Measuring that motion as attachment drift would
penalise the intended behaviour.

Transport section frames along the path without arbitrary flips. Preserve
material sample identity across frames. Give the belly and tendon separate
rest lengths and responses. As a first estimate, if a uniform segment shortens
to 90% of its length at constant volume, its area grows by 1/0.9 and each
radius by about 1.054 under uniform radial scaling. A shaped muscle needs a
local profile and a closed-volume check. Its neighbours limit where it can
expand. Check each structure before summing volumes because errors can cancel.

## 4. Separate pose, effort and load

Use the same joint trajectory for a passive trial and a resisted trial.
Author initiators, primary and secondary recruitment per phase. Let unnamed
muscles follow their attachments and contacts without active drive. Hold
the joints still and vary effort to see whether the shape responds independently
of path length. Then hold effort fixed and vary pose to isolate passive stretch.

For each sample, pose the skeleton, update footprints and routes, apply active
and passive shape response, then resolve volume and contact together. Repeat
within a declared tolerance and iteration budget. Report the residual if the
two constraints fight. Add gravity in world coordinates and transform loads
into local frames. Compare supported and unsupported poses. Keep numerical
load estimates distinct from measured forces.

## 5. Diagnose contact before smoothing skin

Classify a suspect pair by its intended relationship. Check for a shared
attachment, sliding contact, a missing interface or a forbidden crossing.
Inspect depth, duration, location and affected area. A triangle count alone
depends on tessellation. Test an unloaded pose, peak load and release.

For example, if moving an origin onto a supported footprint increases tendon
contact, inspect the wrap guide and neighbouring support. Replay the old
route, new origin alone, new guide alone and both changes together. Keep the
supported origin available even if its isolated trial loses. Adding padding
solely to reduce a score can hide a misplaced bone.

## 6. Construct and judge the surface

Carry stable samples from the deep envelope through fascia, fat and skin.
Separate displacement along the surface from displacement normal to it.
Track a landmark and nearby skin samples through a motion cycle. A persistent
offset after unloading warrants a check for accumulated slip or a changed
rest state. Check seams where a detailed patch blends into simpler anatomy.

Replay identical cameras and lighting with one layer disabled. Measure the
change in silhouette, local curvature and surface displacement. Compare both
versions against independent observations. A small visual change may still
matter if removing the layer destabilises a neighbouring joint. Review normal
speed first, then inspect the worst frames. Apply the intended shot tier and
record what remains unmeasured.

## 7. Starting a cat from this method

A useful first experiment is one hindlimb accepting weight during a step.
This is a proposed exercise, with no feline measurements assumed.

1. Gather a scaled feline skeletal reference, two independent anatomical
   sources and side and rear footage with identifiable contact phases.
   Reserve another stride for verification. Record subject differences.
2. Mark the pelvis, limb joints and paw contact in the same phase. Ask which
   landmarks can be located reliably and which are obscured by coat or pose.
   Leave depth uncertain where only a single view exists.
3. Reconstruct the support chain from paw to pelvis. Check planted contact,
   joint travel and trunk motion before fitting a single muscle. Use an
   explicit boundary for the rest of the body and record its assumed load.
4. Select one route crossing the hip. Identify both footprints, intervening
   surfaces and supporting tissues from feline evidence. Build the passive
   sweep first. Compare unloaded transport and loaded stance before assigning
   phase-specific recruitment. Mark inferred effort as provisional.
5. Add a skin patch and render a separate coat outline if needed. Compare
   like surfaces. Test the withheld stride and a second build. Expand into
   the trunk and other limbs when their influence limits the experiment.

For a dog, start a separate profile and repeat registration and evidence
selection for the intended build and gait. For an invented species, identify
the analogue behind each retained relationship and test the consequences of
changed proportions. Share the construction procedure and diagnostic tools.
Keep approvals scoped to the actual animal, parameter range and movement.

## Maintaining this chapter

When a method changes, revise its explanation, example and check together.
When a production changes, update its chapter's source map, assumptions and
limits alongside the code. Keep trial logs in the production notes. A reader
should be able to reconstruct the current model without replaying its history.

## Separate route corrections from material response

A path can meet its attachment and contact targets while carrying the wrong
amount of material. For a ribbon with unchanged cross-section, a longer path
usually encloses more volume. Log arc length and closed volume side by side
for one named structure, side and build. Compare the fitted ribbon with the
same structure at rest and with its input in the same pose. Preserving the
input volume during one correction can still preserve an earlier error.
Decide on a material law before interpreting any apparent volume change.

When a combined change improves contact but folds a structure, locate the
first bad frame and replay each changed route on its own. Record which
component produced the fold and which produced the relief. Reserve new
frames for the selected recipe and keep their results separate from any
repeated validation set. A new frame from a known clip tests interpolation
within that clip. A different behaviour or subject needs separate evidence.

## Bind once and test the space between poses

When the joint has a clearance offset in the parent frame, compute the
reference length and volume from the unposed bone, its neutral attachment
and that fixed offset. Inverse rotation of the posed endpoint also rotates
the offset. Check the stored reference for constancy over time and on each
side. A zero residual against a moving target is misleading.

When shortening a ribbon, favour expansion on straighter sections and keep
the footprint fixed. Test for non-adjacent face crossings after projection.
If a new crossing appears, exclude the affected neighbourhood from expansion
and repeat within a fixed budget. Record existing defects and new defects
separately. Check every frame of a representative movement, including the
frames between selected extremes.

For skin coverage, give each direction a material grid and compare pressure
under identical poses with and without the added panels. Prevent overlapping
views from applying the same load twice. A patch projection cannot identify
which layer is in front through an occlusion. Keep the raw charts available
beside the blended preview. Never add overlapping material budgets as if
they described independent volumes.

Treat temporal history as part of the input. A fibre model that relaxes
over time can give different loads in a continuous movement and a selection
of still poses with identical joint angles. Run the control and candidate
with identical frame spacing. Verify that each side retained its preceding
state. Parallelise independent subjects or carry complete state through
checkpoints before splitting a movement. Report pose sampling and continuous
motion as separate experiments.

## Expand a limb through its support interface

Audit the existing parent trajectory before adding a hand or foot. Declare
the frame, units, landmark meaning and root travel. A measured malleolus height
can constrain an ankle proxy without establishing the joint centre. Keep that
inference visible. Replace the old distal surface once and transport affected
tendon attachments with the new frame.

Compare a rigid control with articulation on the same persistent mesh and
parent inputs. A hard bend against a fixed toe web can create crossings despite
stable total volume. A finite bend zone can carry the web with the toes; check
its inside radius, topology, vertex links and geometric intersections. Preserve
failed recipes before making repairs.

Measure each intended support marker's separation and tangential travel.
Translating a surface to its minimum height places it on the floor by
construction. Record that translation and the controlling vertex, then check
the other contact markers independently. Prescribed toe counter-rotation can
demonstrate a support constraint but cannot establish tissue loading. Report
any ankle and knee changes against the original trajectory separately. A valid
isolated foot does not establish continuity with the leg or whole-body balance.

When a distal contact fails, hold the material marker identities fixed and
separate neutral plantar shape from bend transport. Compare each change alone
and together. Lowering a plantar surface while retaining its dorsal landmarks
changes thickness; shifting a whole ring also moves the dorsal surface. Name
the intervention accurately and measure its relation to the joint axes.

A distributed bend can match a rigid hinge at its distal boundary while
compressing material inside the bend. Check arbitrary distal points against
the hinge transform, proximal points against rest, and local edge lengths
alongside closed volume. Preserve the actual ankle target when placing each
candidate. A residual with a fixed ankle and one set of distal angles shows
incompatibility with that tested combination; it does not establish that every
possible foot pose would fail.

For a fixed-ankle contact solve, freeze material footprint targets before
optimisation. Establish whole-surface plane clearance first, then minimise
tangential error subject to those constraints. A large sliding residual must
not buy penetration. Select the least changed pose among equivalent contact
results, and check the returned geometry independently of optimiser status.
Report required contacts and additional actual contacts separately: a nominal
heel-to-forefoot schedule can legitimately produce a flat solution throughout.
Check both solve orders, intervening phases and support/swing boundaries.
Keep plane support, tangential locking and motion agreement as separate results.

When reopening the parent trajectory, compare ankle locking with re-solved
knees against a compensating world-root motion. A shared ankle excursion can
be removed by translating the complete declared body boundary in the opposite
direction. That preserves relative articulation while changing motion against
the ground. Store root-local positions and apply the world transform once;
leave angles and activation scalars untouched. Keep the ground and footprint
targets fixed. Check the pelvis and a declared trunk-interface proxy as well
as the feet. Transport an old skin envelope rigidly when its field assumes a
fixed root, and report inherited defects separately from new ones. A planted
lower-body result still needs independent whole-body balance evidence.

## Account for the whole body before screening balance

Use one mutually exclusive segment-mass ledger, including head, neck and hands.
Do not add organ masses to an already complete torso allocation. Keep published
population fractions separate from inferred mass-centre locations and document
rounding normalization. Register upper/lower frames with a proper rotation,
checking anatomical sides, anterior direction and joint axes as well as points.

For a held-pose gravity screen, derive the support polygon from actual sole
contacts and report mass-centre projection separately from foot locking. Bound
each polygon edge over declared location uncertainties. A negative lower bound
alone does not prove every permitted model is outside. Treat engineering ranges
as assumptions, and keep dynamic balance, torques and friction unverified.

## Test coupled deformation before fitting a region

For a continuous character performance, build a persistent bind surface before
posing it and keep source observations separate from authored transitions.
Freeze the support schedule and material sole targets before solving the legs.
Check actual surface clearance as well as the markers, including times between
exported keys. Review landing velocity separately from position continuity.
Keep keyframe export parity distinct from agreement between interpolation curves.

Check sparse weight normalization before binding; dropping small influences can
introduce discontinuities where the retained bone set changes. Report regional
edge/area changes and inspect their locations. A closed triangle skin, positive
area and sampled collision clearance do not establish a production deformation
cage, calibrated tissue volume or continuous-time absence of self-piercing.
Collision diagnostics must state whether they include shared-feature faces.

Fix the attachment points and drive only the active fibres. Check the
signed volume of each tetrahedron as well as the total for each body.
Give the covering sheet its own mass and tensile response. Compare the
same motion with contact disabled and with one muscle idle. A moving
passive surface alone cannot identify the path of load transfer. Retain
an independent penetration check and report which interfaces it samples.

## Separate pose preference from constraints

A preferred pose distribution can guide authoring without defining pain or a
hard anatomical limit. Declare the control convention, preferred centre, central
scale and broader tail scale; an authoring coordinate need not be a clinical
joint angle. Keep reference observations separate from chosen numeric values.
Both scales must affect the cost. Compare zero, fixed and activity-dependent
preference against identical authored targets, fidelity weights and body build.
Vary only the declared context weight when comparing activity dependence.

Protect world contacts and root/lower-body motion explicitly. Report target
angle, actual composed orientation and hand displacement independently of prior
cost, including drift in the weighted surface near protected regions. Lower
weighted cost alone cannot establish more realistic motion. Smooth context
weights do not repair inherited rig discontinuities. Verify deterministic pose
replay, transition velocities, export keys and between-key contacts separately.
Keep an opt-in authoring study distinct from accepted acting deformation.

## Share human construction across independently fitted people

Use male and female direct references when developing common human regions.
Represent shared anatomy and construction in common regional types, with each
reference person's proportions and section profiles supplied independently.
A female instance is not a uniformly scaled male instance; one person's results
do not validate either sex as a population. Introduce a subtype for meaningful
structural or behavioural differences, not just a preset label. Execute both
profiles through the common constructors before claiming support for both.
Keep uncertain display scale distinct from source-reported stature, especially
when other people in the library have measured heights.

To isolate shoulder shape from skinning, compare unchanged geometry/weights,
geometry only, weights only and both under identical poses and views. Reusing
an unchanged actor to evaluate its weight field on new vertices fixes the
spatial bind-weight rule; it does not preserve material weights across changed
topology. Report four-influence feasibility and conservative redistribution,
including rows left unchanged when adding a bone would exceed the limit.

Separate shoulder contour reversal from legitimate deltoid prominence. Measure
leg width/depth at anatomical stations, keeping a calf belly distinct from
knee/ankle size. Compare exact surface sections or registered samples when
extraction changes topology. Bound local sliver repairs cumulatively, preserve
neighbour orientation, re-evaluate weights and recheck posed geometry. Retain
failed weighting alternatives; a visually favourable silhouette cannot waive
confirmed surface crossings or contact failures.

For a neutral head-contour study on a persistent mesh, preserve material vertex
weights when vertex identity and topology remain unchanged. Separate that
geometry-only experiment from any later binding revision. Protect the head/neck
attachment with spatial support that still permits anterior chin shaping; a
height cutoff alone can freeze the feature being studied. Recompute normals and
bounds, measure displacement, area and edge conditioning, and sample the local
morph Jacobian before posing. Check neck blending, neighbouring ears/nose and
actual contacts under the original motion. A smooth function or positive sampled
Jacobian is not a global injectivity proof. Broad silhouette improvements on a
coarse diagnostic skin do not establish eyelid, mouth, expression or likeness
acceptance. Keep restricted research references separate from production assets
and do not interpret locator archival as permission for broader source use.

## Integrate explicit facial components and exported controls

A substantial facial rebuild needs an explicit surface and feature-loop
connectivity, with owned eyeballs and a mouth interior. Preserve the existing
body-side attachment and declare which old vertices and complete triangles are
retained. Require one actual ordered neck boundary; selecting the largest of
several loops is not a repair. A collar should follow the retained neck position
and tangent before transitioning to the jaw. Check the primary skin and each
owned component separately, then check their geometric relationships together.

Evaluate facial controls in bind space before skeletal skinning. Separate
upper/lower lip and cavity ownership; a height mask alone cannot define a jaw.
Preserve the intended hinge excursion while blending the new under-chin skin
into a fixed neck. Construct lids with distinct ordered loops around the globe;
vertex clearance does not prove triangle clearance. Near-closure with a guard
gap is not complete contact. Do not exempt entire face regions from crossing
checks because some contacts are intended.

Export compact position and normal morph targets with an explicit common order
and component inventory. Independent control groups must not be globally
normalized as skin weights. Validate index range before conversion. Check stored
knots, intermediate controls, combinations and exported time interpolation;
linear weight keys can cross authoring knots differently from the source curve.
Separate analytic-to-morph approximation from source-to-export fidelity and
report both global and predeclared external-surface normal errors. More targets
can refine interpolation but cannot repair invalid endpoint geometry.


## Production cast studies

Use the production's stable person/state cohort as the default for visible body
and deformation development. Keep skeletal identity separate from surface state:
a before/current pair normally shares its skeleton. Start with explicit authored
metric estimates and declared design ranges where calibrated dimensions are
unavailable. Generated design images provide intent, not measured anatomy.

Track each control as authored-and-consumed, authored-target-not-consumed,
evidence-derived or unknown. Verify parameter consumption in actual geometry:
measure segment lengths and sections, neutral reconstruction, component topology,
sole placement and intersections in neutral and declared pose probes. Record
requested and achieved dimensions with residuals. A section scale controls an
external envelope, not a measured muscle or fat quantity. Preserve common rig
names and hierarchy while constructing each actor's own bind frames. Validate
per-actor motion reach and contacts before reusing world-space trajectories.

Keep the six M/F percentile fixtures for engineering regression and failure
studies. Keep real reference subjects in independently calibrated profiles.
Incomplete cast cases remain visible; a shared head template is not character
likeness, and a passing neutral mesh does not establish acting-ready deformation.


For character-specific generated pose studies, pair a frozen person/state with a
stable pose ID and authored camera/support record. Supply separate pinned inputs
for selected identity, state/build and a skeleton guide; avoid treating the current
coarse mesh's visible defects as the desired anatomy. Generate independent pose
candidates from frozen identity/state parents rather than chaining all poses.
Review each candidate's identity, build, framing, camera, articulation and contacts,
retain failures and compare with the actual posed model. Archive original prompts,
seeds, input/output hashes and review in the production reference collection.
Generated stills support design exploration, not anatomical or temporal validation.

For named actor subclasses, keep shared assembly and validation on the common
human base and expose actual owned-region rest-geometry edits. A named leaf may
supply fixed parameters and specialize construction; changing metadata alone is
not mesh specialization. Declare material revision, owner/state, allowed vertices,
coordinate space, bounded displacements and provenance. Keep rest edits distinct
from bind-space pose correctives. Protect soles, head/eye interfaces and other
shared seams centrally; preserve topology, binds and weights unless a separate
explicit contract owns that change. Trusted Python hooks are not an isolation
boundary against arbitrary subclass code.

Solve motion on each actor's actual skeleton. Derive leg and ankle mappings from
source/target binds, preserve control timing and angular semantics, and audit actual
posed soles, segments and reach. Record binding changes after rest construction
separately from rest-profile changes and pose correctives. Preserve original weights
and failed ablations. Local smoothing or a small corrective is an engineering
candidate until full transition, deformation, contact and export checks support its
specific actor/state. Sampled geometry success does not prove realistic tissue or
continuous collision freedom. See the [named actor decision](adr/2026-12-22-named-actor-mesh-specialization.md).

For joint-surface work, establish explicit owned patch boundaries, fixed collars
and semantic deformation controls before changing edge flow. Keep topology-only,
transferred binding, recomputed binding and geometry-control trials distinct.
A lower edge-stretch ratio caused by deleting a tiny denominator is not a surface
improvement. Compare physical-scale edges, actual posed displacement, area and
intersections. A patch with retained triangles and editable displacement handles
is an owned surface, not a retopologized or subdivision cage.

Validate harmonic geometry fields with explicit Dirichlet conditions, solver
residuals, bounded basis sums and physical gradients. Positive coefficients alone
do not establish low posed distortion. Freeze drivers and candidate amplitudes,
retain failed trials and stop a failed branch. Keep downstream indexed attributes,
components and protected contacts traceable. See the
[owned joint decision](adr/2026-12-22-owned-joint-surfaces.md).

For diagnostic and production performances, share identity/state and a frozen
skeletal recording while composing separately owned surfaces and bindings. Compare
actual soles and deformation for each surface. Verify a portable rig in a fresh
asset-only process without authoring/simulation imports; a vertex cache is not a
rig. Preserve native mixed-cage topology separately from delivery triangles.
Record failed construction/deformation and untested viewer interoperability rather
than inferring acceptance from successful export. Existing kinematic workout
analysis and separately registered internal studies remain distinct from coupled
physical simulation. See the [dual performance decision](adr/2026-12-22-dual-character-performance.md).

When a replacement junction fails, distinguish connectivity, placement, binding,
corrective transport and triangulation errors. A coherent owned source patch is a
valid production staging step: retain explicit source indices and copy its actual
connectivity and attributes before attempting resampling. Independent nearest
points can destroy a valid surface even when every point is close to its source.
Own the full incident-face footprint of moved interfaces and verify all boundaries.
Compare retained native replay exactly, transfer fixed corrective fields separately,
and test the new attachment and remaining body independently. Describe source
reuse and unfinished retopology explicitly. See the
[source-connected staging decision](adr/2026-12-22-source-connected-shoulder-staging.md).

For coherent pelvis/thigh replacements, inspect the extracted source patch itself:
one connected component, three simple boundary cycles and Euler characteristic−1.
Order actual boundary cycles without projected-angle sorting or flattening, and
check the real longitudinal separation at every interface. Fixed collars and
source fidelity do not validate new bridges. Report the top and each calf bridge
separately, alongside retained waist and full-body intersections. State-specific
source defects can make the same construction unsuitable for another actor.

Preserve actual retained delivery triangles independently of native polygons.
Reversing a quad boundary and generating a fresh triangle fan can change its
diagonal despite unchanged vertices and weights. Verify retained face sets as
well as indexed fields. Local LBS differential analysis should distinguish blended
rotation from weight-gradient contributions on physical-scale edges. Freeze
corrective displacement/inverse-conversion limits before holdouts; stop a failed
candidate rather than increasing its bound or adding pose targets.

For visible regional form work, first render a matched neutral and posed baseline
at useful scale. A circular section loft can preserve rig ownership while missing
anatomical form. Use explicit medial/lateral and anterior/posterior section controls
in local anatomical frames; mirror anatomical meaning, not world-axis labels.
Freeze authored dimensions separately from source-person morphology. A ring mesh
is suitable only if section placement and correspondence can express the observed
landmarks; otherwise declare a separate cage-construction change.

Preserving every plantar vertex also preserves footprint and flat-sole defects.
Check feasibility before dorsal-foot edits. Expose missing toe/arch/ankle features
and avoid equating a lower forefoot or clearer calf silhouette with completed foot
anatomy. Test actual full-surface ground clearance through motion alongside sole
markers, and show plain silhouettes as well as clay views. Engineering success
cannot override a negative visual review.

For connected torso edits, test whether protected neck, waist and arm-root
boundaries permit the target contour before refining the interior. A fixed outer
rim can make a numerically valid central change visibly worse. Reject that scope
and declare broader ownership explicitly. Retain complete source lineage while
separating intentionally edited positions from exact retained-source replay.

Carry a thorax attachment change into the proximal arm in its own material frame;
radial torso projection can flatten or pull an arm section toward the trunk axis.
Preserve section shape and transport its centre/orientation consistently through
a broad transition to the unchanged distal arm. Verify the actual shared region,
incident triangles and posed surface; smooth profile parameters alone do not
establish a smooth or well-conditioned mesh map.

For an explicit replacement thorax/girdle, validate the connected four-opening
patch and readable anatomical paths before compiling weights. Independent Hermite
curves can still produce crossing strips; sampled tangents and closed topology
are insufficient. Keep the neck taper outside the shoulder opening with an
explicit intervening strip. Compare neutral shaded views, silhouettes and
legible native cage edges, then freeze geometry before pose tests.

A deliberately plane-defined arm interface may require clipping the source's
incident triangles. Share one intersection vertex per actual source edge; retain
its coefficient, complete vectors and face provenance. Check cut planarity,
coverage, winding, manifold attachment and the untouched ordered triangle data.
Linear interpolation of positions and weights separately does not exactly
preserve their product under LBS: measure posed cut-vertex approximation
separately from exact untouched-source replay and export error. Jagged inherited
cycles and new owned cycles can have different phase-conditioning criteria, but
all newly attached triangles retain the same geometry and deformation gates.

Compile binding as a separate artifact with explicit semantic anchor regions,
influence domains and complete boundary vectors. Low harmonic residual proves a
valid solve, not suitable skin deformation. Failed key poses stop full deformation
acceptance and movie work; dense protected-contact/export checks may still verify
a failed diagnostic asset without approving it. Attribute deformation to anchor
compatibility, averaged transforms and weight gradients before choosing a new
field. Keep neutral neck-form defects separate from posed shoulder failures.

Depth-led form authoring may precede deformation topology. Preserve linear-depth
units, complete camera transforms, pixel-centre conventions, silhouettes, part
labels, confidence and known/unknown masks as authoring data. Foreground supplies
a surface and free space in front; deeply occluded space stays unknown. A missing
pixel is not certified background. Keep accumulated weights separate from field
values, restrict extraction to supported cells, and report free/surface conflicts
before averaging. Temporary study caps and unsupported openings remain labelled.

Verify reconstruction on known geometry with a genuine limb/trunk gap and a
withheld view, plus missing and contradictory observations. A perfect roundtrip
of an existing poor mesh verifies machinery only. Require a second artifact whose
reference-guided camera-plane depth or silhouette edits visibly change the form;
compare edited targets, an unedited reconstruction under identical cameras, and
a new oblique view. Do not hide a new section formula behind rendered depth maps.
The extracted draft does not automatically provide deformation topology, stable
animation correspondence, muscle anatomy or whole-character acceptance.

Use a landmark/parameter ledger when relating a reconstructed exterior to its
interior. Separate visible/authored skin cues, inferred skeletal anchors, external
soft-tissue envelope hypotheses and unobserved organs. Retain source-person build,
pose, camera, grid/pixel scale, uncertainty and evidence for each. Record actual
parameter consumers and proposed/unconsumed targets. The exterior may constrain
bounds and registration, but does not uniquely determine bone offsets, muscle
volumes, activation or organ positions. Keep existing internals and contacts intact
until a separately evidenced coupled fitting study validates changes.

Tie depth comparisons to the anatomical construction that produces the visible
surface. Attachment landmarks, muscle forms, pose response and the covering
tissues generate one shared surface; render its camera-linear depth, silhouettes
and geometric normals for comparison. Depth edits may propose a target, but a
set of independent camera bulges is not a muscle construction. Keep an exposed
construction view beside the covered surface so the anatomical assumptions can
be inspected separately from their external appearance.

For each testable feature, extend the ledger with the external observation,
anatomical interpretation/reference, authored construction landmarks, bounded
muscle and covering controls, actual consumers, evaluable poses/views and
uncertainty. A front armpit contour is a useful proposed chest/shoulder feature;
record the anatomical hypothesis and covering assumptions rather than declaring
the contour to be a direct muscle measurement. Unregistered landmarks remain
authored estimates and do not become new motion controls implicitly.

Classify measured sensor depth, depth inferred from photographs, authored or
generated design targets and the model's own rendered depth separately. A photo
does not supply measured metric depth merely because it can be converted into
a depth image. Self-rendered depth tests consistency; design targets express
intent. Independent external evidence tests predicted visible features within
the declared camera, pose, covering and uncertainty assumptions.

Freeze the reference support, occlusion and feature masks before evaluating a
candidate, and report missing/excluded regions and coverage alongside residuals.
Compare regional depth where available, silhouettes, profiles and normals where
supported; do not score an inferred normal as a directly measured one. Freeze
resting morphology across views/poses and reserve evaluation views or poses.
Perturb a named muscle control with the covering and pose fixed, then compare
plausible covering, pose and camera alternatives. This establishes consumption
and model sensitivity, not the biological cause of the observed feature. Report
ambiguous or externally unobservable parameter directions. Keep direct depth
target agreement, anatomical plausibility and visual acceptance separate; a
matching surface cannot uniquely validate hidden muscle geometry or physiology.

For an explicit muscle study, first validate each rest shell and then the whole
neutral assembly, including neighbouring muscles and the declared skeletal
scaffold. Stop at incompatible volumes or crossings before fitting the covering.
An exposed construction view must show overlap and penetration diagnostics even
when presentation hides retained skin. A regional open covering is a separate
study object with a visible integration boundary, not a completed actor surface.

Qualify attachment footprints against the declared scaffold before introducing a
detour. A bone-fixed point can still lie inside or away from its intended bone
surface. Compare attachment-only, route-only and paired changes; retain the
simplest compatible result. Translate complete material sections when that is the
chosen route model, and verify widths, thickness vectors and fixed endpoints.
Report achieved continuous-surface clearance separately from sampled node targets.

For separated closed volumes, check both triangle-level surface clearance and
containment; zero triangle crossings can hide nesting. A complete floating-point
minimum search may use conservative bounding boxes and a vertex-derived upper
bound, but not an arbitrary nearest-candidate cutoff. Distinguish numerical
contact from interior winding classifications. Scope facet-contact allowances to
the actual attachment edges and retain witnesses. A conservative support-patch
certificate has its own domain and distance convention; it is not proof against
a measured complete skeleton. Refine discretization to meet an unchanged contact
tolerance instead of expanding the exemption or moving the scaffold to fit.

When comparing linear blend skinning with dual-quaternion deformation, freeze the
same rest geometry, material weights and bone transforms. Use relative-bind
transforms; handle real/dual quaternion signs together and check hemisphere
boundaries as well as blend norms over the stated sample range. Keep pure-bone
anchors distinct from authored blended attachment regions. Neither method enforces
anatomical wrapping, volume preservation or nonintersection. Check those outcomes
and the covering independently; static exports do not establish equivalent glTF
LBS playback. A deformation improvement cannot rescue an invalid neutral assembly.

When a reconstructed body looks banded, first compare the exact source with flat
geometric normals and interpolated vertex normals. A coarse cage may contain
faceted rows that its smooth preview conceals; accurate depth reconstruction can
expose them. Compare mesh and supported field-gradient shading, true-surface
fusion contributions and a smooth analytic control before attributing every ridge
to anatomy or contradictory references. Excellent aggregate depth error does not
establish smooth normals or acceptable local shape.

Keep geometric observation support separate from estimation precision. Incidence
may reduce a grazing view's influence without erasing the fact that depth was
observed. Derive angular factors from eligible metric-depth samples; reject
undefined estimates and preserve unknown space. Known background/free-space votes
must not independently authorize surface extraction. Retain view counts and
angular uncertainty, and compare errors on common masks alongside missing regions,
boundaries and free-space violations. A local noise improvement can still worsen
coverage or an inconsistent authored body; keep such estimators opt-in and do not
replace the default or hide remaining defects with shading or smoothing.

Audit moving attachment targets before solving a volume. Adjacent neutral points
with different rigid ownership may separate sharply when the girdle rotates.
Report that incompatibility explicitly. If a mixed transition is introduced,
freeze its interpolation and pure/mixed domains, preserve neutral shape, and
report deviation from the former ownership separately from solver drift. A mixed
motion target is not a material attachment rigidly fixed to either bone.

A coarse coupled material solve may permit cross-section shape changes while
retaining correspondence and exact qualified targets. Keep volume regularization,
scaffold exclusion and neighboring contact in the same problem; do not rescale
volumes afterward. Reject invalid determinant trials before nonlinear energy
operations. Projected goals and optimizer termination do not prove actual element
validity, convergence or contact. Preserve failed/rejected states with finite
continuation, iteration and time budgets.

Fine-surface transfer must reproduce neutral and shared rigid maps; an explicit
full-gradient residual correction should also reproduce constant affine maps.
Declare recovered gradients and residual extrapolation rather than implying exact
embedding. Averaged valid gradients may still invert, and coarse valid cells may
still transfer to a crossing fine surface. Check actual fine geometry, attachment
witnesses, volume, contacts and temporal/holdout probes independently. Optimizer
nearest-candidate and ray-sign approximations are not clearance certificates.


Offline moving-muscle studies require verified restart at complete numerical
block boundaries. Preserve continuation queues, witnesses, objective revisions,
optimizer state and exact protected targets. Validate identities and actual fine
geometry on restore. Charge interrupted and repeated work independently of the
last committed geometry; enforce the budget around native validation as well as
optimization. A durable state is resumable, not an accepted pose. Require a fresh
full-target assessment before covering. The private Remnant protocol is described
in [the restart decision](adr/2026-12-26-restartable-muscle-solve.md); executed
receipts, including failures and unrun motion, remain in the production.


A saved nonintersecting numerical endpoint may still fail bone support, positive
muscle separation or stationarity. Correct it at fixed targets before advancing.
Buffered soft penalties may balance elastic energy with nonzero residual; actual
independent geometry gates decide clearance. Qualify exact target advancement
separately from checkpoint durability, and rebuild pose-bound witness offsets
when a new target is imposed. Preserve the complete accepted witness objective
for interval restart tests. See the [private fixed-target protocol](adr/2026-12-26-fixed-target-contact-correction.md).

When stationarity remains open, diagnose the saved objective before extending a
solve. Reconstruct its energy and free gradient by term, including cancellation
at the largest total-gradient coordinates. Separate retained optimizer factors
from the fresh metric an eligible next block would actually build. Compare
energy-active penalties with any inactive curvature included for numerical
conditioning; matrix trace alone does not establish a harmful direction or a
convergence improvement. Keep omitted curvature and block approximations explicit.

Derivative probes must record objective branches, physical perturbation scales
and numerical cancellation. Distinguish a hinge crossing from an incorrect
gradient, a rejected geometric probe and an unresolved precision floor. A fixed
high-precision reference can separate rounded probe inputs from energy-evaluation
error, using the same compiled coefficients; it does not adopt new arithmetic.
Keep diagnostic linear responses and alternative metrics at unchanged geometry.
Use a separate budget and preserve the original checkpoint, witnesses and ledger;
neither a diagnostic result nor a successful linear solve permits advancement or
covering. Executed results remain production-specific evidence.

A numerical-evaluation candidate should replace only the diagnosed contribution,
preserving compiled constants and the surrounding penalty policy. Qualify value,
gradient, piecewise transitions and directional curvature against the frozen
reference; report any consistency correction to an approximate derivative.
Verify unchanged support families and metric at identical points. Bind the final
qualification to source, runtime, inputs and policy before launching fresh,
equally initialized control/candidate processes. Interleave evaluator timing and
include conversion/accumulation overhead. Compare equal bounded wall allocations
and iteration/evaluation counts without combining another solver intervention.
Muscle/support qualification does not run or validate separate organ simulations;
record the actual coupling boundary in each production receipt.

A contact-lifecycle ablation must isolate retention from evaluator, metric and
addition/replacement changes. Prove a copied control against the original refresh,
including eligible removal and rejection paths. Retain exact before/after points,
full support and pair objectives, correspondence observations and pure diagnostic
measurements. A hash-linked immutable event stream is observational: its flushed
head belongs in the numerical checkpoint before atomic publication. Recover the
committed ancestry from that head, retaining uncommitted attempts after rollback.
Test interruption on either side of publication; distinguish small-engine protocol
qualification from a full-scale numerical replay. Charge journal/recovery costs
inside the original arm budget and stop at evidence caps. No exercised pruning
opportunity means no evidence about the retention hypothesis. Different final
objectives do not support direct raw energy/gradient rankings.

An explicitly authorized stylized acting milestone can have independent production
mesh and rig acceptance. Preserve failed simulation studies under their original
gates; record the changed dependency rather than relabelling a solver pass. Reuse
character identity and build a coherent clothed representation with owned seams.
Start with neutral silhouettes and a few expressive controls, then review motion.
Ordinary LBS, well-designed topology/weights and small explicit correctives may
serve this milestone. Verify actual delivered shoes and independent target edits.
Native IK semantics and baked glTF playback are separate contracts. Keep inherited
clip drift, sampling/visibility limits and artist approval explicit. See the
[stylized actor decision](adr/2026-12-26-stylized-actor-first.md).
