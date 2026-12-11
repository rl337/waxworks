# Rain cave — foley scene candidate

A shallow cave opens onto rain. Containers sit on ledges at different depths,
so the camera can connect each sound with a visible cause. Initial staging is
an abandoned shelter; this is an editable proposal, not a locked backstory.

## Spatial layout

Metres, Z up. The entrance is Y=0, the cave extends towards positive Y.
A roughly 4 m wide, 5 m deep chamber has a 2.8 m roof. The camera looks
out from inside, with jars and tins in the foreground and rain beyond.

| Source ID | Position (X,Y,Z), m | Object and excitation |
|---|---|---|
| rain_tin | (-0.65,-0.25,0.12) | Upright open food tin on a low stone; exposed rain hits rim and interior |
| rain_lid | (-0.40,-0.15,0.12) | Detached lid beside the tin; rain strikes metal face |
| wind_jar | (0.60,0.35,0.55) | Empty open glass jar on entrance ledge; gusts cross its mouth |
| wind_tin | (0.85,0.45,0.55) | Empty tin beside jar; loose lid rattles against rim |
| drip_jar | (-0.45,2.0,0.40) | Partly filled glass jar beneath a roof drip; drops strike water |
| drip_tin | (0.30,2.5,0.30) | Empty open tin beneath a separate roof drip; drops strike bottom |

Vessels remain at plausible household scale (roughly 7–12 cm wide). Close-up
views matter: they will be small in an establishing view. Exact profiles,
wall thicknesses and fill levels need to match the audio studies before final
sound sync. Wet stone, shallow puddles, and an uneven entrance frame the scene.

## First 24-second study

24 fps, frames 1–576. No music. A continuous exterior rain bed establishes the
space. Three gusts (about 4, 12 and 20 seconds) animate the loose lid and change
the entrance ambience. Independent ceiling drops continue through the gaps.
Do not turn every drop into an evenly spaced musical beat.

Start with a locked establishing camera, then use separate detail cameras for
mouth airflow, lid contact, water impact and bare-metal impact. These can be
rendered as isolated studies before choosing an edit.

## Foley handoff

Use source IDs above unchanged in object custom properties, timeline markers
and the eventual cue sheet. For each discrete event record event ID, source
ID, impact frame, contact position in world metres, contact surface, fill
height, and the audio-study variant. Frame 1 is time zero:
`time_seconds = (frame - 1) / 24`.

Distinguish rain strikes, ceiling drops, airflow and lid collisions. Wind does
not guarantee a tone from a wide jar: only use resonance the audio study
actually supports. Lid rattles need visible contacts, not just arbitrary sway.
Keep direct sounds separate from cave reflections and exterior ambience so
perspective can change between cameras without baking reverb twice.

Audio placeholders stay unassigned until supplied. The initial visual motion
is authored timing, not a fluid, aerodynamic or acoustic simulation. Impact
markers should drive both visual contact and audio placement. The final mix
needs an agreed sample rate and a fixed picture timeline.

## Review gate

- Entrance, sheltered drip zone and exposed rain zone read clearly.
- Jars have open mouths and wall thickness; tins have distinct rims and lids.
- Each visible impact has a stable source ID and frame.
- Containers rest on supporting surfaces; drips land on their intended target.
- No generated foley is substituted for the other agent's studies.
- Save a candidate scene and preview before curating the scene.

