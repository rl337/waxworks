"""Run Reed Bed's existing density and illumination integrators on CUDA."""

import struct
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event

import numpy as np

from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.nvidia import JobTransport, _archive, _verified
from waxworks.rendering.nvidia_optimization import NvidiaPolicies


@dataclass
class Budget:
    max_seconds: float = 150.0
    cancellation: Event = field(default_factory=Event)


class StormCuda:
    def __init__(self, graph, host):
        if not host:
            raise ValueError("Configure the private project's SparkStation target")
        self.policy = Selection(Backend.CUDA, target=NvidiaTarget(host))
        self.policies = graph.inject(NvidiaPolicies)
        self.transport = graph.inject(JobTransport)
        self.stats = {}

    def __call__(self, grid, lut, block, source, t, samples, coverage, *outputs):
        begin = time.perf_counter()
        root = Path(__file__).parent
        scene = struct.pack("<fii", t, samples, int(source is not None)) + bytes(block)
        if source is not None:
            scene += bytes(source).ljust(144, b"\0")
        scene += lut.tobytes() + grid.tobytes() + coverage.tobytes()
        entries = {
            "scene": scene,
            "inspection_host.cu": (root / "storm_cuda.cu").read_bytes(),
            "storm_volume.c": (root / "storm_volume.c").read_bytes(),
        }
        job = _archive(entries, self.policy, None, self.policies)
        data = _verified(
            self.transport.run(self.policy.target.host, job, Budget(), begin)
        )
        compile_ns, device, *times, raw = data.split(b"\n", 7)
        if len(times) != 5 or len(raw) != sum(x.nbytes for x in outputs):
            raise ValueError("Invalid storm output")
        self.stats = dict(
            device=device.decode(),
            compile_seconds=int(compile_ns) * 1e-9,
            kernel_ms=list(map(float, times)),
            transfer_bytes=len(job),
            job_seconds=time.perf_counter() - begin,
        )
        print(self.stats, flush=True)
        for x in outputs:
            x[:] = np.frombuffer(raw, dtype="uint8", count=x.size).reshape(x.shape)
            raw = raw[x.nbytes :]
