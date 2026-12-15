"""Native Metal rendering and intersection checks for successive RayGeometry poses."""

from importlib.resources import files
from math import isfinite
from struct import pack
from time import monotonic, sleep

_SHADER = """
#include <metal_stdlib>
#include <metal_raytracing>
using namespace metal;
using namespace metal::raytracing;
kernel void trace_pose(device const packed_float3 *paths [[buffer(0)]],
                       device float2 *hits [[buffer(1)]],
                       primitive_acceleration_structure scene [[buffer(2)]],
                       uint i [[thread_position_in_grid]]) {
    ray r;
    r.origin = float3(paths[2*i]);
    r.direction = float3(paths[2*i+1]);
    r.min_distance = 1e-7f;
    r.max_distance = 1.f;
    intersector<triangle_data> query;
    query.assume_geometry_type(geometry_type::triangle);
    query.force_opacity(forced_opacity::opaque);
    query.accept_any_intersection(false);
    auto h = query.intersect(r, scene);
    hits[i] = h.type == intersection_type::none ? float2(-1,1)
               : float2(float(h.primitive_id),h.distance);
}
"""


class MetalUnavailable(RuntimeError):
    """No native device available for the study."""


class MetalMotionProbe:
    """Keep the last successful structure alive for out-of-place refits."""

    def __init__(self, *, _metal_api=None):
        M = _metal_api
        if M is None:
            try:
                import Metal as M
            except ImportError as exc:
                raise MetalUnavailable("Missing Metal bindings") from exc
        self.M = M
        device = self.device = M.MTLCreateSystemDefaultDevice()
        if device is None or not device.supportsRaytracing():
            raise MetalUnavailable("No Metal ray tracing device")
        self.queue = device.newCommandQueue()
        library, error = device.newLibraryWithSource_options_error_(
            _SHADER + files("waxworks.rendering").joinpath("motion.metal").read_text(),
            None,
            None,
        )
        if library is None:
            raise RuntimeError(str(error))
        self.pipeline, error = device.newComputePipelineStateWithFunction_error_(
            library.newFunctionWithName_("trace_pose"), None
        )
        if self.pipeline is None:
            raise RuntimeError(str(error))
        self.shading, error = device.newComputePipelineStateWithFunction_error_(
            library.newFunctionWithName_("shade_pose"), None
        )
        if self.shading is None:
            raise RuntimeError(str(error))
        self.macro, error = device.newComputePipelineStateWithFunction_error_(
            library.newFunctionWithName_("macro_pose"), None
        )
        if self.macro is None:
            raise RuntimeError(str(error))
        self.structure = self.topology = None
        self._positions = self._vertices = None

    def trace(self, pose, paths):
        """Return packed float32 (triangle ID, distance) per XYZ origin/direction."""
        if not paths or len(paths) % 24:
            raise ValueError("Expected packed float32 ray pairs")
        return self._dispatch(pose, paths, len(paths) // 24, None, False)

    def render_cutaway(
        self,
        pose,
        colors,
        width,
        height,
        *,
        span,
        left,
        top,
        eye,
        wall,
        mirror_x,
        mirror_y,
        slope,
        ground,
        light,
        rebuild=False,
    ):
        """Return RGBA8 for an orthographic +Y view with a right-hand mirror.

        Supply packed float32 RGB per triangle, bounds in metres and a
        direction towards the light. Place the mirror beyond the right
        edge to disable it. Serial use only. Limit output to 4K UHD.
        """
        if (
            type(width) is not int
            or type(height) is not int
            or not (0 < width <= 3840 and 0 < height <= 2160)
        ):
            raise ValueError("Invalid cutaway size")
        if len(colors) != 12 * len(pose.order):
            raise ValueError("Expected one packed RGB triple per triangle")
        values = (
            width,
            span,
            left,
            top,
            eye,
            wall,
            mirror_x,
            mirror_y,
            slope,
            ground,
            *light,
        )
        if (
            len(values) != 13
            or not all(isfinite(x) for x in values)
            or span <= 0
            or eye >= wall
            or slope <= 1
            or mirror_y >= wall
            or not any(light)
        ):
            raise ValueError("Invalid cutaway camera or light")
        return self._dispatch(
            pose, pack("<13f", *values), width * height, colors, rebuild
        )

    def render_macro(
        self,
        pose,
        colors,
        width,
        height,
        *,
        samples,
        target_x,
        target_z,
        distance,
        tilt,
        aperture,
        span,
        focus_offset=0.0,
        surfaces=None,
        normals=None,
        rebuild=False,
    ):
        """Render a perspective view aimed at (target_x, 0, target_z) in metres.

        Aperture is pupil radius. Span is the horizontal field at the target.
        Signed focus_offset shifts focus along the lens axis in metres
        without moving the camera. Negative values focus closer.
        Tilt is the downward slope relative to the camera's Y component.
        Rebuild when growth moves triangles far outside their rest bounds.
        Optional packed float4 per triangle gives a moving texture origin
        in metres and bump strength. Negative strength rounds a clod
        around its origin. Zero preserves the original material.
        Optional signed byte XYZ normals are packed per triangle corner.
        All-zero triples request the default shading normal.
        Optional rest_positions are packed XYZ metres per triangle corner
        for the deforming prefix. Other triangles retain their texture origin.
        A pose may carry corner_attributes for a prefix of the triangles,
        three float4 (linear RGB and foliage response) records per face.
        """
        if not all(
            type(n) is int and 0 < n <= limit
            for n, limit in ((width, 3840), (height, 2160), (samples, 128))
        ):
            raise ValueError("Invalid macro render budget")
        rest_positions = getattr(pose, "rest_positions", b"")
        if rest_positions and (
            len(rest_positions) % 36 or len(rest_positions) > 36 * len(pose.order)
        ):
            raise ValueError("Expected three rest positions per triangle")
        corner_attributes = getattr(pose, "corner_attributes", b"")
        if corner_attributes and (
            len(corner_attributes) % 48 or len(corner_attributes) > 48 * len(pose.order)
        ):
            raise ValueError("Expected three face corners per triangle")
        values = (
            width,
            height,
            samples,
            target_x,
            target_z,
            distance,
            tilt,
            aperture,
            span,
            focus_offset,
            len(corner_attributes) // 48,
            len(rest_positions) // 36,
        )
        if (
            not all(map(isfinite, values))
            or min(distance, span, distance + focus_offset) <= 0
            or aperture < 0
            or len(colors) != 12 * len(pose.order)
        ):
            raise ValueError("Invalid lens or triangle albedo")
        if surfaces is None:
            surfaces = bytes(16 * len(pose.order))
        if len(surfaces) != 16 * len(pose.order):
            raise ValueError("Expected one surface record per triangle")
        if normals is None:
            normals = bytes(9 * len(pose.order))
        if len(normals) != 9 * len(pose.order):
            raise ValueError("Expected three packed normals per triangle")
        return self._dispatch(
            pose,
            pack("<12f", *values),
            width * height,
            colors,
            rebuild,
            surfaces=surfaces,
            normals=normals,
        )

    def _dispatch(
        self, pose, paths, count, colors, rebuild, surfaces=None, normals=None
    ):
        M, d = self.M, self.device
        pipeline = self.pipeline if colors is None else self.shading
        if surfaces is not None:
            pipeline = self.macro
        size_bytes = count * (8 if colors is None else 4)

        def upload(data):
            return d.newBufferWithBytes_length_options_(
                data, len(data), M.MTLResourceStorageModeShared
            )

        result = d.newBufferWithLength_options_(
            size_bytes, M.MTLResourceStorageModeShared
        )
        cmd = self.queue.commandBuffer()
        refit = not rebuild and self.topology == pose.topology
        # Per probe, retain one immutable position stream and its device copy
        # (64 MiB each at most). Rays and shading inputs are always fresh.
        reuse = refit and self._positions is not None and self._positions == pose.vertices
        if reuse:
            vertices, dest = self._vertices, self.structure
        else:
            geo = M.MTLAccelerationStructureTriangleGeometryDescriptor.descriptor()
            vertices = upload(pose.vertices)
            geo.setVertexBuffer_(vertices)
            geo.setVertexStride_(12)
            geo.setVertexFormat_(M.MTLAttributeFormatFloat3)
            geo.setTriangleCount_(len(pose.order))
            geo.setOpaque_(True)
            desc = M.MTLPrimitiveAccelerationStructureDescriptor.descriptor()
            desc.setGeometryDescriptors_([geo])
            desc.setUsage_(M.MTLAccelerationStructureUsageRefit)
            sizes = d.accelerationStructureSizesWithDescriptor_(desc)
            dest = d.newAccelerationStructureWithSize_(sizes.accelerationStructureSize)
            size = sizes.refitScratchBufferSize if refit else sizes.buildScratchBufferSize
            scratch = d.newBufferWithLength_options_(
                max(1, size), M.MTLResourceStorageModePrivate
            )
            encoder = cmd.accelerationStructureCommandEncoder()
            if refit:
                encoder.refitAccelerationStructure_descriptor_destination_scratchBuffer_scratchBufferOffset_(
                    self.structure, desc, dest, scratch, 0
                )
            else:
                encoder.buildAccelerationStructure_descriptor_scratchBuffer_scratchBufferOffset_(
                    dest, desc, scratch, 0
                )
            encoder.endEncoding()
        compute = cmd.computeCommandEncoder()
        compute.setComputePipelineState_(pipeline)
        compute.setBuffer_offset_atIndex_(upload(paths), 0, 0)
        compute.setBuffer_offset_atIndex_(result, 0, 1)
        compute.setAccelerationStructure_atBufferIndex_(dest, 2)
        if colors is not None:
            compute.setBuffer_offset_atIndex_(vertices, 0, 3)
            compute.setBuffer_offset_atIndex_(upload(colors), 0, 4)
        if surfaces is not None:
            compute.setBuffer_offset_atIndex_(upload(surfaces), 0, 5)
            compute.setBuffer_offset_atIndex_(upload(normals), 0, 6)
            compute.setBuffer_offset_atIndex_(
                upload(getattr(pose, "corner_attributes", None) or bytes(16)), 0, 7
            )
            compute.setBuffer_offset_atIndex_(
                upload(getattr(pose, "rest_positions", None) or bytes(12)), 0, 8
            )
        compute.dispatchThreads_threadsPerThreadgroup_(
            M.MTLSizeMake(count, 1, 1),
            M.MTLSizeMake(pipeline.threadExecutionWidth(), 1, 1),
        )
        compute.endEncoding()
        cmd.commit()
        deadline = monotonic() + 20
        # Short ray batches can finish well within a millisecond. Yield
        # early, then back off for longer renders without spinning.
        delay = 0.00005
        while (status := cmd.status()) != M.MTLCommandBufferStatusCompleted:
            if status == M.MTLCommandBufferStatusError:
                raise RuntimeError(str(cmd.error()))
            if monotonic() > deadline:
                raise TimeoutError("Metal ray probe timed out")
            sleep(delay)
            delay = min(delay * 2, 0.001)
        self.last_update = "reuse" if reuse else "refit" if refit else "build"
        if isinstance(pose.vertices, bytes) and len(pose.vertices) <= 64 * 1024**2:
            self._positions, self._vertices = pose.vertices, vertices
        else:
            self._positions = self._vertices = None
        self.last_gpu_seconds = cmd.GPUEndTime() - cmd.GPUStartTime()
        self.structure, self.topology = dest, pose.topology
        return bytes(result.contents().as_buffer(size_bytes))
