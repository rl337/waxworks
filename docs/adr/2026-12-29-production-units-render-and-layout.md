# Production units, render reels and editable layouts

Status: accepted for the bounded initial implementation (RENDER-07–10).

A production needs several independently authored footage clocks and a final edit
that can interleave their material. Treating the final edit as the only render
clock couples expensive imagery to editorial changes and obscures unit review.

Use immutable `ProductionUnit` definitions, exact `ArtifactClock` values and
quality-specific complete PNG receipts. A render pass concatenates all declared
units in declaration order. A separate layout stores unit-local source intervals;
its compiled receipt maps those intervals into the concatenated reel and final
preview. The layout streams original verified frame bytes to preserve frame-exact
cuts and avoid recompressing the render reel. Editing the layout does not alter
unit or render-reel identities.

Constructor-injected `UnitActions` own verification and assembly. `MovieEncoder`
accepts verified bytes rather than reopening source paths. Its explicit local
FFmpeg implementation checks a pinned executable, decodes RGB PNGs, encodes a
silent review movie and fully decodes it to verify streams and timestamps. Source
receipts are hashed from the exact parsed bytes and revalidated before the final
completion receipt is atomically published. A run writer lock serializes writers;
production renderers must cooperate with it and finish source writes before
publication. No filesystem mechanism protects against arbitrary noncooperating
writers after validation.

`UnitPreview` fits the existing idle protocol without changing scheduler policy:
all units, then render, then layout, then the next level. Selection has no write or
encoding side effects. Production-owned renderers retain bounded frame checkpoints
and execute beside assembly. There is no shared remote backend registry or
implicit active-production migration.

The initial scope is equal-rate, speed-one, hard-cut, silent PNG footage and MP4
review output, with previews no higher than 1080 pixels. Cancellation cleans up
children and temporary encoding output; retries reuse source footage but restart
movie encoding. Large renders that cannot validate and assemble within a bounded
120-second operation need future chunked assembly design. Mixed-rate editing,
retiming, transitions, soundtrack assembly and parallel unit scheduling are not
implemented by this decision.

Architect consultation informed the contract before implementation. Independent
implementation review and real-codec study are recorded in the delivery notes;
offline action tests use an explicit deterministic codec double and do not claim
MP4 delivery or artistic acceptance.
