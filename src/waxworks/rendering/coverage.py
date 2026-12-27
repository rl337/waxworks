"""Experimental CUDA raster for ordered projected triangles and dense coat samples."""

import ctypes as ct
import math
import struct
from dataclasses import dataclass, field
from importlib.resources import files
from threading import Event
from time import perf_counter

from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.nvidia import JobTransport, _archive, _verified
from waxworks.rendering.nvidia_optimization import NvidiaPolicies


@dataclass
class CoverageBudget:
    """Limit a single verified tile submission, including transfer and compilation."""

    max_seconds: float = 150
    max_output_bytes: int = 269_000_000
    cancellation: Event = field(default_factory=Event)


class CudaCoverage:
    """Submit only touched tiles. Preserve sort order, linear colour and depth.

    Grid zero means ordinary opaque triangles. Grid four means sixteen
    strand samples per pixel. Neither path changes scene sampling. The
    caller owns the native projection and binning pass. Never return a
    partially decoded image. A new job recompiles the shader, so compare
    elapsed time including packing and readback before selecting this path.
    """

    def __init__(self, transport: JobTransport, policies: NvidiaPolicies):
        self.transport = transport
        self.policies = policies

    def execute(self, host, data, count, budget):
        import numpy as np

        start = perf_counter()
        policy = Selection(Backend.CUDA, target=NvidiaTarget(host))
        source = files("waxworks.rendering").joinpath("coverage.cu").read_bytes()
        payload = _archive(
            {"inspection_host.cu": source, "scene": data},
            policy,
            None,
            self.policies,
            compresslevel=1,
        )
        raw = _verified(self.transport.run(host, payload, budget, start))
        compile_ns, device, ms, pixels = raw.split(b"\n", 3)
        seconds = float(ms) / 1000
        if (
            len(pixels) != count * 4096
            or not math.isfinite(seconds)
            or seconds < 0
            or int(compile_ns) < 0
            or not device
        ):
            raise ValueError("Invalid CUDA tile reply")
        result = np.frombuffer(pixels, "<f4").reshape(count, 16, 16, 4)
        if not np.isfinite(result).all():
            raise ValueError("Nonfinite CUDA tile")
        print(
            "Coverage",
            device.decode(),
            count,
            len(payload),
            "GPU",
            seconds,
            "total",
            perf_counter() - start,
            flush=True,
        )
        return result

    def draw(self, host, native, view, points, colors, normals=None, trans=0):
        """Use a synchronous native callback. Borrowed buffers expire on return."""
        import numpy as np

        if (
            view.w % 16
            or view.h % 16
            or not (0 < view.w <= 16384 and 0 < view.h <= 16384)
        ):
            raise ValueError("Expected whole 16-pixel tiles")
        xyz = np.ascontiguousarray(points, dtype="f").reshape(-1, 3, 3)
        rgb = np.ascontiguousarray(np.broadcast_to(colors, (len(xyz), 3)), "f")
        if not 0 < len(xyz) <= 4_000_000:
            raise ValueError("Triangle budget exceeded")
        if normals is not None:
            normals = np.ascontiguousarray(normals, "f")
            if normals.shape != rgb.shape:
                raise ValueError("Invalid normals")
        ptr = ct.c_void_p
        callback = ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_int, ptr, ptr, ptr)
        errors = []

        def submit(n, tiles, faces, offsets, ids):
            try:
                starts = np.ctypeslib.as_array(
                    (ct.c_size_t * (tiles + 1)).from_address(offsets)
                )
                active = np.flatnonzero(np.diff(starts))
                count = len(active)
                if not 0 < count <= 65536:
                    raise ValueError("Tile reply exceeds bounded session")
                y, x = np.divmod(active, view.w // 16)
                cells = np.column_stack(
                    (x * 16, y * 16, starts[active], starts[active + 1])
                ).astype("<i4")

                def surface(address, channels):
                    buf = (ct.c_float * (view.h * view.w * channels)).from_address(
                        address
                    )
                    return (
                        np.ctypeslib.as_array(buf)
                        .reshape(view.h // 16, 16, view.w // 16, 16, channels)
                        .transpose(0, 2, 1, 3, 4)
                    )

                color, depth = surface(view.rgb, 3), surface(view.depth, 1)
                pixels = np.concatenate([color[y, x], depth[y, x]], axis=-1)
                links = int(starts[-1])
                packet = b"".join(
                    (
                        struct.pack(
                            "<4i", n, count, links, 4 if normals is not None else 0
                        ),
                        ct.string_at(faces, n * 64),
                        cells.tobytes(),
                        ct.string_at(ids, links * 4),
                        pixels.tobytes(),
                    )
                )
                result = self.execute(host, packet, count, CoverageBudget())
                color[y, x], depth[y, x] = result[..., :3], result[..., 3:]
                return count * 256
            except BaseException as exc:
                errors.append(exc)
                return -1

        fn = native.tile_pass
        fn.argtypes = [ptr, ct.c_int, ptr, ptr, ptr, ct.c_int, ct.c_float, callback]
        fn.restype = ct.c_int
        touched = fn(
            ct.byref(view),
            len(xyz),
            xyz.ctypes.data,
            rgb.ctypes.data,
            normals.ctypes.data if normals is not None else None,
            4 if normals is not None else 1,
            trans,
            callback(submit),
        )
        if errors:
            raise errors[0]
        if touched < 0:
            raise MemoryError("Tile binning failed")
        return touched
