"""One bounded Linux NVIDIA inspection job, locally or via noninteractive SSH."""

from __future__ import annotations

import hashlib
import io
import math
import os
import shlex
import struct
import subprocess
import tarfile
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from importlib.resources import files
from time import perf_counter

from waxworks.rendering.devices import Backend, Delivery, NvidiaAdapter, Selection
from waxworks.rendering.inspection_scene import _prepare
from waxworks.rendering.nvidia_optimization import NvidiaPolicies
from waxworks.rendering.render_contract import (
    RenderCapabilities,
    RenderResult,
    RenderStopped,
    RenderUnavailable,
    _checkpoint,
)

_HEADER_HASH = "069a5860040ea611e7eb6317f8e3bb0f0d54a5acac744568f7290d7cb8711c05"
_WORKSPACE = r"""
set -euo pipefail
d=$(mktemp -d /tmp/waxworks-inspect.XXXXXXXX)
trap 'cd /; rm -rf -- "$d"; test ! -e "$d" && echo cleaned >&2' EXIT
trap 'exit 1' HUP INT TERM
cd "$d"
export HOME="$d" TMPDIR="$d" CUDA_CACHE_DISABLE=1 OPTIX_CACHE_PATH="$d" XDG_CACHE_HOME="$d" CUDA_VISIBLE_DEVICES=0
timeout 15 tar xzf -
sha256sum --quiet -c inputs
cat > guard <<'GUARD'
set -euo pipefail
  awk '/MemAvailable/ {exit ($2<16000000)}' /proc/meminfo
  pids=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)
  for pid in $pids; do
    if [[ "$pid" == "${1:-}" ]]; then continue; fi
    ps -p "$pid" -o args= | grep -q 'main.py .*--port 8188' || { echo "GPU busy" >&2; exit 8; }
    curl --max-time 2 -fsS localhost:8188/queue | python3 -c 'import sys,json;q=json.load(sys.stdin);sys.exit(bool(q["queue_running"] or q["queue_pending"]))' || { echo "Queue busy or inaccessible" >&2; exit 8; }
  done
  if [[ $# -gt 0 ]]; then exit 0; fi
  test "$(nvidia-smi -i 0 --query-gpu=utilization.gpu --format=csv,noheader,nounits)" -lt 5 || { echo "GPU busy" >&2; exit 8; }
GUARD
bash guard
"""
_WORKER = _WORKSPACE + r"""start=$(date +%s%N)
arch=$(nvidia-smi -i 0 --query-gpu=compute_cap --format=csv,noheader | tr -d .)
[[ "$arch" =~ ^[0-9]+$ ]]
compiler=(timeout 80 nice -n 15 /usr/local/cuda/bin/nvcc -std=c++17 -arch=sm_"$arch" -O3 --fmad=false)
source=inspection_host.cu
ray=inspection_optix.cu
if test -f optical_host.cu; then
  source=optical_host.cu
  ray=optical_ray.cu
fi
if test -f "$ray"; then
  compiler+=(-Iinclude -DWITH_OPTIX)
  "${compiler[@]}" --optix-ir "$ray" -o ray.optixir >&2
fi
"${compiler[@]}" "$source" -ldl -o inspect >&2
end=$(date +%s%N)
bash guard
echo $((end-start)) > output
timeout 295 nice -n 10 ./inspect < scene >> output
sha256sum output
timeout 60 cat output
"""


def _payload(request, policy, start, policies):
    triangles, ambient, exposure = _prepare(request, start)
    scene = struct.pack(
        "<IIIff", request.width, request.height, len(triangles), ambient, exposure
    )
    scene += b"".join(struct.pack("<32f", *t) for t in triangles)
    root = files("waxworks.rendering")
    entries = {"scene": scene}
    for name in ("inspection_host.cu", "inspection.cuh"):
        entries[name] = root.joinpath(name).read_bytes()
    return _archive(entries, policy, "inspection_optix.cu", policies)


def _archive(entries, policy, ray, policies, *, compresslevel=9):
    optical = "optical_host.cu" in entries
    host = "optical_host.cu" if optical else "inspection_host.cu"
    entries[host] = policies.defines(policy.backend, optical) + entries[host]
    root = files("waxworks.rendering")
    if policy.backend == Backend.OPTIX:
        entries["optix_setup.cuh"] = root.joinpath("optix_setup.cuh").read_bytes()
        path = policy.target.headers
        if path is None:
            raise RenderUnavailable("OptiX needs the pinned optix-dev v9.0.0 archive")
        try:
            with path.open("rb") as f:
                data = f.read(1024 * 1024)
        except OSError as exc:
            raise RenderUnavailable(str(exc)) from exc
        if hashlib.sha256(data).hexdigest() != _HEADER_HASH:
            raise RenderUnavailable("OptiX header checksum mismatch")
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as headers:
            for item in headers:
                if item.isfile() and item.name.startswith("optix-dev-9.0.0/include/"):
                    entries[item.name.split("/", 1)[1]] = headers.extractfile(
                        item
                    ).read()
        entries[ray] = root.joinpath(ray).read_bytes()
    return JobTransport.pack(entries, compresslevel=compresslevel)


_delivery_stop = ContextVar("nvidia_delivery_stop", default=None)


@contextmanager
def delivery_retries(stop):
    """Allow same-host retries only in the remote production coordinator."""
    token = _delivery_stop.set(stop)
    try:
        yield
    finally:
        _delivery_stop.reset(token)


class _TransientJob(RenderUnavailable):
    """Temporary admission or SSH failure on an isolated render job."""


def _transient(code, errors):
    """Require guard cleanup for busy workers. SSH loss may hide cleanup."""
    if code == 8:
        lines = errors.splitlines()
        return b"cleaned" in lines and any(
            line in (b"GPU busy", b"Queue busy or inaccessible") for line in lines
        )
    return code == 255 and any(
        reason in errors.lower()
        for reason in (
            b"not responding", b"connection timed out", b"connection reset",
            b"connection refused", b"broken pipe", b"no route to host",
            b"network is unreachable", b"temporary failure in name resolution",
            b"connection closed by",
        )
    )


class JobTransport:
    """Send a self-contained job to a single process. Never retry on a different host."""

    # Production programs share the verified temporary workspace, idle-device
    # guard and teardown with standalone CUDA jobs. Only the program differs.
    workspace = _WORKSPACE
    hold_input_open = False
    worker = _WORKER

    @staticmethod
    def pack(entries: dict[str, bytes], *, compresslevel: int = 1) -> bytes:
        """Archive regular project inputs under the temporary worker root.

        Reuse the CUDA manifest for complete production jobs. Reject relative
        traversal, absolute paths and names that could change manifest parsing.
        Never include credentials or an entire checkout in the entry list.
        """
        if not entries or "inputs" in entries:
            raise ValueError("Expected worker inputs without a manifest")
        for name in entries:
            if (
                name.startswith("-")
                or any(part in ("", ".", "..") for part in name.split("/"))
                or not name.isprintable()
                or chr(92) in name
            ):
                raise ValueError("Unsafe worker input name")
        entries = entries.copy()
        entries["inputs"] = "".join(
            f"{hashlib.sha256(value).hexdigest()}  {name}\n"
            for name, value in entries.items()
        ).encode()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=compresslevel) as tar:
            for name, value in entries.items():
                item = tarfile.TarInfo(name)
                item.size = len(value)
                tar.addfile(item, io.BytesIO(value))
        return buf.getvalue()

    def run(self, host, payload, request, start):
        """Replay the identical archive when production temporarily loses its GPU.

        A busy queue or dropped SSH session used to stop the Mac as well.
        Wait 30, 60, 120, 240 then 300 seconds between attempts, up to
        two hours per batch. Each attempt has its own normal execution
        budget and fresh temporary workspace. A dropped reply can repeat
        computation, but only verified output is delivered. Never override
        the device guard, switch hosts or retry a failed compilation.
        """
        stop = _delivery_stop.get()
        if not host or stop is None:
            return self._attempt(host, payload, request, start)
        deadline = start + 7200
        delay = 30
        while True:
            if stop.is_set() or request.cancellation.is_set():
                raise RenderStopped("Delivery cancelled")
            try:
                return self._attempt(host, payload, request, start)
            except _TransientJob as error:
                if perf_counter() + delay >= deadline:
                    raise
                print(f"{error}\nRetrying NVIDIA batch in {delay}s", flush=True)
                for _ in range(delay):
                    if stop.wait(1) or request.cancellation.is_set():
                        raise RenderStopped("Delivery cancelled") from error
                start = perf_counter()
                if start >= deadline:
                    raise
                delay = min(300, delay * 2)

    def _monitor(self, request, start, log, received):
        """Ordinary inspection requests retain their absolute wall-clock budget."""
        return lambda: _checkpoint(request, start)

    def _read_output(self, received, limit):
        return received.read(limit + 1)

    def _attempt(self, host, payload, request, start):
        """Return verified-cleanup worker stdout. Poll cancellation while waiting."""
        # A bounded production session may return several UHD frames.
        # Leave the inspection budget intact and reject truncation explicitly.
        limit = getattr(request, "max_output_bytes", 104_000_000)
        if type(limit) is not int or not 0 < limit <= 300_000_000:
            raise ValueError("Invalid NVIDIA output budget")
        command = ["bash", "-c", self.worker]
        if host:
            command = [
                "ssh",
                "-T",
                "-oBatchMode=yes",
                "-oStrictHostKeyChecking=yes",
                "-oConnectTimeout=5",
                "-oServerAliveInterval=5",
                "-oServerAliveCountMax=3",
                "-oClearAllForwardings=yes",
                "-oForwardAgent=no",
                "-oControlMaster=no",
                "-oControlPath=none",
                "--",
                host,
                shlex.join(command),
            ]
        _checkpoint(request, start)
        try:
            with (
                tempfile.TemporaryFile() as stream,
                tempfile.TemporaryFile() as received,
                tempfile.TemporaryFile() as log,
            ):
                poll_job = self._monitor(request, start, log, received)
                stream.write(payload)
                stream.seek(0)
                with subprocess.Popen(
                    command,
                    stdin=subprocess.PIPE if self.hold_input_open else stream,
                    stdout=received,
                    stderr=log,
                ) as proc:
                    try:
                        if self.hold_input_open:
                            # After the length-delimited upload the pipe is a lease.
                            # EOF cancels the remote group even on local worker exit.
                            fd = proc.stdin.fileno()
                            os.set_blocking(fd, False)
                            remaining = memoryview(payload)
                            while remaining:
                                poll_job()
                                try:
                                    remaining = remaining[os.write(fd, remaining):]
                                except BlockingIOError:
                                    if proc.poll() is not None:
                                        break
                                    try:
                                        proc.wait(timeout=0.01)
                                    except subprocess.TimeoutExpired:
                                        pass
                        while True:
                            poll_job()
                            try:
                                proc.wait(timeout=0.1)
                                break
                            except subprocess.TimeoutExpired:
                                continue
                    except BaseException:
                        if self.hold_input_open:
                            proc.stdin.close()
                            try:
                                proc.wait(timeout=1.5)
                            except subprocess.TimeoutExpired:
                                pass
                        proc.terminate()
                        try:
                            proc.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait()
                        raise
                received.seek(0)
                log.seek(0)
                output = b"" if proc.returncode else self._read_output(received, limit)
                if len(output) > limit:
                    raise RenderUnavailable("NVIDIA output exceeds request budget")
                errors = log.read(1_000_000)
        except OSError as exc:
            raise RenderUnavailable(str(exc)) from exc
        if proc.returncode or b"cleaned" not in errors.splitlines():
            failure = _TransientJob if _transient(proc.returncode, errors) else RenderUnavailable
            raise failure(
                f"NVIDIA job failed ({proc.returncode}): {errors.decode(errors='replace')[-1500:]}"
            )
        return output


def _verified(output):
    checksum, _, body = output.partition(b"\n")
    if checksum != hashlib.sha256(body).hexdigest().encode() + b"  output":
        raise RenderUnavailable("NVIDIA result checksum mismatch")
    return body


def _decode(output, width, height):
    body = _verified(output)
    try:
        compile_ns, device, stages, pixels = body.split(b"\n", 3)
        times = dict(
            zip(
                ("setup", "upload", "execute", "readback"),
                map(float, stages.split()),
                strict=True,
            )
        )
        times["compile"] = int(compile_ns) / 1e9
        name = device.decode()
        if (
            not name
            or len(pixels) != width * height * 4
            or any(not math.isfinite(v) or v < 0 for v in times.values())
        ):
            raise ValueError("Invalid image or metadata")
    except (OverflowError, ValueError) as exc:
        raise RenderUnavailable("Malformed NVIDIA delivery") from exc
    return name, times, pixels


class NvidiaExecution(NvidiaAdapter):
    """Run a selected adapter with a shared input format and verified result."""

    def __init__(self, transport: JobTransport, policies: NvidiaPolicies):
        self.policies = policies
        self.transport = transport

    def execute(self, request, policy: Selection) -> Delivery:
        """Compile and render one request. Fail explicitly on any worker error."""
        start = perf_counter()
        request.validate()
        _checkpoint(request, start)
        if policy.backend not in (Backend.CUDA, Backend.OPTIX):
            raise RenderUnavailable("Select CUDA or OptiX for NVIDIA jobs")
        caps = RenderCapabilities(
            policy.backend.value, "Linux NVIDIA GPU and nvcc", "float32 shading"
        )
        if set(policy.requires).difference(caps.supported):
            raise RenderUnavailable("Unsupported inspection capabilities")
        payload = _payload(request, policy, start, self.policies)
        prepared = perf_counter()
        host = policy.target.host
        output = self.transport.run(host, payload, request, start)
        received = perf_counter()
        name, times, rgba = _decode(output, request.width, request.height)
        times["transport_and_worker_overhead"] = max(
            0.0, received - prepared - sum(times.values())
        )
        times["prepare"] = prepared - start
        times["total"] = perf_counter() - start
        _checkpoint(request, start)
        image = RenderResult(
            request.width, request.height, rgba, policy.backend.value, name, times
        )
        return Delivery(image, "ssh:" + host if host else "local")
