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

Selection and verification
--------------------------

Run ``waxworks render-devices`` to inspect local visibility. NVIDIA inventory
and OptiX library presence do not establish a working adapter. WebGL needs a
browser. The profile field identifies the applicable hardware family.
Select the Python
reference deliberately or allow a reported retry with ``Selection(allow_cpu=True)``.

.. doctest::

   >>> from waxworks.actions import RenderActions
   >>> from waxworks.di import build_injector
   >>> from waxworks.rendering.devices import Backend, Selection
   >>> from waxworks.rendering.material_study import study_request
   >>> actions = build_injector().inject(RenderActions)
   >>> delivery = actions.render(study_request(size=8), Selection(Backend.CPU))
   >>> delivery.executor, delivery.image.backend, delivery.fallback
   ('local', 'python', None)

For motion, pass a mesh interval and absolute seconds to ``actions.pose``.
Supply the previous snapshot to reuse or refit it. Call ``actions.trace``
before shading to get a decision with a candidate, reasons and resolved hit.
Suspect distances and edges trigger exhaustive rational replay of the packed
float32 triangles. Use ``Verification(audit_misses=True)`` to check silent
misses too. Replay stops above its triangle budget. It cannot restore details
lost when packing vertices. This separate ray path does not change inspection
shading, the experimental GPU kernels or film delivery.

CUDA and OptiX inspection
-------------------------

Use an explicit target for SSH. Omitting the host selects the current machine.
The worker requires Linux, Bash, NVIDIA driver utilities, Python 3, GNU
coreutils and nvcc at ``/usr/local/cuda/bin/nvcc``. The SSH host must already
be trusted and accessible noninteractively. The default local policy tries
the most specific eligible handler before the general Metal and CUDA paths.
Python fallback requires explicit permission. Inspection with OptiX is explicit.

Backend delegation
~~~~~~~~~~~~~~~~~~

The project injector owns the chain. Each handler can decline using only the
device evidence. Only the first matching class is constructed. The generic
backend checks image dimensions and provenance. Hardware acceleration adds
device-family matching. M5 inherits Metal and GB10 inherits CUDA. Override
``WaxworksConfig.get_backend_chain_class`` to insert a specialised handler
ahead of its parent. Keep changes common to several devices on the parent.

.. doctest::

   >>> from waxworks.di import build_injector
   >>> from waxworks.rendering.backends import BackendChain
   >>> from waxworks.rendering.devices import Backend, Device
   >>> chain = build_injector().inject(BackendChain)
   >>> type(chain.resolve(Device(Backend.CUDA, True, "NVIDIA GB10"))).__name__
   'GB10Backend'
   >>> type(chain.resolve(Device(Backend.CUDA, True, "NVIDIA RTX 5090"))).__name__
   'CudaBackend'

M5 family detection is independent of Snowdrift's stricter M5 Max, resolution,
sampling and geometry requirements. Other scenes retain ordinary Metal plans.
An unknown or ambiguous NVIDIA inventory uses CUDA. Explicit remote jobs never
borrow local hardware identity.

Desktop OpenGL inspection is opt-in. Install the ``opengl`` extra and select
``Backend.OPENGL`` on a host with an offscreen GL 3.3 context. The browser
viewer uses WebGL, caching mesh vertices and changing transparent draw order
with index buffers. Large meshes without the 32-bit index extension retain
the sorted vertex upload path.

.. code-block:: python

   from pathlib import Path
   from waxworks.rendering.devices import NvidiaTarget
   target = NvidiaTarget(host="user@your-host", headers=Path("build/headers.tar.gz"))
   result = actions.render(study_request(), Selection(Backend.OPTIX, target=target))

For CUDA, use ``Backend.CUDA`` and omit headers. For OptiX, provide NVIDIA's
optix-dev v9.0.0 tag tarball from codeload.github.com with SHA-256
``069a5860040ea611e7eb6317f8e3bb0f0d54a5acac744568f7290d7cb8711c05``.
No SDK is fetched or installed. Only the pinned include tree is sent.

Run ``python scripts/nvidia_parity.py --host USER@HOST --headers PATH``
from a checkout for the three-material comparison. Use ``--local`` instead
of the host option for Linux on-device tests. Outputs stay under
``build/nvidia-study``. Each request compiles cold. Timings are seconds.
Transport overhead includes SSH, guard checks, process startup and cleanup.
The guard allows idle ComfyUI on port 8188 only with an empty queue, no
other compute processes, under 5 percent GPU use and 16 million KiB free
or available system memory. It checks before compilation and launch.
It cannot reserve the GPU against other clients. The worker cleans up on
shell exit. A disconnected client cannot confirm that cleanup succeeded.

These adapters support the same bounded still inspection as Metal. CUDA
tests projected coverage, while OptiX traces a triangle acceleration
structure. Neither implements production film transport or automatic
replay of uncertain hardware intersections.

Optical batches
---------------

Use :meth:`waxworks.actions.render.RenderActions.optical` with an
:class:`~waxworks.rendering.optical_batch.OpticalBatch` and either an explicit API or
local automatic selection. On GB10 the optical backend prefers OptiX when
the runtime and a local header archive are available. The worker verifies
the pinned archive before launch. Missing inputs leave CUDA selected. Use
``--local --backend auto`` for the Riverbed study. SSH still requires
``--backend cuda`` or ``--backend optix``. This path is independent of inspection limits. It currently
accepts Riverbed's static labelled geometry format and a sequence of sampled
camera poses, with up to 12 frames and 34 million output pixels per submission.
A 3840 by 2160 job can contain at most four frames. One process compiles once,
builds once and traces frames sequentially. Checks between 16-sample launches
watch for competing jobs. The renderer accumulates in linear RGB and returns
tone-mapped RGB8 after 128 samples with at most 24 interactions per path.

A near-edge or grazing hit, a nonfinite hit, or a rejected OptiX refinement
can trigger a second traversal using double precision before shading. Count
replays and changed hit identities separately. This is a heuristic over
reported hits, with no guarantee for silent misses or correlated errors.
The original Metal lighting, moving particles and full film are outside
this benchmark. Use the project sequence runner for verified local checkpoints.
A broken transfer never yields a partial batch. Resume verifies existing
receipts and resubmits missing frames from matching inputs.

GB10 benchmark checkpoint
-------------------------

On 14 December 2026 the same static Riverbed export and 128 sampled cameras
were used for frame 192 at 3840 by 2160 on a GB10 over SSH. These are single
cold runs. Times include the adapter's preparation and verified retrieval,
excluding production scene export, local PNG encoding and checkpoint writes.

.. list-table:: Frame 192 elapsed seconds
   :header-rows: 1

   * - Stage
     - CUDA
     - OptiX
   * - Compile
     - 1.341
     - 1.651
   * - Setup and upload
     - 0.421
     - 0.623
   * - Trace
     - 8.162
     - 2.244
   * - Transport and worker overhead
     - 4.259
     - 4.368
   * - Total including preparation, readback, tone mapping and verification
     - 15.004
     - 9.703

Mean absolute RGB8 channel difference was 0.000167, with a peak of four
levels and 57 pixels above one level. The provisional frame-specific limits
are 0.00025, four and 80 respectively. OptiX retraced 24,478 suspect hits
and changed 5,833 hit decisions. These counts refer to rays, not pixels.
Three moving-camera frames (288–290) at 512 by 288 had peak spatial and
temporal errors of three levels. Adjacent frames 192–193 share a static
camera and are unsuitable as a motion test.

For reproduction, use the Riverbed sequence runner in
``productions/rain_cave/native_experiments/cuda/sequence.py`` with
``--start 192 --stop 193 --width 3840`` on both backends. Follow the
adjacent README for input preparation and explicit host selection.
Compare decoded RGB pixels before encoding. Check the matching checkpoint
scene and camera hashes, then use ``scripts/render_residuals.py`` on the
two frame directories for the moving-camera range.

Before film adoption, validate changing geometry, authored lighting,
particle motion, linear radiance and silent misses against independent
references. The two GPU paths share shading code and can agree on an error.

Measuring production frames
----------------------------

Use the same project, frame order and renderer for both runs::

    waxworks render riverbed-resonance --frames 24,0 --watcher
    waxworks render riverbed-resonance --frames 24,0 --watcher --benchmark

Omit ``--watcher`` to run locally. The injected renderer supplies a prepared
``FrameScene`` to ``FrameActions.render``. Benchmarking warms each implementation
once and measures four passes. Compare the selected implementation's pixel hashes
in ``frames.jsonl``. Frame times exclude worker startup and movie encoding.
Only projects that supply controls can show a speed difference between variants.
