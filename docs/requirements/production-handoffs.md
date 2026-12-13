# Production artifact handoffs

### HAND-01: Immutable editions

Waxworks MUST exchange `production.handoff/1` with Submediant without importing
or executing producer code. The identity (producer, project, edition, artifact)
binds one hash, role, format, parents, clock and coordinate declaration. New bytes
require a new edition. Artifact ancestry MUST be acyclic; revisiting a producer
or project through a new edition is valid. Older intact editions remain valid.

### HAND-02: Verified portable receipts

Verify selected root payloads before importing, require the reviewed descriptor
SHA-256, and retain descriptor and copied payloads under the receiving production.
Receipts MUST validate without the producer checkout. Ancestors are metadata-only
provenance, not verified bytes. Reject traversal, links, special files, conflicting
identities, missing parents, unsafe paths, oversized metadata and payloads. Import
MUST stage complete receipts before atomic visibility; failed imports must not
become visible editions. Explicit producer/build roots never enter portable metadata.

### HAND-03: Time and space

Timed artifacts MUST declare a timeline, rational rate, frame origin, half-open
extent and signed rational offset: t = offset + (frame-origin)/rate. Parent extents
must cover outputs unless explicit overlap policy is chosen; disjoint timelines
fail. Spatial artifacts declare finite invertible affine row-major transforms to
metres/right-handed Z-up. Metadata verification is not audiovisual or physical proof.

### HAND-04: Shared actions and maintained sources

Recording, exporting, verifying, consuming and inspecting handoffs MUST be real
shared application actions used by the CLI and acceptance tests. Registered
production IDs locate sources after relocation. Git, rendering and publishing
remain manual. Downloaded reference media MUST NOT be imported as production
artifacts; existing reference-cache policy remains in force. Production validation
MUST include saved receipts. Public-source consumption is outside this first slice:
reviewed publication snapshots and card generation remain follow-up work.

Acceptance: [Mina exchanges production artifacts](stories/librarian-exchanges-production-artifacts.md).
Workflow: [production management](../../.cursor/skills/production-management/SKILL.md).
