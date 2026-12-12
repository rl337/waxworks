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
