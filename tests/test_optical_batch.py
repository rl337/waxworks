"""PERF-16 offline action checks with deterministic device protocol fixtures."""

import hashlib
import io
import struct
import tarfile
from dataclasses import replace

import pytest

from waxworks.actions import RenderActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.nvidia import JobTransport
from waxworks.rendering.optical_batch import OpticalBatch
from waxworks.rendering.render_contract import RenderStopped, RenderUnavailable


class BatchTransport(JobTransport):
    def run(self, host, payload, request, start):
        with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
            data = archive.extractfile("scene").read()
            assert "optical_host.cu" in archive.getnames()
            assert "inspection_host.cu" not in archive.getnames()
        width, count = struct.unpack_from("<II", data)
        assert width == 32 and count == 2
        assert data[8:] == request.scene + request.poses[0][1] + request.poses[1][1]
        body = b"1000000\nFixture\n0.5 0.1\n"
        for i in range(count):
            body += b"0.1 0.01 0.02 10 2\n" + bytes([i]) * 32 * 18 * 3
        if host == "truncated":
            body = body[:-1]
        if host == "invalid":
            body = body.replace(b"10 2", b"10 20")
        return hashlib.sha256(body).hexdigest().encode() + b"  output\n" + body


class Offline(WaxworksConfig):
    def get_job_transport_class(self):
        return BatchTransport


@pytest.fixture
def batch():
    scene = struct.pack("<II", 1, 0) + bytes(90 * 16 + 768 * 3584 * 3 + 112)

    def camera(x):
        return struct.pack("<19f", x, *([0] * 14), 52, 2.58, 0, 0) * 128

    return OpticalBatch(scene, ((192, camera(0)), (194, camera(1))), 32)


@pytest.fixture
def actions():
    return build_injector(Offline()).inject(RenderActions)


@pytest.mark.acceptance
def test_deliver_batch(actions, batch):
    policy = Selection(Backend.CUDA, target=NvidiaTarget("fixture"))
    output = actions.optical(batch, policy)
    first, last = output.frames
    assert (first.frame, last.frame) == (192, 194)
    assert first.rgb != last.rgb and last.rgb == bytes([1]) * 32 * 18 * 3
    assert first.replays == 10 and first.changed_hits == 2
    assert output.timings["compile"] == 0.001
    assert batch.identity(policy) == replace(batch, max_seconds=5).identity(policy)
    assert batch.identity(policy) != replace(batch, width=64).identity(policy)
    assert batch.identity(policy) != batch.identity(Selection(Backend.OPTIX))


@pytest.mark.parametrize("host", ["invalid", "truncated"])
def test_never_deliver_partial(actions, batch, host):
    with pytest.raises(RenderUnavailable):
        actions.optical(batch, Selection(Backend.CUDA, target=NvidiaTarget(host)))


def test_preflight(actions, batch):
    for changes in (
        dict(width=17),
        dict(scene=batch.scene[:-1]),
        dict(poses=batch.poses[::-1]),
        dict(poses=((0, bytes(19 * 4 * 128)),)),
        dict(max_seconds=0),
    ):
        with pytest.raises(ValueError):
            replace(batch, **changes)
    with pytest.raises(RenderUnavailable):
        actions.optical(batch, Selection(Backend.CPU))
    batch.cancellation.set()
    with pytest.raises(RenderStopped):
        actions.optical(batch, Selection(Backend.CUDA))
