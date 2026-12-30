# Private bake generations and review publication

Status: implemented first consumer in the private Remnant production; a shared
particle/water cache API is not adopted by this decision.

The completed atmospheric history must remain usable while derived weather
products and previews evolve. Continue `producer_previews_production_units`
criterion7 and RENDER-03–04. Separate two selections: an immutable input stack for
new render operations, and the last complete review selected at each quality.

A source-owned input head contains stack identity and a monotonic publication
generation. Prepare and validate a candidate snapshot before activation. Compare
both prior generation and stack identity under the publication lock; rollback is
another generation, while identical stack data may reuse frame/cache identities.
Render operations pin their resolved snapshot throughout execution. The selected
work fingerprint is rechecked under the remote mutation lock. Local preview
bookkeeping is serialized across automatic and dedicated drivers.

Verified review files are immutable. A single atomic alias manifest names the
selected file, checksum and input-generation metadata for each stable review URL.
Activation and review-manifest commits use the same local lock. An old operation
can retain its output but cannot publish over a newer input generation. A crash
before review selection leaves the previous review available; no second metadata
commit follows the authoritative alias switch. Activation journals distinguish
intent from committed selection; the input head is authoritative for recovery.

The legacy handoff freezes existing completed reviews and routes their stable URLs
through the alias resolver. Legacy filename writers then lack selection authority.
Keep the exact allowlist, validate paths and actual file hashes, retain HTTP Range
and revalidation semantics, and test that legacy writes cannot change selected
content. Already downloaded/in-flight browser content is outside this guarantee.

The initial private data product is a native-derived display atlas. Its native
column integral is checked against native inventory. Nearest-cell projection and
interpolation do not inherit a conservative simulation-boundary claim. All units
use one explicit physical-time and coordinate registration. Bulk native/derived
arrays stay on the configured workstation. Maintained sources hold recipes,
parameters, immutable descriptors and receipts; cold source validation does not
start a solve or download missing caches.

The lifecycle is promising for later particle and water work. Their payloads,
identity/coverage rules and physical validation need separate designs and evidence.
No empty future layers or universal simulation format are introduced here.
