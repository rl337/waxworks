Renderer optimisations
======================

Which backend owns a change?
----------------------------

Selection chooses a handler. Inheritance determines what it can reuse. For
example, a GB10 can use CUDA batching even when OptiX is unavailable. Other
CUDA devices inherit no GB10 preference.

``BackendChain.select`` visits eligible APIs in the order below, probing
each at most once and constructing only the first match. The final entry,
``HardwareAcceleration``, is a shared base outside the selection order.
``GenericRendererBackend`` supplies the CPU reference and image contract.
``HardwareAcceleration`` adds family matching. Explicit requests constrain
eligible APIs. See :doc:`renderer-robustness` for failure handling.

Inspect support without constructing a device:

.. doctest::

   >>> from waxworks.rendering.backends import GB10Backend
   >>> GB10Backend.supported_optimizations()["optical-batch"].__name__
   'CudaBackend'

The list includes companion motion probes and optical workers. Check the
actual plan for each job. M5 inspection leaves the snow kernel unused.

.. backend-inventory

Metal and its descendants
-------------------------

.. _metal-runtime:

Reuse the inspection pipeline
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

MetalRenderer retains its shader, pipeline and queue per instance. Serial
calls still upload current geometry. Reuse saves setup within a worker.
Report cold startup separately.

.. _metal-strips:

Bound inspection commands
~~~~~~~~~~~~~~~~~~~~~~~~~

Metal inspection submits up to 16 rows at a time with a 32-thread cap. Short
commands bound cancellation latency at the cost of more submissions.
Submitted commands cannot be preempted.

.. _metal-refit:

Refit moving geometry
~~~~~~~~~~~~~~~~~~~~~

The Metal motion probe keeps the last successful structure while updating
positions out of place. Matching topology permits refit. Changed topology or
an explicit rebuild requires a fresh structure. Compare hits after
deformation.

.. _metal-reuse:

Reuse unchanged geometry
~~~~~~~~~~~~~~~~~~~~~~~~

The motion probe compares topology and positions exactly. A match without a
forced rebuild permits another ray batch without updating geometry. This
saved GPU work in 512-ray probes. A matching shader plan alone is
insufficient.

.. _metal-poll:

Reduce completion latency
~~~~~~~~~~~~~~~~~~~~~~~~~

The motion probe starts with a 50 microsecond sleep and doubles it up to one
millisecond. Short probes benefited. The full scene took 224.36 versus
224.59 ms, too close to claim a throughput gain.

M5 Max snow workload
--------------------

M5Backend delegates to MetalOptimizationPolicy. All six changes require
Apple M5 Max, 1280 by 720, 64 samples and explicitly absent plants. The v1
worker assumes 6,000 crystals and a rebuild every fourth frame. Other M5
models, sizes and growth scenes retain the scalar plan.

The private Snowdrift study measured frames 96–103, seed 337. Numbers below
are paired means from pose to readback, excluding compilation, PNG writes
and transport. Two full comparisons went from 215.67 to 99.41 and 225.60 to
100.36 ms. All 256 measured images matched the expanded control and passed
the OptiX residual check. These historical measurements apply only to this
workload.

.. _snow-tiles:

Group nearby pixels
~~~~~~~~~~~~~~~~~~~

Map 32 pixels to an 8 by 4 tile to keep neighbouring work together. Preserve
absolute pixel seeds. Linear to tiled took 214.61 to 197.94 and 216.59 to
199.87 ms.

.. _snow-ao:

Stop binary occlusion at the first blocker
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Any hit answers a binary occlusion query. Transparent attenuation still
needs ordered distances. Alone this measured 214.18 and 215.38 ms, near
baseline. With tiles it measured 196.28 and 198.97 ms.

.. _snow-pose:

Compute each crystal pose once
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Reuse a transform across 504 expanded vertices per crystal. Preserve
arithmetic and triangle order and recompute for each pose. Times fell from
199.92 to 163.92 and 213.69 to 167.42 ms.

.. _snow-lanes:

Share a pixel across SIMD lanes
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Each of 32 lanes evaluates two samples. One writer sums in original order
with fast math disabled. Require a compatible SIMD width. The expanded
control fell from 164.53 to 121.60 and 163.10 to 120.97 ms.

.. _snow-specialization:

Compile out plant branches
~~~~~~~~~~~~~~~~~~~~~~~~~~

Remove growth, shading and camera branches only when the workload guarantees
zero plants. Recompile when features change. Times fell from 121.09 to
103.18 and 120.59 to 103.31 ms.

.. _snow-dispatch:

Increase the dispatched threadgroup
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Request 1,024 threads for direct expanded traversal. Clamp to the pipeline
maximum and round down to complete SIMD groups. Moving from 32 threads
reduced 104.30 to 101.53 and 102.17 to 99.54 ms. Changing the compiler
ceiling alone produced identical kernel text. Occupancy remains unmeasured.

NVIDIA optical work
-------------------

.. _optical-batch:

Share setup across camera poses
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The NVIDIA optical worker compiles and builds static Riverbed geometry once
per batch. Trace poses sequentially and check for competing work between
16-sample launches. Limit each submission to 12 frames and 34 million
pixels, at most four UHD frames. Changing geometry requires new inputs.

.. _optical-resume:

Resume verified frames
~~~~~~~~~~~~~~~~~~~~~~

The CUDA and OptiX sequence workflow checks receipts against current inputs
before resubmitting missing frames. A stale camera or scene digest
invalidates a checkpoint. Reject partial transfers. Report avoided frames
separately from tracing speed.

.. _gb10-optix:

Prefer OptiX for qualified local batches
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

GB10 refines CUDA automatic selection for Riverbed at 128 samples. Require
the runtime and verified headers. Otherwise stay on CUDA. SSH needs explicit
selection. At UHD frame 192 took 8.162 seconds to trace on CUDA and 2.244 on
OptiX. Cold jobs took 15.004 and 9.703 seconds. Peak RGB8 difference was
four levels.

.. _optix-replay:

Replay suspect intersections selectively
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The OptiX optical path, including when selected by GB10, can repeat
uncertain intersections in double precision before shading. This checks
grazing and nonfinite hits while keeping ordinary traversal fast. Count
changed hits. Silent misses can escape this check.

Desktop and browser previews
----------------------------

.. _gl-strips:

Bound desktop readback
~~~~~~~~~~~~~~~~~~~~~~

OpenGLPolicy defaults to 16 rows per strip to bound time between
cancellation checks. Preserve top-down coordinates across boundaries. Check
for seams in a real offscreen context. No throughput gain is assumed.

.. _webgl-indices:

Stream transparent face order
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Keep immutable corner data on the GPU and change index order per view.
Preserve corner UVs at label seams. WebGL 1 needs the unsigned-int extension
for larger indices. Check sorting in a browser.

Experiments outside the M5 default
----------------------------------

Instancing and top-level refits
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Three meshes cut position uploads from 36,288,000 to 402,144 bytes including
transforms. Top-level builds took about 148 ms against 152 for refits. Two
pixels exceeded three levels against expanded geometry, failing exact
parity.

Rebuilding expanded geometry every frame
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Full rebuilds shifted individual channels by one level. Retain the
four-frame schedule and compare against the original expanded hashes.

Shadow rejection grids
~~~~~~~~~~~~~~~~~~~~~~

A 512 grid rejected 36.3% of sunlight samples but only 7.5% belonged to
fully skippable groups. Cost rose from 114.26 to 123.53 ms.

Precomputed shadow masks
~~~~~~~~~~~~~~~~~~~~~~~~

Moving rejection decisions into a mask still cost more than direct
traversal. Keep the mask as a diagnostic for testing whether an entire group
can skip work.

Compact ray queues
~~~~~~~~~~~~~~~~~~

Packing five steps reduced storage from 4,480 to 1,920 bytes per group.
Pixels matched, yet the compact queue took about 161 ms against 115 direct.
A specialised retest still took about 153 against 103 ms.

Deferred normals
~~~~~~~~~~~~~~~~

Delaying normal evaluation alone measured 121.02 and 120.55 ms, effectively
unchanged. Removing plant branches accounted for the larger improvement.

Shader omissions
~~~~~~~~~~~~~~~~

Removing haze, mirrors or shadows isolates their cost but changes the
picture. Omitting haze shadows took 73.73 ms against 114.19 ms at 32 lanes.
Costs overlap. Never add the savings or promote these controls. See ``python
-m pydoc waxworks.rendering.metal_optimization`` for trial flags and
timings.
