# Reed Bed production review

The running cut is 5,472 frames at 24 fps. The longer narrative cue sheet uses a different clock. Render requests and checks below use absolute frames from the running cut. Ranges exclude their end.

| Seconds | What to check | Delivery path |
| --- | --- | --- |
| 0–29 | Solar disc, cloud silhouette, rain, lightning | CUDA weather, 432 samples, mist and session batching |
| 29–38 | Puddle registration as the weather clears | Composite the cached foreground into each weather sample before integration |
| 38–74 | Bank, wet grit, shell thickness, cotyledons | Interpolated terrain, mineral and packed earth shading, rounded grain cages, contact, seed surfaces |
| 74–108 | Closed scarlet bud by 85 s, panorama, meadow descent | Temporal leaves, native grass, shadows and linear coverage resolve |
| 108–126 | Flower opening and nearby white petals | Select petal detail from projection and lens blur, cull offscreen heads |
| 126–128 | Track one flower through the camera change | Register the two cameras to the same corolla. Blend inside the corolla from 126.55 to 126.85 s, then ease into the visit pose |
| 128–198 | Wing beats, takeover, landing, fur | Stabilised camera, shared seed clearing, 4×4 strand grid, separate wing sampling for close workers, paired exposures where eligible |
| 198–217 | Staggered fruiting, grass drying, seed contact | Smooth capsule normals, periodic seed coats, soft soil contact, shared terrain and worn stones |
| 217–222 | Pull away from the spent corolla | At frame 5208 the clearing fills the frame. Keep the fallen petals, lid and seeds. Replace off-camera plants with cracked soil and short fragments of straw before the view widens. |
| 222–228 | One skyline, no terrain underside, final pose | Tilt about the raised eye. Reproject the opening plate and settle on the original first frame |

## Repeatable checks

Use the production cycle for reference renders. Check pairs 695/696, 911/912, 3071/3072, 4751/4752, 5207/5208 and 5471/0. Inspect intermediate frames during the approach and final tilt as well. The 126 s overlap temporarily renders both worlds. Look for background ghosting or a blade crossing the corolla.

The shutter plan is measured from the existing one-second draft clips. Regenerate changed proxies before quoting a delivery estimate. A new source digest separates finished renders but does not replace old input clips. The draft and proof paths now use the production cycle for growth and visits at a single scene time. Keep storm rendering on the configured weather worker.

For performance comparisons keep source, resolution, frames and shutter levels identical. Compare uncompressed RGB with WAXWORKS_REED_SERIAL=1 before timing eligible parallel runs. Include scene preparation separately from per-frame work. Experimental CUDA coverage, residency and temporal trials stay isolated until equivalence and throughput are demonstrated.

### Camera-driven detail

Pass `scene=MeadowScene()` to `with_cycle` in reed_production.py. Flowers, poppies,
grass and workers default to automatic selection. The featured subject defaults to
foreground. For a group override use e.g. `MeadowScene(poppies=SceneRole.FOREGROUND)`.
Foreground requests full geometry, background requests medium and distant requests
the coarsest representation. Objects with one authored version keep that version.

Each AdaptableDetailObject owns a detail profile. Projected radius uses the current
camera focal length in raster pixels and depth along its forward axis. Blur reduces
the effective size by at most five times. Geometry crossing the focus plane keeps
its sharp size. Selection is per view and discrete, so review moving shots near
thresholds for popping. The native meadow reads the flower thresholds and cached
meshes from MeadowPlant. The bee field uses a static folded grass mesh by default.
Rebuild exposure and performance baselines after changing profiles.
