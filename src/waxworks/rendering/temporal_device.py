"""Device implementations of the arithmetic compiled by TemporalTransform."""

import ctypes as ct
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def session(t, engine):
    import numpy as np

    dtype = "d" if engine == "cuda" else "f"
    a = t.data.astype(dtype, copy=False)
    if not np.isfinite(a).all():
        raise ValueError("Geometry exceeds float32")
    size = t.count * t.width * a.itemsize
    params = len(a) * t.parameters * a.itemsize
    if engine not in ("metal", "cuda"):
        raise ValueError("Unknown temporal engine")
    with (_metal if engine == "metal" else _cuda)(t, a, params, size) as launch:

        def evaluate(pose):
            p = t._pose(pose, dtype)
            if launch is None:
                raise RuntimeError("Closed temporal session")
            out = launch(p)
            if not np.isfinite(out).all():
                raise ValueError("Nonfinite result")
            return out.reshape(*a.shape[:2], t.width)

        try:
            yield evaluate
        finally:
            launch = None


@contextmanager
def _metal(t, a, params, size):
    import Metal as m
    import numpy as np

    d = m.MTLCreateSystemDefaultDevice()
    if d is None:
        raise RuntimeError("Metal unavailable")
    source = (
        """#include <metal_stdlib>
using namespace metal;
kernel void temporal(device const float* a [[buffer(0)]],device const float* p [[buffer(1)]],
 device float* out [[buffer(2)]],uint i [[thread_position_in_grid]]) {
"""
        + t.source("float")
        + "\n}"
    )
    opts = m.MTLCompileOptions.alloc().init()
    opts.setFastMathEnabled_(False)
    lib, err = d.newLibraryWithSource_options_error_(source, opts, None)
    if lib is None:
        raise RuntimeError(str(err))
    pipe, err = d.newComputePipelineStateWithFunction_error_(
        lib.newFunctionWithName_("temporal"), None
    )
    if pipe is None:
        raise RuntimeError(str(err))
    q = d.newCommandQueue()
    buffers = [
        d.newBufferWithLength_options_(n, m.MTLResourceStorageModeShared)
        for n in (a.nbytes, params, size)
    ]
    if q is None or any(b is None for b in buffers):
        raise MemoryError("Metal allocation failed")

    def write(b, x):
        np.frombuffer(b.contents().as_buffer(x.nbytes), dtype="f")[:] = x.ravel()

    write(buffers[0], a)

    def launch(p):
        write(buffers[1], p)
        cmd = q.commandBuffer()
        enc = cmd.computeCommandEncoder()
        enc.setComputePipelineState_(pipe)
        for i, b in enumerate(buffers):
            enc.setBuffer_offset_atIndex_(b, 0, i)
        enc.dispatchThreads_threadsPerThreadgroup_(
            m.MTLSizeMake(t.count, 1, 1),
            m.MTLSizeMake(pipe.threadExecutionWidth(), 1, 1),
        )
        enc.endEncoding()
        cmd.commit()
        cmd.waitUntilCompleted()
        if cmd.error() is not None:
            raise RuntimeError(str(cmd.error()))
        return np.frombuffer(buffers[2].contents().as_buffer(size), dtype="f").copy()

    yield launch


@contextmanager
def _cuda(t, a, params, size):
    import numpy as np

    scalar = "float" if a.itemsize == 4 else "double"
    source = (
        """#include <cuda_runtime.h>
using Scalar = """
        + scalar
        + """;
__global__ void run(const Scalar* a,const Scalar* p,Scalar* out,int n){
 int i=threadIdx.x+blockIdx.x*blockDim.x;
 if(i>=n)return;
"""
        + t.source(scalar)
        + """
}
static Scalar *x,*y,*z;
#define CHECK(f) do{cudaError_t e=(f);if(e!=cudaSuccess)return int(e);}while(0)
extern "C" int init(void* data,int bytes,int params,int size){
 CHECK(cudaMalloc(&x,bytes)); CHECK(cudaMalloc(&y,params)); CHECK(cudaMalloc(&z,size));
 CHECK(cudaMemcpy(x,data,bytes,cudaMemcpyHostToDevice));return 0;
}
extern "C" int apply(void* pose,int params,void* result,int size,int n){
 CHECK(cudaMemcpy(y,pose,params,cudaMemcpyHostToDevice));
 run<<<(n+255)/256,256>>>(x,y,z,n);CHECK(cudaGetLastError());
 CHECK(cudaMemcpy(result,z,size,cudaMemcpyDeviceToHost));return 0;
}
extern "C" void release(){cudaFree(z);cudaFree(y);cudaFree(x);}
"""
    )
    with TemporaryDirectory() as folder:
        src = Path(folder) / "temporal.cu"
        lib = src.with_suffix(".so")
        src.write_text(source)
        subprocess.run(
            [
                "/usr/local/cuda/bin/nvcc",
                "-arch=native",
                "-O3",
                "--fmad=false",
                "--shared",
                "-Xcompiler",
                "-fPIC",
                str(src),
                "-o",
                str(lib),
            ],
            check=True,
            timeout=80,
        )
        dll = ct.CDLL(str(lib))
        ptr, num = ct.c_void_p, ct.c_int
        dll.init.argtypes = [ptr, num, num, num]
        dll.apply.argtypes = [ptr, num, ptr, num, num]
        dll.release.restype = None

        def check(code):
            if code:
                raise RuntimeError(f"Temporal CUDA error {code}")

        def launch(p):
            out = np.empty(size // a.itemsize, a.dtype)
            check(dll.apply(p.ctypes.data, params, out.ctypes.data, size, t.count))
            return out

        try:
            check(dll.init(a.ctypes.data, a.nbytes, params, size))
            yield launch
        finally:
            dll.release()
