"""Run Reed Bed's existing density and illumination integrators on CUDA."""

import struct
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event

import numpy as np

from waxworks.rendering.cuda_session import CudaSession
from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.nvidia import JobTransport, _archive, _verified
from waxworks.rendering.nvidia_optimization import NvidiaPolicies


@dataclass
class Budget:
    max_seconds: float = 150.0
    max_output_bytes: int = 104_000_000
    cancellation: Event = field(default_factory=Event)


class StormCuda:
    hdr_sky = False
    uhd = False
    output_size = (3840, 2160)
    session_size = 2
    stream = None

    def __init__(
        self,
        graph,
        host,
        morning=False,
        mist=False,
        air_study=False,
        *,
        local_cuda=False,
    ):
        self.air_study = air_study
        self.mist = mist or morning or air_study
        self.morning = morning
        if local_cuda and host:
            raise ValueError("Local CUDA cannot use SSH")
        if not host and not local_cuda:
            raise ValueError("Configure the private project's SparkStation target")
        self.policy = Selection(Backend.CUDA, target=NvidiaTarget(host))
        self.session = graph.inject(CudaSession)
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
        if self.session_size not in (2, 4, 6, 8):
            raise ValueError("Invalid storm session size")
        if t in self.records:
            raise ValueError("Duplicate shutter time in session")
        if len(self.records) >= (self.session_size if self.uhd else 12):
            raise ValueError("Storm session full")
        record = struct.pack("<fii", t, samples, int(source is not None)) + bytes(block)
        if source is not None:
            record += bytes(source).ljust(144, b"\0")
        self.records[t] = record + grid.tobytes()

    def submit(self):
        begin = time.perf_counter()
        root = Path(__file__).parent
        keys = list(self.records)
        records = list(self.records.values())
        self.records.clear()
        width, height = self.output_size
        if self.uhd and self.output_size not in (
            (856, 480),
            (1920, 1080),
            (3840, 2160),
        ):
            raise ValueError("Unsupported storm resolution")
        entries = {
            "storm_air.cuh": (root / "storm_air.cuh").read_bytes(),
            "inspection_host.cu": (
                f"#define UHD 1\n#define WW_SKY_WIDTH {width}\n#define WW_SKY_HEIGHT {height}\n".encode()
                if self.uhd
                else b""
            )
            + (b"#define WW_HDR_SKY 1\n" if self.hdr_sky else b"")
            + (b"#define AIR_STUDY 1\n" if self.air_study else b"")
            + (b"#define MIST 1\n" if self.mist else b"")
            + (b"#define MORNING 1\n" if self.morning else b"")
            + (root / "storm_cuda.cu").read_bytes(),
            "storm_volume.c": (root / "storm_volume.c").read_bytes(),
        }
        budget = Budget()
        if self.hdr_sky:
            if not self.uhd or self.stream is None or self.morning or not self.mist:
                raise ValueError("Float sky requires a local resident production session")
            # Local child pipe only. The SSH inspection limit is unchanged.
            budget.max_output_bytes = 4096 + len(keys)*frame_bytes(False,True,True,self.output_size,True)
        elif self.uhd:
            budget.max_output_bytes = self.session.reply_budget(
                len(keys), frame_bytes(self.morning, self.mist, True, self.output_size)
            )
        if self.stream is not None:
            if self.policy.target.host or not self.uhd or not self.mist or self.morning:
                raise ValueError(
                    "Resident worker requires local production volume settings"
                )
            compiled, device, data = self.stream.submit(
                entries,
                self.policies.defines(self.policy.backend, False),
                self.shared,
                records,
                budget.max_output_bytes,
            )
            transferred = (
                sum(map(len, records))
                + 4
                + (len(self.shared) if self.stream.groups == 1 else 0)
            )
        else:
            entries["scene"] = (
                struct.pack("<i", len(keys)) + self.shared + b"".join(records)
            )
            job = _archive(entries, self.policy, None, self.policies)
            data = _verified(
                self.transport.run(self.policy.target.host, job, budget, begin)
            )
            compile_ns, device, data = data.split(b"\n", 2)
            device = device.decode()
            compiled = int(compile_ns) * 1e-9
            transferred = len(job)
        duration = time.perf_counter() - begin
        common = dict(
            device=device,
            compile_seconds=compiled,
            transfer_bytes=transferred,
            resident=self.stream is not None,
            job_seconds=duration,
            batch_size=len(keys),
        )
        if self.stream is not None:
            common["binary_cache"] = getattr(self.stream, "cache_status", "disabled")
            if self.stream.groups == 1:
                common["build_inputs"] = getattr(self.stream, "cache_trace", {})
        print(common, flush=True)
        self.results = decode(
            data, keys, common, self.morning, self.mist, self.uhd, self.output_size, self.hdr_sky
        )

    def __call__(self, grid, lut, block, source, t, samples, coverage, *outputs):
        self.stats, raw = self.results[t]
        if self.hdr_sky:
            count=outputs[0].size
            self.sky_key=np.frombuffer(raw,dtype="<f2",count=count).reshape(outputs[0].shape).astype("f")
            raw=raw[2*count:]
            outputs=outputs[1:]
        for x in outputs:
            x[:] = np.frombuffer(raw, dtype="uint8", count=x.size).reshape(x.shape)
            raw = raw[x.nbytes :]


FRAME_BYTES = 576 * 324 * 3 + 144 * 81 * 4


def frame_bytes(morning, mist, uhd, output_size=(3840, 2160), hdr_sky=False):
    """Planar RGB, quarter-scale lighting, optional bow and half-scale air."""
    pixels = output_size[0] * output_size[1] if uhd else 576 * 324
    return pixels * (6 if hdr_sky else 3) + pixels // 4 + pixels * (int(mist) + 3 * int(morning))


def decode(
    data, keys, common, morning=False, mist=False, uhd=False, output_size=(3840, 2160), hdr_sky=False
):
    size = frame_bytes(morning, mist, uhd, output_size, hdr_sky)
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
