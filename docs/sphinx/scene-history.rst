The evolving desk
=================

Each official Waxworks release adds one object to the documentation scene.
The desk stays recognisable while its collection grows alongside the project.

Scene 001 — First light
-----------------------

An articulated task lamp, a liquid-filled amber bottle with Richard Lee's
*Issues* label, and its removed screw cap sit on an industrial desk. The
masthead uses a compact tabletop composition, placing the bottle in the foreground.
Open the image at full resolution to inspect the label's smaller text.

.. image:: _static/brand/masthead-scene001.png
   :alt: Scene 001 with lamp, Issues bottle, and cap on the desk.
   :width: 100%

This still uses approximate camera-ray transparency, an emitting bulb, and aimed
direct lighting. The optical study supplies refracted photon maps for caustics
on the tabletop and cap. Full camera-ray refraction and general scene occlusion
remain incomplete in this masthead renderer.

Rain Scene v1 — A keepsake from the riverbed
--------------------------------------------

The first completed film, :doc:`Riverbed Resonance <productions/001-riverbed>`, contributes a Lowbank peach tin
to the desk: ribbed metal, a weathered illustrated label with a lifted corner,
and a few clinging water beads. It sits just behind and to the left of the
Issues bottle, leaving the orange W clear on the right.

.. image:: _static/brand/masthead-scene001-v1.png
   :alt: The original lamp and bottle composition with a weathered Lowbank peach tin.
   :width: 100%

The 216-second film was rendered as 5,184 frames at 24 fps, 960 × 540,
using the native Metal renderer at Normal/128 quality. Its private Scene v1
source record preserves the exact score and animation timing. The score is named
``cave-of-small-hours-submediant-0.1.0-handoff-v4``. Version 0.1.0 is the version
declared by Submediant main when archived; no GitHub release was published.
Original handoff source hashes preserve the synthesis provenance independently
of that version label.

This masthead retains the existing approximate still renderer and photon bake;
it is not a frame from the native Metal film. The previous image above is kept
as the first edition.

Release artwork
---------------

Keep each accepted release image and its composition record. Add the next object,
render a new versioned image, then update the homepage to use it. Preserve the
previous image so the visual history remains available. Rendering does not run
as part of the documentation build; the site ships a static image and needs no GPU.

Credits
-------

Scene and label concept: Richard Lee. The label originated in his 1997 pencil
sketch, followed by POV-Ray and generative-image recreations. Geometry is original
reference-inspired modelling; no manufacturer CAD or reference photographs are
included in this masthead.

The Waxworks logo is an AI-assisted amber ribbon-W concept created for this
project. Scene artwork and brand assets are distributed under
`CC BY 4.0 <https://creativecommons.org/licenses/by/4.0/>`_.
