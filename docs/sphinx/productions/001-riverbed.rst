.. _production-001:

Riverbed Resonance
==================

**Production 001 · Scene v1 · 3:36 · 2026**

An abandoned riverside construction site holds the remains of a long-ago
party. Bottles and tins sit on weathered boards and concrete blocks. Wind
sounds the bottle mouths; gathering rain plays the containers, builds to a
climax, then fades into silence.

`Permanent production page <https://rl337.org/waxworks/productions/001-riverbed.html>`_

.. figure:: ../_static/productions/001-riverbed/000000.jpg
   :alt: Opening wide shot showing the scaffold, bottle plank, concrete blocks, scattered debris and blurred vegetation.
   :width: 100%

   00:00 — The opening arrangement. All stills on this card are frames from
   the completed native Metal film, exported as JPEGs without retouching.

Production notes
----------------

The scene began as a shallow cave on a pebble beach. It moved to a riverside
shed and unfinished scaffold, giving the water plausible places to collect
and drip while preserving the impression of discarded party objects.
The public film title is *Riverbed Resonance*; internal source records retain
``rain_cave`` and the score retains its original title, *Cave of Small Hours*.

Three distinct instrument groups make the sound sources legible: 18 pitched
glass bottles, eight wind bottles and four percussion tins. Their placement
is deliberately irregular within each group. Camera moves bring the listener
closer to the instruments as the musical focus changes.

Green, amber and clear longneck bottles share hollow-glass optics, with
material-specific absorption and varying water levels. Fictional beer and
food labels give the vessels individual identities. Standard US concrete
block proportions, weathered wood, pebble clusters and immature grasses
anchor the scene in a recognisable setting.

Optical depth of field isolates the instruments from foreground and distant
vegetation. Leaves and smaller debris respond differently to the same wind;
the grasses lean with a prevailing direction rather than swinging evenly
around vertical. Cloud cover grows with the rain, surfaces accumulate
moisture, and the sky opens again toward the end.

.. figure:: ../_static/productions/001-riverbed/000192.jpg
   :alt: Green, amber and clear labelled bottles on a weathered plank, with soft background vegetation.
   :width: 100%

   00:08 — Glass colour, labels and the bottle group against a soft background.

.. figure:: ../_static/productions/001-riverbed/001536.jpg
   :alt: Four percussion tins distributed across three concrete blocks beneath the scaffold.
   :width: 100%

   01:04 — The percussion tins have their own platforms and camera coverage.

.. figure:: ../_static/productions/001-riverbed/003552.jpg
   :alt: Wind bottles on upright and horizontal concrete blocks with leaves passing through the shot.
   :width: 100%

   02:28 — Wind bottles and airborne debris make the prevailing wind visible.

Experiments attempted
---------------------

.. list-table:: Production decisions
   :header-rows: 1
   :widths: 25 40 35

   * - Study
     - Problem explored
     - Outcome
   * - Bottle profiles and normals
     - Lathed profiles produced visible rings, especially in refracted light.
     - Adopted smooth continuous profiles and improved normals.
   * - Hollow glass and environment
     - Bottles looked ghostly; overlapping vessels disappeared through glass.
     - Shared internal reflection/refraction, absorption and surrounding environment treatment.
   * - Optical depth of field
     - Structured lens samples left thin patterned lines in defocused vegetation.
     - Revised sampling; retained optical lens sampling instead of a blur filter.
   * - Weathering and wetness
     - Uniform rectangles and excessive beads made props look artificial.
     - Varied geometry and surfaces; restrained drops and differentiated porous supports.
   * - Particle motion
     - Leaves crossed the frame too quickly and wind reversed unnaturally.
     - Slower, more detailed debris; separate leaf and fine-particle behaviour with prevailing wind.
   * - 128 versus 256 samples
     - Find a practical production quality and overnight render cost.
     - Accepted 128 as Normal; retained 256 as High quality.
   * - Hardware rays and surface caching
     - Repeated intersection and surface work dominated render cost.
     - Adopted selective hardware rays with compatibility refinement and cached surface work.
   * - Reduced shutter/glass budgets
     - Test whether fewer motion and glass samples could further reduce cost.
     - Failed the image comparison gate; not adopted for the final film.

Render and audio editions
-------------------------

The completed native Metal render contains **5,184 frames at 24 fps**, at
**960 × 540**, using **Normal / 128 lens-and-shutter samples** and two glass
paths. Rendering on an Apple M5 Max took approximately **4 hours 15 minutes**.
These are production measurements, not a general hardware benchmark.

The latest audio edition is **Submediant v5-riverbed-camera-03**: a 216-second,
48 kHz stereo score with camera-following panning and distance attenuation.
It preserves the 1,094 vessel-impact cues and the existing video frames.
This is cinematic spatial stereo, not an HRTF/binaural or full acoustic
propagation simulation. The audio must be revised if the camera path changes.

The source archive records Submediant's declared version **0.1.0**; that is
provenance metadata, not a claim that this handoff accompanied a published
0.1.0 release. The original v4 score source remains preserved alongside the
v5 camera-following edition. A public video download is not hosted on this
page yet.

This film uses a production-specific native renderer. It demonstrates work
in progress; it does not imply a released general-purpose animation API or
complete fluid and acoustic simulation. The peach tin added to
:doc:`../scene-history` is a keepsake from the film; that masthead image uses
a separate still-rendering pipeline.

Credits and video end card
--------------------------

Concept, art direction and production: **Richard Lee**.
Visual modelling and rendering: **Waxworks**.
Original score, synthesis and camera-following audio: **Submediant**,
*Cave of Small Hours*.

Selected production stills and Waxworks brand artwork are shared under
`CC BY 4.0 <https://creativecommons.org/licenses/by/4.0/>`_. Private production
sources and full audio/video masters are not included in the documentation.

.. image:: ../_static/productions/001-riverbed/production-qr.png
   :alt: QR code for the permanent Riverbed Resonance production page.
   :width: 180px

Download the :download:`QR PNG <../_static/productions/001-riverbed/production-qr.png>`
or :download:`QR SVG <../_static/productions/001-riverbed/production-qr.svg>` and
pair it with the :download:`Waxworks logo <../_static/brand/waxworks-logo.png>`
in the final video assembly. Keep the QR's white quiet zone intact and place
the logo beside it, not over its modules. Verify the published page and scan
the encoded final-video frame before distributing an edition with this card.
The QR identifies the production, so later editions keep the same destination.
