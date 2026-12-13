# Surrounding environment and reflections

Terrain extends from y=-53.6 to +61.6 m and x=-48 to +48 m, beyond the authored camera path in all horizontal directions. Rear grass occupies y=-34 to -6 m; additional tree bands sit near -25 and -40 m. Existing forward meadow placements retain their deterministic seeds. A 100 m enclosing sky sphere already existed and remains in use.

The whole-shot WebGL glass now samples a 256 px/face RGB cubemap captured from (0, 0.7, 0.65) m, in six directions, using scene meshes and the same surface lighting. Capture excludes glass, avoiding self-reflections/recursion, and uses a separate shader that cannot sample its target. It includes the scaffold, ground, vegetation and sky behind the camera. Camera aspect is corrected to 1:1 for each cube face. Approximate display-transform decoding restores linear radiance before applying Fresnel reflection.

Limitations: one shared static probe at t=0, no local parallax correction, no moving grass/rain/wetness updates in reflections, no mutual glass reflections, and no diffuse global illumination. The sky and rear geometry contribute to glass reflections; they do not yet provide physically integrated diffuse lighting. Full-scene refraction remains screen-space and does not see off-camera geometry. The isolated refraction study retains its controlled checkerboard environment.

Verification: scene rebuilt successfully; whole-shot 20 s bottle close-up renders with no captured WebGL errors/warnings. Root run_checks passes.
