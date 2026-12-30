# Explicit geometric normal estimation for brush influence

Story `modeller_builds_primitive_blockout`, criterion61; MESH-38/SCENE-14.

A controlled closed prism has identical positions and surface under a coplanar
cap-diagonal flip. A fixed Scrape plane, footprint, direction and pressure produce
up to.0066495917m different point movement under the existing area-weighted vertex
normals. This is actual displacement sensitivity, not renderer shading.

Add typed `SurfaceVertexNormal.AREA` and `ANGLE`. Keep AREA as the default and
omit that default from legacy serialization. ANGLE sums unit geometric triangle
normals weighted by triangle-corner angles, then uses the existing normalization
and angular eligibility/weighting. Renderer normals, explicit caller directions,
Scrape plane estimation and neighbour stencils remain independent. Undefined
triangle normals reject; cancelling vertex sums retain exclusion without a
fallback direction. Preserve old stroke and brush JSON identities by default.

Original controls qualify the fixed-plane response under coplanar flips,
independent nonplanar corner normals, surviving vertices after coplanar splits,
rigid transforms and scale, no-normal Smooth identity, typed parsing, legacy
serialization, explicit recipe round trips and the actual CLI action.
The retessellation regression fails under the old area computation before the
angle implementation. Existing scheduled-Smooth and brush regressions remain.

This option removes the demonstrated normal-estimation contribution, not all
connectivity dependence. It does not certify general vendor sculpt parity,
polygonal brush topology, invariant plane sampling or source likeness. The
production separately investigates cap-plane support lost during preparation;
that geometry repair is not supplied by a shading or normal-policy change.
