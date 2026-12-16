"""One bounded Linux NVIDIA inspection job, locally or via noninteractive SSH."""

from __future__ import annotations

import hashlib
import io
import math
import shlex
import struct
import subprocess
import tarfile
import tempfile
from importlib.resources import files
from time import perf_counter

from waxworks.rendering.devices import Backend, Delivery, NvidiaAdapter, Selection
from waxworks.rendering.inspection_scene import _prepare
from waxworks.rendering.nvidia_optimization import NvidiaPolicies
from waxworks.rendering.render_contract import (
    RenderCapabilities,
    RenderResult,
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


class JobTransport:
    """Send a self-contained job to a single process. Never retry on a different host."""

    # Production programs share the verified temporary workspace, idle-device
    # guard and teardown with standalone CUDA jobs. Only the program differs.
    workspace = _WORKSPACE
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
                stream.write(payload)
                stream.seek(0)
                with subprocess.Popen(
                    command,
                    stdin=stream,
                    stdout=received,
                    stderr=log,
                ) as proc:
                    try:
                        while True:
                            _checkpoint(request, start)
                            try:
                                proc.wait(timeout=0.1)
                                break
                            except subprocess.TimeoutExpired:
                                continue
                    except BaseException:
                        proc.terminate()
                        try:
                            proc.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait()
                        raise
                received.seek(0)
                log.seek(0)
                output = received.read(limit + 1)
                if len(output) > limit:
                    raise RenderUnavailable("NVIDIA output exceeds request budget")
                errors = log.read(1_000_000)
        except OSError as exc:
            raise RenderUnavailable(str(exc)) from exc
        if proc.returncode or b"cleaned" not in errors.splitlines():
            raise RenderUnavailable(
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
