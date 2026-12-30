# Bounded accommodation allocation

Story: `modeller_builds_primitive_blockout`, criterion60; MESH-38.

The fresh primitive-head study captured a551-point correction domain. The
existing512-point allocation rejected it before optimization. This does not
establish geometric infeasibility, and shrinking a brush changes the request.

Retain the default300-point allowance. Permit an explicit allowance up to768,
with unchanged2048-point/2048-triangle context limits and unchanged equations,
quality constraints, correction distances and response targets. Reject larger
allowances and domains exceeding the requested allowance before evaluation.

Before allocating dense matrices, compute the actual constraint row count:
twice the face count, plus constrained edge pairs, free points, context points
and six rows per response band. Columns equal three times the free-point count.
Reserve six full dense Jacobians, the free-point square smoothing matrix and
16MiB geometric scratch. Reject estimates above an explicit maximum of512MiB.
This conservative engineering estimate is not a universal process-memory bound;
report measured resident process memory separately when qualifying a solve.

An original closed546-point/1088-triangle fixture proves that larger explicit
admission changes no values, Jacobians or assessment under two sufficient
allowances. Tests cover the unchanged default, insufficient allowance,
769 rejection, exact matrix dimensions and memory rejection before dense
allocation. The new fixture failed at the old512 ceiling before the change.
See `tests/test_brush_accommodation.py`.

The captured head request remains blocked by the512MiB estimate after this
extension. No numerical solve occurred for that request. The production retains
it as diagnostic evidence and separately evaluates a smaller-footprint authoring
revision; the resource extension does not claim a better character or brush.

The private production also qualifies a bounded dabbing controller. It uses
fixed regional measurements and independent guards at complete bilateral
checkpoints, reusing existing action validation. It reports target reached,
stalled, budget exhausted or rejected, with no automatic pressure or resource
increase. This is a production pilot rather than a newly published mesh API.
