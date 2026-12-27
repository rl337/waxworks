"""Sequential Metal motion rendering for opaque, role-coloured cutaways."""

from math import isfinite
from struct import pack

from waxworks.rendering.metal_motion import MetalMotionProbe
from waxworks.rendering.moving_geometry import RayGeometry


class MeshAnimation:
    """Sample an absolute pose for each exposure and keep only the last snapshot.

    Supply a Metal renderer or leave it unset to acquire one. Frame output
    is RGB8. The optional NumPy dependency is loaded only when rendering.
    """

    def __init__(self, width, height, view, palette, renderer=None):
        self.width, self.height = width, height
        self.view = dict(view)
        self.palette = {}
        for role, color in palette.items():
            if len(color) != 3 or not all(isfinite(x) and 0 <= x <= 1 for x in color):
                raise ValueError("Expected linear RGB in [0,1]")
            self.palette[role] = pack("<3f", *color)
        self.renderer = renderer if renderer is not None else MetalMotionProbe()
        self.previous = None

    def frame(self, interval, samples=1):
        """Average stratified midpoint samples in linear light over the interval."""
        if type(samples) is not int or not 1 <= samples <= 32:
            raise ValueError("Expected 1 to 32 shutter samples")
        import numpy as np

        total = None
        for i in range(samples):
            t = interval.start + (interval.end - interval.start) * ((i + 0.5) / samples)
            meshes = interval.sample(t)
            pose = RayGeometry.sample(meshes, self.previous)
            colors = b"".join(self.palette[m.role] * len(m.triangles) for m in meshes)
            rgba = self.renderer.render_cutaway(
                pose, colors, self.width, self.height, **self.view
            )
            rgb = np.frombuffer(rgba, np.uint8).reshape(self.height, self.width, 4)[
                :, :, :3
            ]
            self.previous = pose
            if samples == 1:
                return rgb.tobytes()
            # Invert the shader's square-root transfer before combining samples.
            if total is None:
                total = np.zeros(rgb.shape, np.float32)
            total += np.square(rgb, dtype=np.float32)
        return np.rint(np.sqrt(total / samples)).astype(np.uint8).tobytes()
