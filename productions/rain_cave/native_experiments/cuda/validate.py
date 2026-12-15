"""Run the packed ray battery offline or explicitly on an idle Spark."""

import argparse
import hashlib
import io
import json
import shlex
import subprocess
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build" / "river-validation"
REMOTE = r"""
set -eu
d=$(mktemp -d /tmp/wax-probes.XXXXXXXX)
trap 'rm -rf "$d"' EXIT
cd "$d"
export TMPDIR="$d" CUDA_CACHE_DISABLE=1 HOME="$d"
timeout 15 tar xf -
sha256sum -c inputs >&2
timeout 90 nice -n 15 /usr/local/cuda/bin/nvcc -x cu -std=c++17 -arch=sm_121 -O3 --fmad=false robustness.cpp -o probe
curl -fsS --max-time 2 localhost:8188/queue | python3 -c 'import json,sys;q=json.load(sys.stdin);sys.exit(bool(q["queue_running"] or q["queue_pending"]))'
awk '/MemAvailable/ {exit ($2<16000000)}' /proc/meminfo
test "$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits)" = 0
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader); do
  ps -p "$pid" -o args= | grep -q 'main.py .*--port 8188' || exit 3
done
timeout 10 nice -n 15 ./probe > report
sha256sum report
cat report
"""


def run(host, folder):
    sources = {
        name: (HERE / name).read_bytes() for name in ("robustness.cpp", "frame.cu")
    }
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in sources.items()}
    if host:
        sources["inputs"] = "".join(f"{v}  {k}\n" for k, v in hashes.items()).encode()
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as archive:
            for name, data in sources.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
        raw = subprocess.check_output(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                "-o",
                "ConnectTimeout=5",
                "--",
                host,
                "bash -ec " + shlex.quote(REMOTE),
            ],
            input=buf.getvalue(),
            timeout=135,
        )
        checksum, data = raw.split(b"\n", 1)
        if checksum != hashlib.sha256(data).hexdigest().encode() + b"  report":
            raise ValueError("device report checksum mismatch")
    else:
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            exe = Path(tmp) / "probe"
            subprocess.run(
                [
                    "c++",
                    "-std=c++17",
                    "-O3",
                    "-ffp-contract=off",
                    HERE / "robustness.cpp",
                    "-o",
                    exe,
                ],
                check=True,
                timeout=45,
            )
            data = subprocess.check_output([exe], timeout=10)
    report = json.loads(data)
    if (
        report["mode"] != ("cuda" if host else "simulation")
        or report["failures"]
        or report["probes"] != 8460
        or not 0 <= report["max_abs_rgb"] <= 1e-5
    ):
        raise ValueError(report)
    return dict(report, source_sha256=hashes, tolerance=1e-5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--simulate", action="store_true")
    mode.add_argument("--host")
    args = parser.parse_args()
    if args.host is not None and not args.host.strip():
        parser.error("empty host")
    BUILD.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=BUILD))
    result = run(args.host, folder)
    path = folder / "report.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(path)
    print(result)
