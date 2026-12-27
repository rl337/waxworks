"""Screen-space coverage for opaque hair, fur and particle ribbon meshes."""

import ctypes as ct


class StrandPass:
    """Collect world-space ribbon triangles for a shared, depth-tested resolve.

    The native camera pass accepts linear RGB and one shading normal per
    triangle. Grid 4 adds 16 samples per base pixel (64 with a 2x2 camera).
    Call resolve after opaque draws and before compositing moving overlays.

    The injected native library chooses the coverage implementation. The
    threaded tile build (WW_STRAND_LANES) bounds the three triangle edge
    tests over the 4x4 sample footprint before entering the inner loop.
    Thin diagonal ribbons otherwise pay for sixteen tests per pixel across
    their entire bounding box at every shutter time. Geometry, projection
    and depth can change between shutters, so reuse no visibility decisions.
    The one-lane build remains the exhaustive reference. Grids 1 and 2
    also retain exhaustive sampling. Compare raw RGB before compression
    when changing the numerical margin or enabling another grid.

    On the M5, serial coverage accounted for 26.2 of 37.4 seconds at Reed
    Bed frame 3996. With the same four shutter workers and three tile
    lanes per exposure, the full frame dropped from 6.47 to 4.46 seconds
    in two runs per version. This is a scene-specific CPU measurement.
    """

    def __init__(self, native, grid=4):
        if type(grid) is not int or grid not in (1, 2, 4):
            raise ValueError("Expected a 1, 2 or 4 wide strand grid")
        self.grid = grid
        self._raster = native.strand_pass
        pointer = ct.c_void_p
        self._raster.argtypes = [pointer, ct.c_int, pointer, pointer, pointer, ct.c_int]
        self._raster.restype = ct.c_int
        self._batches = []

    def add(self, triangles, colors, normals):
        """Queue (N,3,3) vertices and (N,3) colours and normals in camera world units."""
        import numpy as np

        xyz, rgb, axes = (
            np.ascontiguousarray(a, dtype="f") for a in (triangles, colors, normals)
        )
        if (
            xyz.ndim != 3
            or xyz.shape[1:] != (3, 3)
            or rgb.shape != (len(xyz), 3)
            or axes.shape != rgb.shape
        ):
            raise ValueError("Inconsistent strand geometry")
        if not all(np.isfinite(a).all() for a in (xyz, rgb, axes)):
            raise ValueError("Non-finite strand geometry")
        if len(xyz):
            self._batches.append((xyz, rgb, axes))

    def add_particles(self, points, radii, colors, normals, eye):
        """Build tapered camera-facing ribbons from ordered particle chains.

        Supply (strands, nodes, 3) world positions with at least two nodes.
        Radii broadcast to (strands, nodes) in the same units. Supply a
        linear colour and a coat normal per strand, or one of each for all.
        The camera eye is a world XYZ position. Invalid shapes or negative
        radii raise ValueError. Collapsed segments contribute no coverage.
        """
        import numpy as np

        p = np.asarray(points, dtype="f")
        if p.ndim != 3 or p.shape[-1] != 3 or p.shape[1] < 2:
            raise ValueError("Expected particle chains with at least two nodes")
        radius = np.broadcast_to(np.asarray(radii, dtype="f"), p.shape[:2])
        if (radius < 0).any() or not np.isfinite(radius).all():
            raise ValueError("Expected finite nonnegative strand radii")
        eye = np.asarray(eye, dtype="f")
        if eye.shape != (3,):
            raise ValueError("Expected an XYZ camera position")
        tangent = np.gradient(p, axis=1)
        side = np.cross(tangent, eye - p)
        side *= (radius / np.maximum(np.linalg.norm(side, axis=2), 1e-20))[..., None]
        left, right = p - side, p + side
        faces = np.stack(
            (
                left[:, :-1],
                right[:, :-1],
                left[:, 1:],
                right[:, :-1],
                right[:, 1:],
                left[:, 1:],
            ),
            axis=2,
        )

        def per_face(values):
            return np.repeat(
                np.broadcast_to(values, (len(p), 3)), 2 * (p.shape[1] - 1), axis=0
            )

        self.add(faces.reshape(-1, 3, 3), per_face(colors), per_face(normals))

    def resolve(self, view, *, coverage=None):
        """Update camera colour and depth in place. Return base pixels in active tiles."""
        import numpy as np

        if not self._batches:
            return 0
        xyz, rgb, axes = (np.concatenate(group) for group in zip(*self._batches))
        self._batches.clear()
        if coverage is not None:
            if self.grid != 4:
                raise ValueError("CUDA coverage requires four samples per axis")
            return coverage(view, xyz, rgb, axes)
        touched = self._raster(
            ct.byref(view),
            len(xyz),
            xyz.ctypes.data,
            rgb.ctypes.data,
            axes.ctypes.data,
            self.grid,
        )
        if touched < 0:
            raise MemoryError("Strand tile budget exceeded")
        return touched
