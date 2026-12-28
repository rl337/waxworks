"""Run the frame 192 study locally or on an explicitly selected SSH host."""

import argparse
import hashlib
import io
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build/probes"
# One SSH process. Only the compiled scene and CUDA source cross the wire.
REMOTE = r"""
set -eu
d=$(mktemp -d /tmp/waxworks-river.XXXXXXXX)
trap 'cd /; rm -rf -- "$d"; test ! -e "$d" && echo cleaned >&2' EXIT
trap 'exit 1' HUP INT TERM
cd "$d"
export TMPDIR="$d" HOME="$d" CUDA_CACHE_DISABLE=1 CUDA_VISIBLE_DEVICES=0
idle() {
  running=$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader) || exit 1
  if [ -n "$running" ]; then echo 'GPU has a resident workload. Stopping.' >&2; exit 1; fi
}
idle
timeout 60 tar xzf - frame.cu data
timeout 90 nice -n 15 /usr/local/cuda/bin/nvcc -arch=native -std=c++17 -O3 --fmad=false frame.cu -o render
idle
timeout 120 ./render WIDTH > frame.rgb
sha256sum frame.rgb >&2
cat frame.rgb
"""


def remote(host, directory, width):
    bundle = io.BytesIO()
    with tarfile.open(fileobj=bundle, mode="w:gz", compresslevel=1) as archive:
        for source in (HERE / "frame.cu", directory / "data"):
            archive.add(source, arcname=source.name)
    result = subprocess.run(
        [
            "ssh",
            "-T",
            "-oBatchMode=yes",
            "-oStrictHostKeyChecking=yes",
            "-oConnectTimeout=5",
            "--",
            host,
            REMOTE.replace("WIDTH", str(width)),
        ],
        input=bundle.getvalue(),
        capture_output=True,
        timeout=300,
    )
    sys.stderr.buffer.write(result.stderr)
    result.check_returncode()
    if (
        hashlib.sha256(result.stdout).hexdigest().encode() + b"  frame.rgb"
        not in result.stderr
        or b"cleaned" not in result.stderr.splitlines()
    ):
        raise RuntimeError("Missing digest or cleanup confirmation")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host", help="Explicit SSH destination for a CUDA comparison after CPU render"
    )
    parser.add_argument("--width", type=int, choices=(64, 128, 256, 512), default=512)
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True, parents=True)
    out = Path(tempfile.mkdtemp(prefix="river-cuda-", dir=BUILD))
    print(out, flush=True)
    subprocess.run(
        [sys.executable, str(HERE / "prepare.py")], cwd=out, check=True, timeout=60
    )
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-ffp-contract=off",
            "-x",
            "c++",
            str(HERE / "frame.cu"),
            "-o",
            "cpu",
        ],
        cwd=out,
        check=True,
        timeout=60,
    )

    def save(name, pixels):
        a = np.frombuffer(pixels, np.uint8).reshape(args.width * 9 // 16, args.width, 3)
        Image.fromarray(a).save(out / (name + ".png"))
        return a.astype(float)

    cpu = save(
        "cpu", subprocess.check_output(["./cpu", str(args.width)], cwd=out, timeout=180)
    )
    if args.host:
        gpu = save("cuda", remote(args.host, out, args.width))
        delta = np.abs(cpu - gpu)
        print(
            "Mean and 99th percentile absolute RGB error",
            delta.mean(),
            np.percentile(delta, 99),
        )
        if delta.mean() > 1 or np.percentile(delta, 99) > 8:
            raise SystemExit("CPU/CUDA discrepancy exceeds study tolerance")


if __name__ == "__main__":
    main()
