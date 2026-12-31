# Preview production units and assemble a layout

- ID: `producer_previews_production_units`
- Persona: `pete` — local production engineer
- Supporting perspective: Peter Docteur, editor and motion reviewer

As Pete, I want independent filming units to retain their own footage clocks. I
want a render pass containing their concatenated work, followed by a layout pass
that selects and orders source clips. Completing the layout at one preview level
must precede advancing to the next level. Editing must reuse valid rendered work.

## Acceptance

1. Declare stable units, independent exact clocks, immutable render identities,
   ordered preview levels and an editable layout of half-open source-frame ranges.
   Initial support is equal frame rates, forward speed one, hard cuts, silent PNG
   source sequences and MP4 review output. Unsupported operations fail explicitly.
2. A completed unit receipt pins quality, dimensions and every validated source
   frame. Missing, corrupt, out-of-range, mixed-level or incompatible inputs block
   assembly. Source paths stay within the run root.
3. The render pass concatenates complete units in declaration order. The layout
   selects by unit/source frame, preserving the edit when render-reel offsets move.
   Report the compiled render-reel and final-film frame positions explicitly.
4. Changing the edit invalidates layout output while valid unit/render-pass work
   remains reusable. Source changes invalidate dependent outputs. Unused units
   still participate in the declared all-units-complete tier barrier.
5. Selection reports pending work without rendering or encoding. Bounded execution
   performs unit work, render-pass assembly and layout-pass assembly in that order
   at each level. Integration fits the existing idle adapter without changing the
   shared scheduler or enabling 4K previews.
6. Cancellation, timeout or encoding failure leaves no newly completed movie/
   receipt. Restart from verified source footage; resumable MP4 encoding is not
   claimed. Verify the actual bytes consumed, complete decode and exact cut order.


7. Production-owned atmosphere caches may advance through candidate generations
   while existing previews remain available. Pin one immutable input stack for
   each render operation. Verify dependencies, field/frame/clock compatibility and
   actual artifact bytes before activation. An unfinished or failed candidate
   cannot replace active inputs. New inputs invalidate dependent frames; old
   in-flight work cannot publish over a newer generation. Rollback is an explicit
   new generation. The last complete review remains available until a replacement
   has passed its publication checks. Initial integration may be private;
   reusable particle/water formats and a shared cache API remain future work.

8. When multiple unit cameras observe one physical mission, use one evaluated
   world and explicit source-to-mission mapping for scene state, mounted cameras,
   weather and map diagnostics. Keep exposure, physical time, source footage and
   edit time distinct. Declare event ownership, telemetry loss, trajectory and
   imaging approximations. Private adapters may implement this without adding a
   public ephemeris API; their actual numerical, recovery and visual evidence is
   separate from core unit-assembly acceptance.

## Implementation and evidence

`waxworks.production.units`, `waxworks.production.unit_encoding`,
`waxworks.production.unit_preview`, constructor-injected `UnitActions`, and the
`waxworks units` CLI. The existing `production` command delegates a separate local
task tree; this new public namespace must preserve it.

`tests/test_production_units.py` exercises real actions via Config bindings,
neutral deterministic encoder doubles and scheduler ordering, detached plan exports, input bounds and publication failures. A real bounded
codec study is separate integration evidence; doubles do not qualify MP4 delivery.
No private mission, remote connection or graphics device is required for the
offline suite. Actual unit imagery and artistic acceptance remain separate.

A separate private Remnant carrier-deployment inspection applies the immutable
source, bounded-frame, recovery and verified-movie principles without replacing
the mission unit footage or layout. Its production contract precedes authoring;
editable mesh/motion/camera sources, eight focused tests, actual Spark recovery,
432-frame silent full-decode receipt and visual review live in the private
`probe-deployment-v001` edition. This is private renderer integration evidence,
not a new public unit action, orbital simulation or continuous collision proof.

A private spacecraft-detail continuation (REM-SHIP-C-01) uses a production-owned
idle adapter beside the survey, with bounded alternating opportunities, explicit
failed identities and immutable source/artifact receipts. Its static geometry,
matched visual review and actual remote pickup evidence remain private; no new
public renderer or continuous deployment acceptance is inferred. See
`docs/adr/2026-12-31-private-spacecraft-detail-previews.md`.

The subsequent private planetary-lander detail study (REM-SHIP-B-01) uses the
same preview principles for eleven static inspection views and protected wiring.
Its independent cache and completed gallery preserve the existing moon-lander
identity and survey edit. Static interface, complete wire/channel-envelope,
fixed/lifting ownership, numeric-cache and nested scheduling checks are private
evidence. Chute/envelope dynamics, compact sensor stowage and final-film visual
acceptance remain open.

A private shared-clock continuation implements criterion 8 through a production
adapter and native proxy views. Its exact source/preview mapping, selected coast
invariants, camera mounts, witness visibility and edit-cache separation have
private focused evidence. Remote pickup, completed-tier delivery and artistic
acceptance require their actual receipts. See
`docs/adr/2026-12-31-private-shared-mission-clock.md`.
