"""Bounded, opt-in geometry residency for native raster parity trials."""

import struct
from importlib.resources import files
from time import perf_counter

from waxworks.rendering.coverage import CoverageBudget
from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.nvidia import JobTransport, _archive, _verified
from waxworks.rendering.nvidia_optimization import NvidiaPolicies


class ResidentGeometry:
    """Keep double precision source positions on device across two to eight poses.

    Each part takes a pivot, local rotation, scale, world rotation, translation
    and wind height. Positive height selects quadratic wind bending instead of
    articulation. Matrices multiply row vectors. Return float32 camera inputs
    in sample and part order for comparison with the native rasteriser.

    Reed Bed's two bee poses used 2,496 bytes of parameters. Returning
    87.44 MB of positions for native coverage made the job take 14.88 s
    despite 1.87 ms of device time. Keep this diagnostic opt-in. A future
    throughput test should consume these positions directly on device.
    """

    def __init__(self, transport: JobTransport, policies: NvidiaPolicies):
        self.transport = transport
        self.policies = policies

    def transform(self, host, parts, poses):
        import numpy as np

        start = perf_counter()
        if not 1 <= len(parts) <= 512 or not 2 <= len(poses) <= 8:
            raise ValueError("Invalid resident schedule")
        params = np.asarray(poses, dtype="<f8")
        if (
            params.shape != (len(poses), len(parts), 26)
            or not np.isfinite(params).all()
            or (params[:, :, 25] < 0).any()
        ):
            raise ValueError("Invalid poses")
        arrays = [np.asarray(p).reshape(-1, 3) for p in parts]
        n = sum(map(len, arrays))
        if n * len(poses) > 22000000 or not all(map(len, arrays)):
            raise ValueError("Invalid geometry size")
        xyz = np.concatenate(arrays, dtype="<f8")
        if not np.isfinite(xyz).all():
            raise ValueError("Invalid positions")
        data = b"".join(
            [
                struct.pack("<3i", n, len(parts), len(poses)),
                xyz.tobytes(),
                np.asarray(list(map(len, arrays)), dtype="<i4").tobytes(),
                params.tobytes(),
            ]
        )
        source = files("waxworks.rendering").joinpath("resident.cu").read_bytes()
        policy = Selection(Backend.CUDA, target=NvidiaTarget(host))
        payload = _archive(
            {"inspection_host.cu": source, "scene": data},
            policy,
            None,
            self.policies,
            compresslevel=1,
        )
        expected = n * len(poses) * 12
        reply = _verified(
            self.transport.run(
                host, payload, CoverageBudget(max_output_bytes=expected + 4096), start
            )
        )
        compile_ns, device, ms, raw = reply.split(b"\n", 3)
        if (
            len(raw) != expected
            or not device
            or int(compile_ns) < 0
            or not 0 <= float(ms) < float("inf")
        ):
            raise ValueError("Invalid resident reply")
        out = np.frombuffer(raw, "<f4").reshape(len(poses), n, 3)
        if not np.isfinite(out).all():
            raise ValueError("Invalid transformed coordinates")
        print(
            "Resident",
            device.decode(),
            n,
            "vertices",
            len(poses),
            "samples",
            len(payload),
            "up",
            expected,
            "down",
            params.nbytes,
            "pose bytes",
            float(ms),
            "ms GPU",
            perf_counter() - start,
            "wall",
            flush=True,
        )
        return out
