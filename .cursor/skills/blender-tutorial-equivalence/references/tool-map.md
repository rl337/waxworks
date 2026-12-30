# Blender-to-Waxworks tool map

Read the relevant row, then its evidence and production qualification record.
This table locates capabilities; it does not certify universal compatibility.

| Observed tool/action | Waxworks capability | Reusable status and boundary |
| --- | --- | --- |
| Explicit object/selected transforms | `PolygonMesh.edit()`, transforms and shared actions | Native semantics tested. Confirm reference frame, pivot, selection and transform order for the lesson. |
| Sampled local Scrape | `ScrapeBrush` → `ScrapeStroke` | Native plane sampling and one-sided response tested. Blender brush-plane, falloff, event and strength equivalence remains unqualified; use a scoped comparison before an equivalence-dependent lesson step. |
| Installed Plane / one-sided Scrape subset | `AreaScrapeBrush` → `ScrapeStroke` | **Equivalent for declared raw active-dab scope:** owned flat/bump and held-out tilted/asymmetric/scaled triangle slabs, installed5.2.2 migrated PLANE, AREA, height1/depth0, .5 sampling factors, source curve, overlap1, pressure/stabilization off, original gesture sampling. Explicit view direction and sample-centred footprint; UI strength squared. See `tests/test_area_scrape_brush.py` and production scrape-v039 receipts. Guards/delivery, interactive spacing, automatic symmetry and historical2.80 parity remain separate. |
| One deliberately frozen Scrape plane | `PlaneScrapeBrush` | Qualified native alternative for explicit planing. It is not established as Blender's default per-dab sampling. Preserve this distinction. |
| Incremental Snake Hook/Falloff | `HookStroke` | Neutral/pinch/magnify, custom sampled curve and current-state composition tested. Specific externally measured components need their production receipt; no general cursor, automatic symmetry, Dyntopo or historical-version claim. |
| Clay Strips | `ClayStripsStroke` | Explicit plane/frame/depth and configurable head tested. External measured subsets require the matching frame adapter, settings and source curve. No general plane-sampler, screen-path or historical parity. |
| Sculpt Smooth | `SmoothStroke` | Native uniform and explicit mean-value stencils are distinct. Versioned measured scheduled-uniform response does not qualify mean-value behavior as Blender-equivalent. |
| Subdivision | Explicit finite subdivision/modifiers | Qualified supported faces/creases and evaluation levels only; use the declared profile and reference version. No automatic general Blender modifier-stack equivalence. |
| Dyntopo / adaptive sculpt remeshing | No generally qualified equivalent | Block dependent adaptive-topology claims; explicit refinement is a distinct native operation, not a renamed replacement. |

Core evidence includes `tests/test_mesh_transform.py`, `tests/test_mesh_selection.py`,
`tests/test_plane_scrape_brush.py`, `tests/test_mesh_hook_stroke.py`,
`tests/test_clay_strips.py`, `tests/test_mesh_smooth_stencil.py` and
`tests/test_subdivision.py`. These test each native contract. A passing native
test is not automatically external operator equivalence. Check maintained
production receipts for any narrower externally measured claim.

## Qualification entry

Each production entry records:

- Stable mapping ID; observed operation/type and expected geometric behavior.
- Tutorial and execution/reference versions, including migrated source settings.
- A tutorial → installed Blender → Waxworks bridge when versions differ, with
  renamed tools, changed settings/units/semantics and untested historical details.
- Waxworks API, explicit options/preset and source revision/fixture identities.
- UI meanings and parameter translation: units/frame, radius/diameter, strength,
  pressure, curve, plane, stroke sampling, symmetry, topology and relevant modifiers.
- Supported inputs/settings range; adapter assumptions and delivery policy.
- Neutral, positive and negative evidence; measured results/tolerances, visual
  review, reproducible sources and unavailable/unrun portions.
- Status, exclusions, and any user-authorized native alternative designation.
- Tutorial steps that consumed this scope and conditions that reopen it.

Use statuses `unmapped`, `investigating`, `component-qualified`,
`equivalent-for-declared-scope`, or `blocked`. The last qualified status always
names its actual scope and evidence. `component-qualified` alone does not admit
an entire brush workflow. A separate `authorized-native-alternative` designation
does not promote its equivalence status. Record tools available for their native
contracts separately from a pending Blender comparison.

Qualification is a documented workflow obligation. No automatic equivalence
detector, runtime enforcement engine, or full application integration is supplied.

For the installed Plane mapping, native dabs are active deformation events. A
positioning event is not a dab. Retain the external adapter separately: scripted
reference paths require nonzero drag, first positioning event suppressed in the
native path, and supplied locations/view coherence. Do not silently suppress
explicit native dabs. ``AreaScrapeBrush.accumulate=False`` retains the initial
gesture sampling geometry; protected points remain estimator samples. Its
front-facing-only estimator rejects an unavailable preferred bucket instead of
using the reference's back-facing fallback. Requalify before depending on that
fallback, other radius factors, overlap values or curve/settings combinations.
