# Native captured binary mesh union

Status: implementation contract. MESH-23–24, DEV-05/10, DOC-02–05;
modeller_builds_primitive_blockout criterion40.

The user's direct request to add the missing head-and-jaw CSG capability to
Waxworks resolves the earlier Efficio-only ownership wording. Waxworks owns the
captured recipe, injected application/kernel interface and qualified explicit
result. This follows the clean-mesh CSG ADR; it introduces no Efficio, CadQuery,
Blender runtime or remote geometry dependency. The ownership statement in the
retained-support-boundary ADR is superseded for this new operation.

Implement binary union only, using pinned local Manifold4.0.0 binary64 behind
constructor injection. Reuse the prior ignored candidate qualification and
cached wheel, but qualify the new public integration independently. The csg
extra installs the explicit dependencies; dev installs them for deterministic
offline tests. Missing dependencies fail without a fallback or network request.

Capture immutable operands, labels, named memberships, optional protected IDs and
the actual corner shading. Names remain unchanged when unambiguous; collisions
default to rejection, with an explicit collision-only namespace option. Preserve
members through source-face/vertex evidence, not global proximity welding.
Generated vertices inherit no set. A requested destination captures them
explicitly. Face provenance and vertex membership are separate records.

Execute native evaluation and expensive qualification in a supervised local
worker. Use bounded JSON rather than pickle. Parent cancellation/deadline
terminates and reaps the worker; no late/partial geometry is selected. Validate
finite data, topology, per-shell scale/area, embedded intersections, provenance,
surface boundaries and sampled inside/outside fidelity. Report limitations and
timings. Two nonempty valid union operands cannot produce successful empty output.

Keep canonical topology separate from explicit corner-normal delivery. Interpolate
and normalize source normals within their evidenced source triangles, preserving
cap discontinuities. Export/render the explicit normals; plain Mesh behavior
does not change. Mixed material roles, arbitrary paint/UV fields, cavity inputs,
contact ambiguities and attribute-aware simplification remain unsupported until
qualified. Retained source partitions are not declared globally minimal or a
new sparse subdivision cage. No hidden repair, smoothing or remeshing is applied.
