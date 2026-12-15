"""PERF-15 offline action checks. Transport receipts here are synthetic."""

import hashlib
import io
import struct
import tarfile

import pytest

from waxworks.actions import RenderActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.rendering.devices import (
    Backend,
    Device,
    Discovery,
    NvidiaTarget,
    Selection,
)
from waxworks.rendering.material_study import study_request
from waxworks.rendering.nvidia import JobTransport
from waxworks.rendering.render_contract import RenderStopped, RenderUnavailable


class Inventory(Discovery):
    def probe(self, backend):
        return Device(backend, backend in (Backend.CPU, Backend.CUDA), "fixture")


class Transport(JobTransport):
    def run(self, host, payload, request, start):
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as tar:
            assert set(tar.getnames()) == {
                "scene",
                "inspection_host.cu",
                "inspection.cuh",
                "inputs",
            }
            for line in tar.extractfile("inputs").read().decode().splitlines():
                checksum, name = line.split()
                assert (
                    hashlib.sha256(tar.extractfile(name).read()).hexdigest() == checksum
                )
            data = tar.extractfile("scene").read()
            width, height, count = struct.unpack_from("<III", data)
            assert (width, height) == (request.width, request.height)
            assert len(data) == 20 + count * 128
        if host == "busy":
            raise RenderUnavailable("GPU busy")
        if host == "cancel":
            request.cancellation.set()
        body = b"1000000\nTest GPU\n0.1 0.2 0.3 0.4\n" + bytes(width * height * 4)
        if host == "truncated":
            body = body[:-1]
        if host == "invalid":
            body = body.replace(b"0.1", b"nan")
        digest = hashlib.sha256(body).hexdigest().encode()
        return digest + b"  output\n" + body + (b"x" if host == "corrupt" else b"")


class Offline(WaxworksConfig):
    def get_job_transport_class(self):
        return Transport

    def get_discovery_class(self):
        return Inventory


@pytest.fixture
def actions():
    return build_injector(Offline()).inject(RenderActions)


@pytest.mark.acceptance
@pytest.mark.parametrize("host", [None, "user@fixture"])
def test_delivery(actions, host):
    result = actions.render(
        study_request(size=10), Selection(Backend.CUDA, target=NvidiaTarget(host))
    )
    assert result.executor == ("ssh:" + host if host else "local")
    assert result.image.backend == "cuda" and result.fallback is None
    assert result.image.timings["execute"] == 0.3
    assert result.image.timings["compile"] == 0.001


def test_auto_stays_local(actions):
    result = actions.render(study_request(size=8))
    assert result.executor == "local" and result.image.backend == "cuda"


@pytest.mark.parametrize("host", ["truncated", "corrupt", "invalid", "busy", "cancel"])
def test_failed_delivery(actions, host):
    with pytest.raises(RenderStopped if host == "cancel" else RenderUnavailable):
        actions.render(
            study_request(size=8), Selection(Backend.CUDA, target=NvidiaTarget(host))
        )


def test_preflight(actions, tmp_path):
    path = tmp_path / "wrong"
    path.write_bytes(b"untrusted")
    with pytest.raises(RenderUnavailable, match="checksum"):
        actions.render(
            study_request(size=8),
            Selection(Backend.OPTIX, target=NvidiaTarget("fixture", path)),
        )
    with pytest.raises(RenderUnavailable, match="capabilities"):
        actions.render(
            study_request(size=8), Selection(Backend.CUDA, requires=("refraction",))
        )
    for host in ("-Fother", "user@bad host", "x;foo", ""):
        with pytest.raises(ValueError):
            NvidiaTarget(host)
    with pytest.raises(ValueError):
        Selection(target=NvidiaTarget("server"))
