# Shape intent derives subdivision cages

Status: accepted for MESH-27, primitive-blockout criteria29–30. Extends the finite
subdivision ADR; supersedes its preferred authoring defaults, not raw-cage recipes.

The user requests shape parameters rather than control-cage coordinates. New
code imports Sphere, Cylinder and Box from waxworks.models.primitives. Sphere
accepts nominal radius; Cylinder accepts nominal radius and exact height; Box
accepts total dimensions. Each derives an appropriate control cage. Existing
sampled root Cylinder/UVSphere/QuadSphere and explicit raw SubdivisionSphere/
SubdivisionCylinder retain their previous meanings and saved recipe behavior.

Sphere derives26controls from one Catmull–Clark refinement of the unit cube cage.
Normalize control directions, then use three fixed radial coefficients for its
8corner/12edge/6axis orbits. The fixed coefficients derive from a generic unit
sphere least-squares objective on finitelevel3 samples, using8bounded iterations
and3independent affine basis evaluations. tests/test_primitive_intent.py repeats
that derivation without tutorial data. Constructors run no optimizer. Finite
vertices are not projected onto an analytic sphere. Level3 full triangle radial
error is below0.35percent, while projected silhouette error is below0.16percent.
Coarser and finer levels have different errors; level-zero is still a cage.

Cylinder derives control radius from3steps of the infinite-crease circular-ring
rule. Measure maximum vertex radius and exact minimum segment radius via closest
point on every finite segment. Scale by2/(minimum+maximum). A midpoint assumption
is insufficient because neighboring radii can differ. Tests qualify the whole
finite side surface and flat caps/exact height. Four/six/eight ring controls give
different circular errors; eight atlevel3 stays below0.13percent radial error.

The preferred CLI uses --radius-m for sphere/cylinder and --size-m for boxes.
Explicit --cage-radius-m selects the old raw path and is mutually exclusive with
nominal radius. Curved semantic shapes default to3finite levels, box/raw cages
to2. Actions use a model's default when levels=None, rather than forcing a common
level and silently changing the profile's qualified approximation.

Cages, evaluated surfaces and normal-split delivery use distinct point/index
domains. They may share the same object-local/world coordinate basis. Alignment
and contacts use intended dimensions and actual evaluated geometry, never cage
bounds. The tutorial's future CSG operands are evaluated cut surfaces in the
common world frame. A larger cage is not a larger intended object.

For the tutorial, preserve the demonstrated order: derive/fit sparse cages,
subdivide, then bisect the evaluated surfaces. A measured cut-before-subdivision
candidate distorted the temple rim and was rejected. No displaced cut plane or
invented support loops conceal that mismatch. New edition stores26+18controls,
parameters and ordered operations; dense cut outputs are disposable, not new
control cages. Temple/cap selections explicitly address evaluated geometry.

Astra reviewed the constructor/migration contracts, cut order, ring-distance
correction and coordinate-domain separation. Core tests and private tutorial
verification/browser evidence remain separate. Generic deferred CSG/bisect,
adaptive evaluation, GPU geometry and direct limit sampling remain open.
