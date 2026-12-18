"""Exercise production backoff without an SSH connection or real sleep."""

from threading import Event
from types import SimpleNamespace

import pytest

from waxworks.production.parallel import parallel_delivery
from waxworks.rendering import nvidia as nv


@pytest.mark.parametrize(
    "code,log,expected",
    [
        (8, b"GPU busy\ncleaned\n", True),
        (8, b"Queue busy or inaccessible\ncleaned", True),
        (8, b"GPU busy", False),
        (255, b"Timeout, server example not responding.", True),
        (255, b"Permission denied", False),
        (255, b"Host key verification failed.", False),
        (1, b"compiler error\ncleaned", False),
    ],
)
def test_transient(code, log, expected):
    assert nv._transient(code, log) is expected


def test_remote_only_replay(monkeypatch):
    times = []
    now = [0]
    request = SimpleNamespace(cancellation=Event())
    transport = nv.JobTransport()

    def attempt(host, payload, budget, start):
        assert (host, payload, budget) == ("spark", b"archive", request)
        times.append(start)
        if len(times) != 7:
            raise nv._TransientJob("busy")
        return b"result"

    def wait(seconds):
        now[0] += seconds
        return False

    def worker(tasks, stop):
        monkeypatch.setattr(stop, "wait", wait)
        assert transport.run("spark", b"archive", request, 0) == b"result"

    monkeypatch.setattr(nv, "perf_counter", lambda: now[0])
    monkeypatch.setattr(transport, "_attempt", attempt)
    parallel_delivery(worker, [], [27])
    assert times == [0, 30, 90, 210, 450, 750, 1050]
    with pytest.raises(nv._TransientJob):
        transport.run("spark", b"archive", request, 0)


@pytest.mark.parametrize("cancel", [True, False])
def test_delivery_can_stop(monkeypatch, cancel):
    request = SimpleNamespace(cancellation=Event())
    transport = nv.JobTransport()
    stop = Event()

    def fail(*args):
        raise nv._TransientJob("busy")

    monkeypatch.setattr(transport, "_attempt", fail)
    monkeypatch.setattr(nv, "perf_counter", lambda: 0 if cancel else 7199)
    monkeypatch.setattr(stop, "wait", lambda seconds: True)
    with nv.delivery_retries(stop), pytest.raises(
        nv.RenderStopped if cancel else nv._TransientJob
    ):
        transport.run("spark", b"archive", request, 0)
