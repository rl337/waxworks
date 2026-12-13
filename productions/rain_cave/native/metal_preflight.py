"""Probe native Metal independently of any browser and verify GPU readback.

Run from a normal macOS Terminal using the Waxworks virtualenv. Saves a JSON
report and exits nonzero if device access, compilation, dispatch or readback fails.
This is a runtime probe, not the production scene renderer. No CPU fallback.
"""
from pathlib import Path
import argparse
import json
import platform
import struct
import subprocess
import time

KERNEL = '''#include <metal_stdlib>
using namespace metal;
kernel void probe(device float *out [[buffer(0)]], uint i [[thread_position_in_grid]]) {
    out[i] = float(i) * 0.25f + 1.0f;
}
'''

def probe(timeout: float = 20.0) -> dict:
    report = {'platform': platform.platform(), 'status': 'failed', 'stage': 'import',
              'production_renderer_ready': False, 'fallback': None}
    start = time.perf_counter()
    try:
        import Metal
        report['stage'] = 'device'
        device = Metal.MTLCreateSystemDefaultDevice()
        if device is None:
            raise RuntimeError('No Metal device accessible to this process. Run this command from a normal macOS Terminal to test outside the agent sandbox.')
        report['device'] = str(device.name())
        report['stage'] = 'runtime_compile'
        options = Metal.MTLCompileOptions.alloc().init()
        options.setFastMathEnabled_(False)
        library, error = device.newLibraryWithSource_options_error_(KERNEL, options, None)
        if library is None:
            raise RuntimeError(str(error))
        pipeline, error = device.newComputePipelineStateWithFunction_error_(library.newFunctionWithName_('probe'), None)
        if pipeline is None:
            raise RuntimeError(str(error))
        report['stage'] = 'dispatch'
        queue = device.newCommandQueue()
        buffer = device.newBufferWithLength_options_(64, Metal.MTLResourceStorageModeShared)
        if queue is None or buffer is None:
            raise RuntimeError('Metal queue or buffer allocation failed')
        command = queue.commandBuffer()
        encoder = command.computeCommandEncoder()
        encoder.setComputePipelineState_(pipeline)
        encoder.setBuffer_offset_atIndex_(buffer, 0, 0)
        encoder.dispatchThreads_threadsPerThreadgroup_(Metal.MTLSizeMake(16, 1, 1), Metal.MTLSizeMake(16, 1, 1))
        encoder.endEncoding()
        command.commit()
        deadline = time.perf_counter() + timeout
        while command.status() not in (Metal.MTLCommandBufferStatusCompleted, Metal.MTLCommandBufferStatusError):
            if time.perf_counter() > deadline:
                raise TimeoutError('Metal probe exceeded GPU completion deadline')
            time.sleep(.005)
        if command.status() == Metal.MTLCommandBufferStatusError:
            raise RuntimeError(str(command.error()))
        report['stage'] = 'readback'
        actual = struct.unpack('<16f', bytes(buffer.contents().as_buffer(64)))
        expected = tuple(i * .25 + 1 for i in range(16))
        if actual != expected:
            raise RuntimeError(f'GPU readback mismatch: {actual}')
        report.update(status='passed', stage='complete', gpu_seconds=max(0., command.GPUEndTime()-command.GPUStartTime()), verified_values=list(actual))
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    report['elapsed_seconds'] = time.perf_counter()-start
    # Offline compiler is separate from runtime compilation; runtime may work without it.
    try:
        compiler = subprocess.run(['xcrun', 'metal', '--version'], capture_output=True, text=True, timeout=15)
        report['offline_compiler'] = {'available': compiler.returncode == 0, 'detail': (compiler.stdout+compiler.stderr).strip()}
    except Exception as exc:
        report['offline_compiler'] = {'available': False, 'detail': str(exc)}
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path('build/renders/metal-preflight.json'))
    args = parser.parse_args()
    result = probe()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] == 'passed' else 1)
