"""Bounded, verified multi-frame optical execution using a shared GPU scene."""

from __future__ import annotations

import hashlib
import io
import math
import struct
from dataclasses import dataclass, field, replace
from importlib.resources import files
from threading import Event
from time import perf_counter

from waxworks.rendering.backends import BackendChain
from waxworks.rendering.devices import Backend, Discovery, Selection
from waxworks.rendering.nvidia import JobTransport, _archive, _verified
from waxworks.rendering.nvidia_optimization import NvidiaPolicies
from waxworks.rendering.render_contract import RenderUnavailable, _checkpoint

_SOURCES = ("optical_host.cu", "optical_path.cuh", "verified_hit.cuh")
_CAMERA_BYTES = 128 * 19 * 4


@dataclass(frozen=True)
class OpticalBatch:
    """One static Riverbed export and one to twelve ordered shutter poses.

    Scene bytes contain two little-endian counts, 90 label float4 records,
    a 3584 by 768 RGB atlas, 28 floats per optical triangle and 12 per
    background triangle. Each (frame ID, bytes) pose contains 128 records
    of 19 float32 values in metres, lens mm and pixel jitter. Width is a
    multiple of 16 up to 3840. The output is 16:9. Invalid shapes, bounds
    or cameras raise ValueError before launch. The deadline is in seconds.
    """

    scene: bytes = field(repr=False)
    poses: tuple[tuple[int, bytes], ...] = field(repr=False)
    width: int
    max_seconds: float = 180.0
    cancellation: Event = field(default_factory=Event, compare=False, repr=False)

    def __post_init__(self):
        if (
            type(self.width) is not int
            or not 32 <= self.width <= 3840
            or self.width % 16
        ):
            raise ValueError("Invalid optical width")
        if (
            not 0 < self.max_seconds <= 300
            or not 1 <= len(self.poses) <= 12
            or len(self.poses) * self.width * self.width * 9 // 16 > 34_000_000
        ):
            raise ValueError("Optical batch exceeds time or pixel budget")
        if not isinstance(self.scene, bytes) or len(self.scene) < 8:
            raise ValueError("Missing packed scene")
        a, b = struct.unpack_from("<II", self.scene)
        if (
            not 1 <= a <= 1_000_000
            or b > 1_500_000
            or len(self.scene) != 8 + 90 * 16 + 768 * 3584 * 3 + 112 * a + 48 * b
        ):
            raise ValueError("Unexpected optical scene size")
        previous = -1
        for frame, camera in self.poses:
            if (
                type(frame) is not int
                or frame <= previous
                or not isinstance(camera, bytes)
                or len(camera) != _CAMERA_BYTES
            ):
                raise ValueError("Expected ordered frame IDs and 128 camera samples")
            for row in struct.iter_unpack("<19f", camera):
                if not all(map(math.isfinite, row)) or min(row[15:17]) <= 0:
                    raise ValueError("Invalid camera sample")
            previous = frame

    def identity(self, policy: Selection) -> dict:
        """Return checkpoint inputs including geometry, samples and device sources."""
        if policy.backend == Backend.AUTO:
            raise ValueError("Resolve the optical backend before checkpointing")
        root = files("waxworks.rendering")

        def digest(data):
            return hashlib.sha256(data).hexdigest()

        names = (
            *_SOURCES,
            "optix_setup.cuh",
            "optical_ray.cu",
            "nvidia.py",
            "nvidia_optimization.py",
            "hardware.py",
            "backends.py",
            "optical_batch.py",
        )
        return dict(
            backend=policy.backend.value,
            width=self.width,
            scene=digest(self.scene),
            poses=[(i, digest(c)) for i, c in self.poses],
            sources={name: digest(root.joinpath(name).read_bytes()) for name in names},
        )


@dataclass(frozen=True)
class OpticalFrame:
    """Top-down RGB8 result with per-frame seconds and ray-level replay counts."""

    frame: int
    rgb: bytes = field(repr=False)
    trace: float
    readback: float
    tone: float
    replays: int
    changed_hits: int


@dataclass(frozen=True)
class OpticalDelivery:
    """Verified frames with device identity and batch timing in seconds."""

    backend: Backend
    device: str
    executor: str
    frames: tuple[OpticalFrame, ...]
    timings: dict[str, float]


def _decode_batch(output, batch, policy):
    stream = io.BytesIO(_verified(output))

    def line():
        record = stream.readline(256)
        if not record.endswith(b"\n"):
            raise ValueError("Truncated record")
        return record[:-1].decode()

    def seconds(value):
        result = float(value)
        if not math.isfinite(result) or result < 0:
            raise ValueError("Invalid device timing")
        return result

    try:
        compile_time = seconds(line()) / 1e9
        device = line()
        setup, upload = map(seconds, line().split())
        size = batch.width * batch.width * 9 // 16 * 3
        frames = []
        for frame, _ in batch.poses:
            trace, copy, tone, replays, changed = line().split()
            pixels = stream.read(size)
            if (
                len(pixels) != size
                or not 0 <= int(changed) <= int(replays) <= size // 3 * 128 * 24
            ):
                raise ValueError("Invalid pixels or replay statistics")
            frames.append(
                OpticalFrame(
                    frame,
                    pixels,
                    seconds(trace),
                    seconds(copy),
                    seconds(tone),
                    int(replays),
                    int(changed),
                )
            )
        if stream.read(1) or not device:
            raise ValueError("Invalid batch boundary")
    except (ValueError, OverflowError) as exc:
        raise RenderUnavailable("Malformed optical batch") from exc
    host = policy.target.host
    return OpticalDelivery(
        policy.backend,
        device,
        "ssh:" + host if host else "local",
        tuple(frames),
        dict(compile=compile_time, setup=setup, upload=upload),
    )


class OpticalExecution:
    """Send one compiled, bounded multi-frame job using the injected transport."""

    def __init__(
        self,
        transport: JobTransport,
        policies: NvidiaPolicies,
        discovery: Discovery,
        chain: BackendChain,
    ):
        self.chain = chain
        self.policies, self.discovery = policies, discovery
        self.transport = transport

    def select(self, policy: Selection) -> Selection:
        """Resolve the concrete API before recording a sequence checkpoint.

        Automatic selection is local. Explicit SSH jobs keep their requested
        API and do not inspect the host running Python. A missing SDK or
        loader permits GB10 to inherit CUDA. A corrupt archive still fails
        verification rather than changing the requested numerical path.
        """
        if policy.backend != Backend.AUTO:
            return policy
        cuda = self.discovery.probe(Backend.CUDA)
        backend = self.chain.resolve(cuda)
        headers = policy.target.headers
        ready = (
            headers is not None
            and headers.is_file()
            and self.discovery.probe(Backend.OPTIX).detected
        )
        return replace(policy, backend=backend.optical_api(ready), allow_cpu=False)

    def execute(self, batch: OpticalBatch, policy: Selection) -> OpticalDelivery:
        """Return complete checked output or raise on cancellation, timeout or corruption."""
        start = perf_counter()
        _checkpoint(batch, start)
        policy = self.select(policy)
        _checkpoint(batch, start)
        features = {
            "reflection",
            "refraction",
            "absorption",
            "labels",
            "depth of field",
            "shutter sampling",
        }
        if (
            policy.backend not in (Backend.OPTIX, Backend.CUDA)
            or set(policy.requires) - features
        ):
            raise RenderUnavailable("Unsupported optical backend or feature")
        scene = (
            struct.pack("<II", batch.width, len(batch.poses))
            + batch.scene
            + b"".join(c for _, c in batch.poses)
        )
        root = files("waxworks.rendering")
        entries = {k: root.joinpath(k).read_bytes() for k in _SOURCES}
        payload = _archive(
            dict(entries, scene=scene), policy, "optical_ray.cu", self.policies
        )
        prepared = perf_counter()
        _checkpoint(batch, start)
        raw = self.transport.run(policy.target.host, payload, batch, start)
        received = perf_counter()
        delivery = _decode_batch(raw, batch, policy)
        stages = delivery.timings
        device = sum(stages.values()) + sum(
            f.trace + f.readback + f.tone for f in delivery.frames
        )
        stages.update(
            prepare=prepared - start,
            transport_and_worker_overhead=max(0, received - prepared - device),
            verify=perf_counter() - received,
            total=perf_counter() - start,
        )
        _checkpoint(batch, start)
        return delivery
