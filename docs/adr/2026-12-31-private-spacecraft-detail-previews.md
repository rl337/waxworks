# Private spacecraft detail previews beside survey work

Status: scoped private production implementation; no new general renderer.
Story: producer_previews_production_units. Requirements: SCENE-11–14, PROD-11–12,
DEV-07. Private acceptance contract: REM-SHIP-C-01.

The production's survey preview does not consume its separate spacecraft look
studies. Committing those studies alone cannot make detailed imagery appear in
the active preview worker. Replacing the survey edit would discard independent
work and still require qualifying a new film renderer.

The trusted production owns a wrapper around its existing idle-preview adapter.
It alternates bounded opportunities between an independent detail job and survey
work, then delegates normally after detail completion. Detail failures remain
explicit and pause that source identity; they must not monopolize the survey's
next opportunity. Cancellation uses the existing leased remote transport.

Each detail identity pins its native geometry, materials, normal preparation,
renderer, reference metadata and remote runtime. Raw cache and assembly remain
on the designated render workstation. Completed frames have integrity receipts;
a complete study is selected only after required stills and a fully decoded
movie exist, transfer hashes match, and source identity still matches. Previous
complete studies remain available while a changed or failed candidate is pending.

This is production-owned CPU inspection footage, with explicit static mechanism
and optical limits. It does not replace mission clocks, the film layout or an
active atmosphere input. It does not qualify continuous deployment, electrical
fault tolerance, landing dynamics or a new public rendering backend.

Evidence is maintained privately with the spacecraft edition: original/reference
comparisons, native geometry and static interface checks, success/failure/fairness
and cancellation checks, a cold source checkout, and actual remote execution.
Core unit-action tests remain the public acceptance evidence for the reusable
render/layout coordinator. A private integration receipt is not a new public
application action or an automatic claim of artistic acceptance.

The planetary-lander continuation (REM-SHIP-B-01) owns a separate still-only
worker, cache, desired/completed pointers and review endpoint. It reuses the
existing leased transport and validated numeric part cache without changing C's
sources or identity. A B-owned boundary reconstructs render semantics from the
requested immutable configuration. The source loader checks its historical
geometry prefix before extracting finish overlays; fixed versus lifting ownership
is tested at intermediate placements. The existing wrapper composes B with the
C/survey wrapper, with separate persisted turns and explicit failure yielding.
All pending gives approximately half the opportunities to B and one quarter each
to C and survey. Eleven decoded, hash-verified stills replace the C movie contract
for this B study; no new motion acceptance is inferred. The shared watcher still
owns machine reservations. Actual pickup, cancellation, cold-source and geometry
receipts remain private integration evidence.
