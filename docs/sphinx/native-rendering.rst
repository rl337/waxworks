Native inspection rendering
===========================

The portable HTML material viewer renders in JavaScript/WebGL. Native rendering
is a separate Python API that prefers Metal by default. WebGL is reserved for
gallery/browser previews and checking their browser rendering. Python is the
explicit reference backend for offline tests and requested CPU rendering.

Both native backends take existing meshes and a ``SceneLook`` with a perspective
camera. This first contract supports constant surfaces, smooth normals, a camera
headlight, world ambient strength/exposure, and checkerboard backgrounds with
approximate nearest-surface transparency. It is an inspection shader, not a
reference physically based renderer. Textures and authored lights are rejected;
clipping, shadows, refraction, layered transparency and animation are unsupported.

Select a backend through Config
-------------------------------

.. doctest::

   >>> from waxworks.di import WaxworksConfig, build_injector
   >>> from waxworks.rendering.render_contract import RenderService
   >>> service = build_injector(WaxworksConfig()).inject(RenderService)
   >>> service.renderer.capabilities().backend
   'metal'

Install ``.[dev,docs,metal]`` on macOS for the Metal implementation. Importing the
API and building an injector do not require a GPU. Rendering does, and an
inaccessible device raises ``RenderUnavailable`` without switching to the CPU.

.. code-block:: python

   # Default native rendering uses Metal.
   service = build_injector(WaxworksConfig()).inject(RenderService)
   result = service.render(request)  # RenderRequest(meshes, look, width, height)
   png = result.png_bytes()

To explicitly request CPU rendering (including on non-macOS hosts):

.. doctest::

   >>> from waxworks.rendering.python_renderer import PythonRenderer
   >>> class ReferenceConfig(WaxworksConfig):
   ...     def get_renderer_class(self):
   ...         return PythonRenderer
   >>> build_injector(ReferenceConfig()).inject(RenderService).renderer.capabilities().backend
   'python'

The result contains RGBA8 sRGB pixels, backend/device identity and stage timings.
PNG encoding is in-memory; callers own file persistence. Requests carry bounded
resolution, vertex/work limits, a wall-clock budget and a cancellation Event.
Cancellation discards the result; a new request restarts the frame. Already
submitted GPU commands cannot be preempted. Shader compilation and Python scene
preparation have checkpoints, not an OS-level hard real-time timeout.

Reproduce the comparison
------------------------

From the repository root::

   .venv/bin/python -m waxworks.cli render-study
   .venv/bin/python -m waxworks.cli render-study --metal

This explicitly removes grain from the authored glass, amber and steel surfaces
to form constant-surface studies. It writes PNGs, hashes, cold/warm timings and
parity thresholds under ``build/render-study/``. GPU validation is opt-in and fails
if unavailable; offline CI never silently substitutes CPU output for GPU evidence.
A user-run study on Apple M5 Max passed all 18 samples: warmed Metal took about
14–15 ms versus 28 ms for Python at 128×128; cold Metal took 154 ms. Glass and
steel matched exactly, with one channel-byte difference for amber. These results
cover only these constant-surface studies. The restricted agent process still
cannot enumerate a device; the user terminal can.
Peak memory and visual acceptance are separately pending.

See :doc:`api` for the public contracts.

Shared dielectric parameters
----------------------------

``waxworks.rendering.dielectric.DielectricMaterial`` describes a medium using
its refractive index and linear RGB absorption coefficients per metre. Glass
geometry is independent of this material: bottles, panes and other closed
shells can share the same parameters and transport equations. Colour comes
from travelled distance through the medium, not an opacity override.

The local browser optical prototype uses these parameters and shared Fresnel
and Beer–Lambert shader equations. It traces interactions between glass meshes
using a triangle acceleration structure. This is not yet a capability of the
native inspection renderers or the legacy material gallery. Roughness, spectral
dispersion and nested overlapping volumes remain unsupported in that prototype.

.. doctest::

   >>> from waxworks.rendering.dielectric import DielectricMaterial
   >>> glass = DielectricMaterial(1.52, (850., 180., 1100.))
   >>> tuple(round(v, 3) for v in glass.transmittance(.004))
   (0.033, 0.487, 0.012)
