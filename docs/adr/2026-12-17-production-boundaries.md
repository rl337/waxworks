# Production clocks, previews and source locations

Reed Bed had a 210-second brief, a 228-second renderer and a second clock
in its project binding. Its score handoff also contained a workstation path
as a key in a provenance map. Copying either pattern to new films would make
it hard to detect drift or move the source.

## Decision

Use the manifest as the public timeline clock. First Light gets one frame.
Riverbed Resonance and Reed Bed derive integral extents from duration and rate.
A study can still override the extent. Keep benchmark and render on the same
command. Each project owns its scene, shutter model and worker arguments.

Use the optional IdlePreview protocol for a timeline that can discover gaps,
cancel a batch and publish verified frames. The scheduler owns tier ordering
and rotation. A declaration of support says nothing about hardware availability.
The watcher entry point, remote lease, 24 fps clip codec and cache fingerprint
still contain Reed Bed assumptions. Keep these out of the shared timeline
interface until another film demonstrates a common need.

Resolve source paths by ID through ProductionManager and output paths through
ProductionWorkspace. A staged GPU worker can use the output layout without a
source checkout. Archive members stay relative. New JSON exchanges must not
carry resolved host paths. Existing immutable receipts retain their hashes.
The public timing reference is a separate document derived from the private
score lock. Keep only one registered copy of a stable ID per checkout.
When adopting public sources in a working checkout, retain the private
history and exchanges outside its discovery roots before enabling the public
copy. Never overwrite a private production to resolve an ID collision.

## Validation and remaining work

The project-config, production-build-policy, handoff, timeline and gallery
tests exercise these boundaries without a device. The public checkout does
not contain the final master or certify GPU parity. Production CLI dispatch
still lives with Riverbed Resonance. Move that dispatcher separately with
watcher recovery tests before retiring the Riverbed source layout.

## Gallery and desk composition

Production 002 shows seven draft stills with exact frame numbers. Five
also appear as field studies in the gallery. Only the bee has a standalone
detailed export. The seed, draba, pimpernel and capsule remain studies until
their parameters, geometry and provenance can be exported without the shot.
A frame of a poppy is evidence of its use in the film, not a model download.

For the next official desk edition, place one resting bumblebee on the loose
cap in front of the Issues bottle. Face it towards the bottle with folded wings
and plant the feet on the cap. Use the existing 1600 × 400 camera and true
model scale. The tin rim sits immediately under the lamp, so a bee there
would compete with the shade. Check leg contact, silhouette, the two labels
and the logo at desktop and narrow widths. Preserve the prior desk render and
record the new scene in scene history when its artwork has been approved.
This is a composition decision, not a change to the released masthead.
