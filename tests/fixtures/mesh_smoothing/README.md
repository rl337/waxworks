# Measured selected-point smoothing

Original synthetic geometry and numeric measurements, Richard Lee, MIT.
Reference operator: Blender 5.2.2 LTS `d13f752e3b9c`, Edit Mode Mesh Smooth,
`bpy.ops.mesh.vertices_smooth`, XYZ enabled, identity transform. Each fixture
selects only vertex 0 and leaves every neighbour pinned. The JSON stores actual
float32 input/output coordinates, faces, settings, provenance and measurement
script hash. No course geometry or reference pixels are included.

Use the seed-only `SmoothStroke` response through `AssetActions.sculpt_mesh` to
compare the same local update. Radius .05 m excludes neighbours; the seed's radial
weight is exactly one. The absolute 2e-7 m tolerance covers measured float32
roundoff at these fixture scales. Separate analytical cases verify the pinned
regular bump's exact decay. Native default caps/local guards remain in force;
this fixture is not a test of their activation.

This does not qualify whole-brush support/falloff, sculpt Smooth, subdivision,
implicit fairing or a character smoothing setting. The uneven sampling and narrow
wedge cases deliberately expose tangential drift despite valid local smoothing.
Default tests require neither Blender nor downloads. The optional external
measurement script is maintained with the private course study.
