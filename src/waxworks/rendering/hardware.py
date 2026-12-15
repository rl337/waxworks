"""Resolve silicon from the executing device, independently of the API.

Names are exact after whitespace and case normalisation. A remote hostname,
a CUDA compute capability or the presence of the OptiX loader is insufficient
evidence. Ambiguous inventories retain the portable backend. Only measured
workloads may opt into more aggressive plans within a device family.
"""

from dataclasses import dataclass


def profile(api: str, device: str) -> str:
    """Identify the hardware policy while retaining the actual execution API.

    >>> from waxworks.rendering.hardware import profile
    >>> profile("cuda", "NVIDIA GB10"), profile("cuda", "NVIDIA RTX 4090")
    ('gb10', 'cuda')
    >>> profile("metal", "Apple M5 Max"), profile("webgl", "Apple M5 Max")
    ('m5', 'webgl')
    """
    name = " ".join(device.removeprefix("NVIDIA inventory only: ").split()).casefold()
    if api == "metal" and name in {"apple m5", "apple m5 pro", "apple m5 max"}:
        return "m5"
    if api in ("cuda", "optix") and name in {"nvidia gb10", "gb10"}:
        return "gb10"
    return str(api)


@dataclass(frozen=True)
class WebGLPolicy:
    """Keep immutable mesh data on the GPU and stream transparent face order.

    WebGL 1 guarantees unsigned-short indices. Use larger indices only with
    OES_element_index_uint. Sorting remains per view. A corner owns its UV,
    so indexing by geometric vertex would corrupt label seams.
    """

    indexed_transparency: bool = True


@dataclass(frozen=True)
class OpenGLPolicy:
    """Independent desktop GL readback budget, measured in output rows.

    Each strip completes before cancellation is checked. The shader keeps
    the same top-down pixel coordinates and material model across strips.
    """

    rows: int = 16
