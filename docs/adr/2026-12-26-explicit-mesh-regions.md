# Explicit vertex regions on evaluated meshes

The next tutorial capability is component selection and regional transformation.
Direct member-player samples establish broad operation ownership, not exact
selected-ring scaling or topology-tool settings. WRREF0038 records attribution,
samples and that limitation. The demonstration is an original cylinder taper,
not a copied studio mesh, anatomical reconstruction or Remnant integration.

After investigation Astra advised adding selectors to existing eager Mesh methods
rather than a selection handle returning Mesh: chained calls on that handle could
silently switch from regional to whole-mesh edits. Adopt vertices=VertexIndices
or VertexBox, with None meaning all, and explicit pivot_m on transforms/rotation/
scale. Translation accepts vertices and follows pivoted linear transformation.
Each operation captures its source then resolves selection on that snapshot.
No persistent document, callback predicate, registry or editing session is added.

Mesh.selected_vertices resolves immutable IDs for reuse. IDs retain membership
by array position, not source identity or frozen geometry. A box is reevaluated
against every operation's current evaluated coordinates. Applying IDs to another
mesh only checks range; future topology edits need correspondence contracts.
Inclusive finite boxes permit zero-width bounds. Indices are bounded, copied,
sorted and deduplicated. Empty selection returns a fresh unchanged result.

All vertices/faces are validated, including faces across selection boundaries.
Unselected coordinates stay exact, including signed zero. Whole selections use
existing reflection winding; proper-subset odd reflections are rejected. Positive
determinant edits can still fold/intersect a surface. Numeric validation does not
establish deformation quality, anatomical likeness or collision freedom.

Batch instances add a selector and evaluated-coordinate pivot. The service
resolves/cache-shares canonical IDs only within the captured request; compiled
data use None for all and an empty tuple for none. Output geometry budgets also
bound total compiled IDs. No device buffers, persistent cache or transport are
introduced. Static-only kernels retain their old capability declaration. Any
supplied selector requires explicit selected-transform support before execution,
even when it resolves to all/none. Output validation independently checks that
unselected vertices did not move; a capability declaration alone is insufficient.

Astra's implementation review found no architectural blocker, confirmed the
pivot and mask contracts, and requested bounding full-ID allocation before its
temporary tuple is created. That check is included. Empty meshes already fail
the existing nonempty geometry contract. Targeted tests and original matched
views are evidence; complete gate/benchmark results live in actual build receipts.
GPU execution, soft selection, plane cuts, polygon cages, sculpting and production
integration remain open. Existing actor meshes, rig controls and contacts stay
unchanged.
