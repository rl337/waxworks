"""Optional macOS Metal compute backend via PyObjC; imports remain GPU-independent."""
from __future__ import annotations

import platform
import struct
import time
from importlib.resources import files
from threading import Lock
from time import perf_counter

from waxworks.rendering.inspection_scene import _prepare
from waxworks.rendering.metal_optimization import MetalOptimizationPolicy
from waxworks.rendering.render_contract import (
    RenderCapabilities,
    Renderer,
    RenderRequest,
    RenderResult,
    RenderUnavailable,
    _checkpoint,
)


class MetalRenderer(Renderer):
    """Render inspection triangles on a local macOS Metal device, without fallback.

    Install the ``metal`` extra. Shader/pipeline/queue are reused per instance;
    render calls are serialized and geometry uploads are per request. Uses Metal
    float32 compute and shared-memory RGBA8 readback. Same feature limits as the
    Python reference. Dispatches at most 16 rows per command, checking cancellation
    and deadline while polling and between commands. Already submitted GPU work
    cannot be preempted; abandoned commands retain their resources until completed.
    No graphics windows or remote services are created.
    """

    def __init__(self, optimizations: MetalOptimizationPolicy = None):
        """Use the injected policy for inspection dispatch without touching Metal.

        Direct construction retains the standard policy. WaxworksConfig
        supplies the override in application code. Inspection never enables
        the scene-specific ray shader or changes the per-command row limit.
        """
        self.optimizations = optimizations if optimizations is not None else MetalOptimizationPolicy()
        self._runtime = None
        self._lock = Lock()

    def _setup(self):
        if self._runtime is not None:
            return self._runtime
        if platform.system() != 'Darwin':
            raise RenderUnavailable('Metal requires macOS; select PythonRenderer explicitly on other hosts')
        try:
            import Metal
        except ImportError as exc:
            raise RenderUnavailable('Install waxworks[metal] to use MetalRenderer') from exc
        device = Metal.MTLCreateSystemDefaultDevice()
        if device is None:
            raise RenderUnavailable('Metal cannot access a device in this process. A Metal-capable Mac may be restricted by the execution sandbox; no CPU fallback was used.')
        options = Metal.MTLCompileOptions.alloc().init()
        options.setFastMathEnabled_(False)
        library, error = device.newLibraryWithSource_options_error_(
            files('waxworks.rendering').joinpath('inspection.metal').read_text(), options, None)
        if library is None:
            raise RenderUnavailable(f'Metal shader compilation failed: {error}')
        function = library.newFunctionWithName_('inspect_mesh')
        pipeline, error = device.newComputePipelineStateWithFunction_error_(function, None)
        if pipeline is None:
            raise RenderUnavailable(f'Metal pipeline creation failed: {error}')
        queue = device.newCommandQueue()
        if queue is None:
            raise RenderUnavailable('Metal command queue allocation failed')
        self._runtime = Metal, device, pipeline, queue
        return self._runtime

    def capabilities(self) -> RenderCapabilities:
        """Describe supported inspection features without probing hardware."""
        return RenderCapabilities('metal', 'macOS Metal device accessible to this process; waxworks[metal]', 'float32; fast math disabled')

    def render(self, request: RenderRequest) -> RenderResult:
        """Return synchronized GPU pixels/timings; raise explicit device, input or budget errors."""
        start = perf_counter()
        triangles, ambient, exposure = _prepare(request, start)
        prepared = perf_counter()
        # A bounded acquire avoids letting contention bypass the render budget.
        while not self._lock.acquire(timeout=.01):
            _checkpoint(request, start)
        try:
            Metal, device, pipeline, queue = self._setup()
            _checkpoint(request, start)
            setup = perf_counter()
            payload = b''.join(struct.pack('<32f', *t) for t in triangles)
            source = device.newBufferWithBytes_length_options_(payload, len(payload), Metal.MTLResourceStorageModeShared)
            size = request.width*request.height*4
            output = device.newBufferWithLength_options_(size, Metal.MTLResourceStorageModeShared)
            if source is None or output is None:
                raise RenderUnavailable('Metal buffer allocation failed')
            group = self.optimizations.inspection().group_size(
                pipeline.threadExecutionWidth(), pipeline.maxTotalThreadsPerThreadgroup())
            uploaded = perf_counter()
            gpu_seconds = 0.
            for row in range(0, request.height, 16):
                _checkpoint(request, start)
                settings = struct.pack('<4I2f', request.width, request.height, len(triangles), row, ambient, exposure)
                command = queue.commandBuffer()
                encoder = command.computeCommandEncoder()
                encoder.setComputePipelineState_(pipeline)
                encoder.setBuffer_offset_atIndex_(source, 0, 0)
                encoder.setBuffer_offset_atIndex_(output, 0, 1)
                encoder.setBytes_length_atIndex_(settings, len(settings), 2)
                encoder.dispatchThreads_threadsPerThreadgroup_(
                    Metal.MTLSizeMake(request.width, min(16, request.height-row), 1),
                    Metal.MTLSizeMake(group, 1, 1))
                encoder.endEncoding()
                command.commit()
                while command.status() not in (Metal.MTLCommandBufferStatusCompleted, Metal.MTLCommandBufferStatusError):
                    _checkpoint(request, start)
                    time.sleep(.001)
                if command.status() == Metal.MTLCommandBufferStatusError:
                    raise RenderUnavailable(f'Metal execution failed: {command.error()}')
                gpu_seconds += max(0., command.GPUEndTime()-command.GPUStartTime())
            executed = perf_counter()
            rgba = bytes(output.contents().as_buffer(size))
            _checkpoint(request, start)
            end = perf_counter()
            return RenderResult(request.width, request.height, rgba, 'metal', str(device.name()),
                                {'prepare': prepared-start, 'setup': setup-prepared,
                                 'upload': uploaded-setup, 'execute': executed-uploaded,
                                 'gpu_completed': gpu_seconds, 'readback': end-executed, 'total': end-start})
        finally:
            self._lock.release()
