"""Native NVIDIA policy bindings shared by inspection and optical jobs.

Keep compiler optimisation and float semantics fixed. CUDA launches explicit
blocks, while OptiX owns scheduling and accepts acceleration structure hints.
The same verified-hit and replay checks apply to general and GB10 jobs.
"""


class CudaPolicy:
    """Keep the reference launch of four warps per block on unprofiled GPUs."""

    def block_size(self, optical: bool) -> int:
        """Select threads per block independently for each kernel."""
        return 128


class OptixPolicy:
    """Prefer traversal speed for the static geometry uploaded once per batch."""

    def fast_trace(self, optical: bool) -> bool:
        """Allow controlled build-versus-trace comparisons with the same rays."""
        return True


class NvidiaPolicies:
    """Select an optical API and supply validated kernel-specific compile inputs."""

    def __init__(self, cuda: CudaPolicy, optix: OptixPolicy):
        self.cuda, self.optix = cuda, optix

    def defines(self, api: str, optical: bool) -> bytes:
        """Generate only bounded compile constants, covered by the job digest."""
        if api == "cuda":
            size = self.cuda.block_size(optical)
            if type(size) is not int or size not in (32, 64, 128, 256, 512, 1024):
                raise ValueError("Invalid CUDA block size")
            return f"#define WW_BLOCK_SIZE {size}\n".encode()
        if api == "optix":
            flag = "FAST_TRACE" if self.optix.fast_trace(optical) else "FAST_BUILD"
            return f"#define WW_GAS_HINT OPTIX_BUILD_FLAG_PREFER_{flag}\n".encode()
        raise ValueError("Expected CUDA or OptiX")
