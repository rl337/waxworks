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
    uhd = False

    def __init__(self, graph, host, morning=False, mist=False, air_study=False):
        self.air_study = air_study
        self.mist = mist or morning or air_study
        self.morning = morning
        if not host:
            raise ValueError("Configure the private project's SparkStation target")
        self.policy = Selection(Backend.CUDA, target=NvidiaTarget(host))
        self.policies = graph.inject(NvidiaPolicies)
        self.transport = graph.inject(JobTransport)
        self.stats = {}
        self.records = {}
        self.shared = None
        self.results = {}

    def capture(self, grid, lut, block, source, t, samples, coverage, *outputs):
        if self.shared is None:
            self.shared = (
                lut.tobytes()
                + coverage.tobytes()
                + (bow_table().tobytes() if self.morning else b"")
            )
        if len(self.records) >= (2 if self.uhd else 12):
            raise ValueError("At most twelve storm frames")
        record = struct.pack("<fii", t, samples, int(source is not None)) + bytes(block)
        if source is not None:
            record += bytes(source).ljust(144, b"\0")
        self.records[t] = record + grid.tobytes()

    def submit(self):
        begin = time.perf_counter()
        root = Path(__file__).parent
        scene = (
            struct.pack("<i", len(self.records))
            + self.shared
            + b"".join(self.records.values())
        )
        keys = list(self.records)
        self.records.clear()
        entries = {
            "scene": scene,
            "storm_air.cuh": (root / "storm_air.cuh").read_bytes(),
            "inspection_host.cu": (b"#define UHD 1\n" if self.uhd else b"")
            + (b"#define AIR_STUDY 1\n" if self.air_study else b"")
            + (b"#define MIST 1\n" if self.mist else b"")
            + (b"#define MORNING 1\n" if self.morning else b"")
            + (root / "storm_cuda.cu").read_bytes(),
            "storm_volume.c": (root / "storm_volume.c").read_bytes(),
        }
        job = _archive(entries, self.policy, None, self.policies)
        data = _verified(
            self.transport.run(self.policy.target.host, job, Budget(), begin)
        )
        compile_ns, device, data = data.split(b"\n", 2)
        duration = time.perf_counter() - begin
        common = dict(
            device=device.decode(),
            compile_seconds=int(compile_ns) * 1e-9,
            transfer_bytes=len(job),
            job_seconds=duration,
            batch_size=len(keys),
        )
        print(common, flush=True)
        self.results = decode(data, keys, common, self.morning, self.mist, self.uhd)

    def __call__(self, grid, lut, block, source, t, samples, coverage, *outputs):
        self.stats, raw = self.results[t]
        for x in outputs:
            x[:] = np.frombuffer(raw, dtype="uint8", count=x.size).reshape(x.shape)
            raw = raw[x.nbytes :]


FRAME_BYTES = 576 * 324 * 3 + 144 * 81 * 4


def decode(data, keys, common, morning=False, mist=False, uhd=False):
    size = (
        FRAME_BYTES + (288 * 162 * 4 if mist else 0) + (576 * 324 * 3 if morning else 0)
    )
    if uhd:
        size = 3840 * 2160 * 17 // 4
    passes = 1 if uhd else 5
    results = {}
    for key in keys:
        *times, data = data.split(b"\n", passes)
        times = list(map(float, times))
        if (
            len(times) != passes
            or not all(np.isfinite(t) and t >= 0 for t in times)
            or len(data) < size
        ):
            raise ValueError("Invalid storm output")
        results[key] = (dict(common, kernel_ms=times), data[:size])
        data = data[size:]
    if data:
        raise ValueError("Trailing storm output")
    return results


def bow_table():
    """One internal reflection in spherical drops. Bin emergent flux per solid angle."""
    # b squared samples equal areas of the illuminated disc.
    b = np.sqrt((np.arange(65536) + 0.5) / 65536)
    angles = np.arange(0, 50, 0.025) + 0.0125
    # Smooth over the apparent solar disc and the board pixel footprint.
    x = np.arange(-38, 39) * 0.025
    kernel = np.exp(-0.5 * (x / 0.18) ** 2)
    kernel /= kernel.sum()
    channels = []
    for n in (1.331, 1.335, 1.341):
        i = np.arcsin(b)
        r = np.arcsin(b / n)
        rs = (np.sin(i - r) / np.sin(i + r)) ** 2
        rp = (np.tan(i - r) / np.tan(i + r)) ** 2
        weight = 0.5 * (rs * (1 - rs) ** 2 + rp * (1 - rp) ** 2)
        hist = np.histogram(
            np.degrees(4 * r - 2 * i), bins=2000, range=(0, 50), weights=weight
        )[0]
        channels.append(np.convolve(hist, kernel, "same") / np.sin(np.radians(angles)))
    table = np.stack(channels, axis=1)
    return (table / table[angles > 35].max()).astype("<f4")
