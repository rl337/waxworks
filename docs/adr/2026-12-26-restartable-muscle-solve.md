# Restartable private muscle experiments

Status: implemented in the private Remnant prototype; acceptance receipts remain
in that production. This is not a new public solver or production action.

The full planted-squat target exceeds the old interactive 900-second experiment.
One contact-aware 1/32 increment took 123.9 seconds with no active IPC stencils;
this does not predict expensive contact stages. The user authorized an offline
run, requested Astra consultation, and prohibited covering before acceptance.

Use an explicit continuation/refinement state machine. Commit only complete
independently checked numerical blocks, including any post-success witness
updates. A resumable checkpoint may still require contact refinement and raw
stationarity. Preserve exact pinned targets and the original actor/clip/soles.

Checkpoint state includes the ordered continuation queue, accepted fraction,
previous DQ target, subdivision attempts, block/Newton counters, predictor log,
points/history, sparse support witnesses and normalization metadata, dense
preconditioners and L-BFGS curvature pairs. Objective revisions prevent optimizer
reuse after target or witness changes. Rebuild disposable IPC caches. Bind all
recursive private numerical sources, Waxworks sources, policies, pinned inputs,
target and numerical runtime/thread configuration. Reject mismatches rather than
silently starting over.

Use a single-writer POSIX lock. Write and fsync immutable NPZ/JSON generations,
verify their hashes and bounded numeric array headers, then atomically publish a
fsynced pointer with a manifest hash. Retain the previous generation. No pickle,
object arrays, unbounded decoding, partial-file adoption or automatic fallback to
a corrupt generation. Check restored variable mapping, witness CSR/keys, factor
shapes, curvature/rho, exact pins and actual fine geometry before continuing.

A separate durable ledger reserves bounded work before each block. Soft failures
charge elapsed work; unresolved crash reservations are charged in full on resume.
Downtime is excluded. Setup, restore, publication, final checks and review consume
budget too. A separate parent process supervises native operations and can kill a
stuck child, leaving the last committed state and unresolved reservation intact.
Record scheduler enforcement latency rather than claiming exact real-time kills.

Freeze a 7,200-second cumulative experiment cap, 600-second block ceilings and
180 seconds reserved for final checks. This is an exploration limit, not a
completion guarantee. No automatic timeout retry or budget reset. An expired run
is checkpointed/incomplete; an actual geometry failure is rejected. Final success
requires fresh independent assessment of the full recorded 12-second target,
current witness objective, raw stationarity, complete fine-surface contacts,
conditioning, volumes and protected actor playback. A completed pose does not
approve descent/ascent, continuous incident-feature collision coverage, anatomy,
physiology, integrated skin or a portable acting rig.

Astra reviewed the protocol and required lock-time creation decisions, durable
crash charging, complete-objective checkpoints and real split-run qualification
before the offline launch. Fixture and actual run results are recorded separately;
only receipts for executed checks establish acceptance.
