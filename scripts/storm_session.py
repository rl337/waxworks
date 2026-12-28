"""One CUDA context per temporary SparkStation production job.

The host upload already pins the source and guarded workspace. Only the
local worker can opt in, never a remote inspection request. Bind once on
the first batch. Subsequent groups transmit only time-specific records.
Each input record is followed by one readback so a full stdin pipe never
blocks behind a full stdout pipe. Every group retains the normal sample
and byte bounds, idle checks and float settings. The enclosing SparkJob
enforces the whole-job timeout, verified result checksum and teardown.
"""

import struct
import subprocess
from contextlib import contextmanager
from pathlib import Path


class StormSession:
    def __init__(self, output_size=(3840, 2160)):
        self.output_size = output_size
        self.child = None
        self.shared = None
        self.groups = 0

    def guard(self):
        cmd = ["bash", "guard"]
        if self.child is not None:
            if self.child.poll() is not None:
                raise RuntimeError("CUDA session ended unexpectedly")
            cmd.append(str(self.child.pid))
        subprocess.run(cmd, check=True, timeout=15)

    def start(self, entries, defines):
        self.guard()
        src = Path("resident.cu")
        src.write_bytes(
            defines + b"#define WW_STREAM 1\n" + entries["inspection_host.cu"]
        )
        arch = (
            subprocess.check_output(
                [
                    "nvidia-smi",
                    "-i",
                    "0",
                    "--query-gpu=compute_cap",
                    "--format=csv,noheader",
                ],
                text=True,
                timeout=10,
            )
            .strip()
            .replace(".", "")
        )
        if not arch.isdigit():
            raise ValueError("Expected CUDA architecture")
        from storm_binary_cache import build

        command = [
            "/usr/local/cuda/bin/nvcc",
            "-std=c++17",
            f"-arch=sm_{arch}",
            "-O3",
            "--fmad=false",
            "-Iscripts",
            str(src),
            "-ldl",
            "-o",
            "resident",
        ]
        self.cache_trace = {}
        elapsed, self.cache_status = build(command, self.output_size, self.cache_trace)
        self.guard()
        self.child = subprocess.Popen(
            ["./resident"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        )
        return elapsed

    def submit(self, entries, defines, shared, records, limit):
        if not 1 <= len(records) <= 8:
            raise ValueError("Invalid storm group")
        hdr = b"#define WW_HDR_SKY 1" in entries.get("inspection_host.cu", b"")
        size = self.output_size[0] * self.output_size[1] * (29 if hdr else 17) // 4
        if size * len(records) + 4096 > limit:
            raise ValueError("Session exceeds reply budget")
        compiled = 0
        if self.child is None:
            compiled = self.start(entries, defines)
            self.shared = shared
        elif self.shared is not shared:
            raise ValueError("Changed lookup tables require a new session")
        child = self.child
        child.stdin.write(struct.pack("<i", len(records)))
        if self.groups == 0:
            child.stdin.write(shared)
            child.stdin.flush()
            self.device = child.stdout.readline(128).decode().strip()
            if not self.device:
                raise RuntimeError("Missing CUDA device name")
        output = bytearray()
        for record in records:
            child.stdin.write(record)
            child.stdin.flush()
            timing = child.stdout.readline(64)
            if not timing.endswith(b"\n"):
                raise RuntimeError("Missing kernel timing")
            pixels = child.stdout.read(size)
            if len(pixels) != size:
                raise RuntimeError("Incomplete volume")
            output.extend(timing)
            output.extend(pixels)
        self.groups += 1
        return compiled, self.device, bytes(output)

    def close(self):
        child = self.child
        if child is None:
            return
        try:
            child.stdin.close()
            if child.wait(timeout=10) != 0:
                raise RuntimeError("CUDA session failed")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            child.stdout.close()
            self.child = None


@contextmanager
def resident(device):
    """Keep CUDA state private to the lifetime of a single weather callback."""
    device.stream = StormSession(device.output_size)
    try:
        yield device.stream
    finally:
        stream = device.stream
        device.stream = None
        stream.close()
