"""CPU model of Metal's trace-only command boundary. No shader compilation."""

from struct import iter_unpack, pack_into
from types import SimpleNamespace
from unittest.mock import Mock

from waxworks.di import WaxworksConfig
from waxworks.rendering.metal_motion import MetalMotionProbe


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def _cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def _nearest(path, triangles):
    origin, direction = path[:3], path[3:]
    hit, distance = -1, 1.0
    for i, t in enumerate(triangles):
        a = t[:3]
        e, f = _sub(t[3:6], a), _sub(t[6:], a)
        h = _cross(direction, f)
        det = _dot(e, h)
        if not det:
            continue
        s = _sub(origin, a)
        q = _cross(s, e)
        u, v = _dot(s, h) / det, _dot(direction, q) / det
        depth = _dot(f, q) / det
        if u >= 0 and v >= 0 and u + v <= 1 and 1e-7 <= depth <= distance:
            hit, distance = i, depth
    return hit, distance


class _Buffer(bytearray):
    def contents(self):
        return self

    def as_buffer(self, size):
        assert size == len(self)
        return self


def _command(api):
    cmd = Mock()
    encoder = cmd.accelerationStructureCommandEncoder.return_value
    compute = cmd.computeCommandEncoder.return_value

    def commit():
        if not cmd.accelerationStructureCommandEncoder.called:
            dest = api.previous
            assert dest is not None
        else:
            encoder.endEncoding.assert_called_once()
            compute.endEncoding.assert_called_once()
            build = encoder.buildAccelerationStructure_descriptor_scratchBuffer_scratchBufferOffset_
            refit = encoder.refitAccelerationStructure_descriptor_destination_scratchBuffer_scratchBufferOffset_
            assert build.call_count + refit.call_count == 1
            if refit.called:
                old, desc, dest, scratch, offset = refit.call_args.args
                assert old is api.previous and old is not dest and len(scratch) == 16
            else:
                dest, desc, scratch, offset = build.call_args.args
                assert len(scratch) == 32
            assert offset == 0
            (geo,) = desc.setGeometryDescriptors_.call_args.args[0]
            geo.setVertexStride_.assert_called_once_with(12)
            vertices = geo.setVertexBuffer_.call_args.args[0]
            dest.faces = list(iter_unpack("<9f", vertices))
            geo.setTriangleCount_.assert_called_once_with(len(dest.faces))
        compute.setAccelerationStructure_atBufferIndex_.assert_called_once_with(dest, 2)
        compute.setComputePipelineState_.assert_called_once_with(api.trace_pipeline)
        buffers = {
            (slot, start): buf
            for (
                buf,
                start,
                slot,
            ), _ in compute.setBuffer_offset_atIndex_.call_args_list
        }
        paths = list(iter_unpack("<6f", buffers[0, 0]))
        compute.dispatchThreads_threadsPerThreadgroup_.assert_called_once_with(
            (len(paths), 1, 1), (32, 1, 1)
        )
        if api.fail_next:
            api.fail_next = False
            cmd.status.return_value = api.MTLCommandBufferStatusError
            cmd.error.return_value = "submission failed"
            return
        for i, path in enumerate(paths):
            pack_into("<2f", buffers[1, 0], 8 * i, *_nearest(path, dest.faces))
        api.previous = dest
        cmd.status.return_value = api.MTLCommandBufferStatusCompleted

    cmd.commit.side_effect = commit
    cmd.GPUStartTime.return_value = cmd.GPUEndTime.return_value = 0.0
    return cmd


def _simulation():
    api = Mock(fail_next=False, previous=None)
    device = api.MTLCreateSystemDefaultDevice.return_value
    device.supportsRaytracing.return_value = True
    device.newCommandQueue.return_value.commandBuffer.side_effect = lambda: _command(
        api
    )
    library = Mock()
    library.newFunctionWithName_.side_effect = lambda name: name
    device.newLibraryWithSource_options_error_.return_value = library, None
    api.trace_pipeline.threadExecutionWidth.return_value = 32
    device.newComputePipelineStateWithFunction_error_.side_effect = lambda name, _: (
        api.trace_pipeline if name == "trace_pose" else Mock(),
        None,
    )
    api.MTLSizeMake.side_effect = lambda *dims: dims
    api.MTLAccelerationStructureTriangleGeometryDescriptor.descriptor.side_effect = Mock
    api.MTLPrimitiveAccelerationStructureDescriptor.descriptor.side_effect = Mock
    device.newBufferWithBytes_length_options_.side_effect = lambda data, n, _: bytes(
        data[:n]
    )
    device.newBufferWithLength_options_.side_effect = lambda n, _: _Buffer(n)
    device.newAccelerationStructureWithSize_.side_effect = lambda _: SimpleNamespace()
    device.accelerationStructureSizesWithDescriptor_.return_value = SimpleNamespace(
        accelerationStructureSize=64,
        buildScratchBufferSize=32,
        refitScratchBufferSize=16,
    )
    return api


class SimulationConfig(WaxworksConfig):
    def configure(self):
        super().configure()
        self.register_instance(
            MetalMotionProbe, MetalMotionProbe(_metal_api=_simulation())
        )
