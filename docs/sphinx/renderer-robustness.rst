Backend consistency and robustness
==================================

Two renderers can agree on a wrong picture when they share a shader.
They can also disagree on a single hit that changes a reflection several
bounces later. Establish the intended result before comparing speed.

Choose a comparison
-------------------

.. list-table::
   :header-rows: 1

   * - Question
     - Evidence
     - What remains open
   * - Did scheduling alter the picture?
     - Compare decoded pixel hashes for ordinary and measured passes.
     - A shared bug can survive every repeat.
   * - Did a lossless optimisation change a pixel?
     - Compare against the original implementation at fixed settings.
     - A newer control may already have drifted.
   * - Are two APIs close enough for a specific shot?
     - Set spatial and temporal limits first. Inspect the largest errors.
     - A mean error can hide a bright cluster or a flashing edge.
   * - Did traversal miss the correct surface?
     - Check hit identity and distance against independent geometry.
     - Rechecking only reported hits overlooks silent misses.

Pin the scene and camera hashes, absolute clock, samples, seed, dimensions,
colour conversion and quality. Record actual device, driver, API, selected
plan and fallback. Compare linear radiance where available before checking
display pixels. Tone mapping can hide differences. Keep setup, tracing,
readback, file output and end-to-end time separate.

Where precision breaks
----------------------

Test shared edges, grazing rays, thin surfaces and motion across a rebuild.
Compare fresh builds with refits and unchanged geometry with reuse. For the
independent ray path, inspect the candidate, replay reason and final hit.
Rational replay checks the packed float32 triangles. It cannot recover a
feature lost during packing. Enable ``Verification(audit_misses=True)`` to
check missing candidates and disclose any triangle budget exhaustion.

The OptiX optical worker uses a different heuristic. On Riverbed frame 192
it retraced 24,478 suspect hits and changed 5,833 decisions. These are ray
counts. At UHD the final mean absolute channel difference against CUDA was
0.000167 RGB8 levels, with a peak of four and 57 pixels above one level.
The provisional limits of 0.00025, four and 80 apply only to this frame.
Both paths share shading, so independent lighting validation remains open.

Find flicker and persistent errors
----------------------------------

Frames 192–193 share a static camera. Use moving frames 288–290 instead.
In the 512 by 288 study, peak spatial and temporal differences were both
three levels. To compare two directories of numbered RGB PNGs before
encoding, use an exclusive stop index::

   python scripts/render_residuals.py build/reference build/candidate --start 288 --stop 291

The tool computes candidate minus reference for each channel. Flicker is
the change in that signed difference between adjacent frames. A pixel that
goes from +3 to -3 has a temporal error of six even though each frame peaks
at three. Gaps reset temporal history. The tool's default limits allow a
peak and flicker of eight levels each. Above three levels, an eight-connected
cluster may contain one pixel and a pixel may persist for one frame.
These defaults serve a different comparison from the UHD study.

Check the worst coordinates and preserve the failing input. Exit code 1
means a threshold failed and 2 means invalid input. Matching receipts
are checked when present. Verify provenance yourself when they are absent.

Failure and promotion
---------------------

An explicit API request must stay on that API. In automatic inspection,
an unavailable backend can trigger a reported retry within the original
deadline. CPU retry requires opt-in. Reject corrupt images, invalid receipts
and broken transfers. Test cancellation and resume before trusting a batch.

Reduce discrepancies to offline regression tests. Retain the original
control and keep failed candidates experimental. Report untested combinations
separately. For Riverbed, moving geometry, particles, authored lighting,
linear radiance and silent misses still need independent film validation.
See :doc:`native-rendering` for reproduction and :doc:`renderer-optimizations`
for the scope of each tuning decision.
