"""One replaceable, private CUDA executable per Spark preview size."""

import hashlib
import json
import os
import platform
import shlex
import shutil
import stat
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

# Use the same isolated compiler environment for dependency discovery and
# compilation. Never inherit job-specific paths or implicit flag overrides.
BUILD_ENV = {
    "PATH": "/usr/local/cuda/bin:/usr/bin:/bin",
    "LC_ALL": "C",
    "CUDA_CACHE_DISABLE": "1",
    "CUDA_VISIBLE_DEVICES": "0",
}


def fingerprint(command, trace=None):
    """Hash actual compiler inputs, including transitive system headers."""

    def output(*args):
        return subprocess.check_output(
            args, timeout=20, text=True, env=BUILD_ENV
        ).strip()

    compiler = Path(command[0]).resolve(strict=True)
    root = compiler.parent.parent
    digest = hashlib.sha256()

    def checkpoint(name):
        if trace is not None:
            trace[name] = digest.hexdigest()[:16]

    def add(value):
        digest.update(json.dumps(value, sort_keys=True).encode() + b"\0")

    add(command)
    add(platform.uname()[:5])
    add(
        output(
            "nvidia-smi",
            "-i",
            "0",
            "--query-gpu=name,driver_version,compute_cap",
            "--format=csv,noheader",
        )
    )
    add(output(str(compiler), "--version"))
    add(output("g++", "-dumpfullversion"))
    checkpoint("platform")
    add(BUILD_ENV)
    checkpoint("environment")
    files = [Path(__file__), compiler, Path("/var/lib/dpkg/status")]
    for tool in ("gcc", "g++", "ld", "as", "ar"):
        path = shutil.which(tool, path=BUILD_ENV["PATH"])
        if not path:
            raise ValueError("Missing host tool")
        files.append(Path(path).resolve())
    for folder in (root / "bin", root / "nvvm/bin", root / "nvvm/libdevice"):
        files.extend(sorted(p for p in folder.iterdir() if p.is_file()))
    for lib in ("libcudart_static.a", "libcudadevrt.a"):
        files.append(root / "lib64" / lib)
    deps = output(*command[:-2], "-M", "-MT", "worker")
    target, sep, paths = deps.partition(":")
    if not sep or target.strip() != "worker":
        raise ValueError("Unrecognised compiler dependencies")
    headers = shlex.split(paths.replace(chr(92) + "\n", " "))
    if not headers:
        raise ValueError("No compiler dependencies")
    tool_count = len(files)
    files.extend(
        sorted(
            (Path(name) for name in headers),
            key=lambda p: str(
                p.resolve().relative_to(Path.cwd())
                if p.resolve().is_relative_to(Path.cwd())
                else p.resolve()
            ),
        )
    )
    files.extend(
        [
            Path("resident.cu"),
            Path("scripts/storm_air.cuh"),
            Path("scripts/storm_volume.c"),
        ]
    )
    for index, path in enumerate(files):
        if index == tool_count:
            checkpoint("toolchain")
        if index == len(files) - 3:
            checkpoint("headers")
        # Temporary jobs have different absolute roots. Keep all system
        # paths literal and make only staged input names relative.
        resolved = path.resolve(strict=True)
        add(
            str(
                resolved.relative_to(Path.cwd())
                if resolved.is_relative_to(Path.cwd())
                else resolved
            )
        )
        with path.open("rb") as src:
            digest.update(hashlib.file_digest(src, "sha256").digest())
    checkpoint("inputs")
    return digest.hexdigest()


def private(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    return (
        kind(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077
    )


def restore(slot, key, target):
    if not slot.exists() or not private(slot):
        return False
    data = slot.read_bytes()
    binary = data[128:]
    if (
        not binary
        or data[:64] != key.encode()
        or data[64:128] != hashlib.sha256(binary).hexdigest().encode()
    ):
        return False
    target.write_bytes(binary)
    target.chmod(0o700)
    return True


def publish(slot, key, target):
    binary = target.read_bytes()
    with NamedTemporaryFile(dir=slot.parent, delete=False) as out:
        out.write(key.encode() + hashlib.sha256(binary).hexdigest().encode() + binary)
    try:
        os.replace(out.name, slot)
    finally:
        Path(out.name).unlink(missing_ok=True)


def build(command, size, trace=None):
    """Unavailable or ambiguous cache state falls back to a clean compilation."""
    root = os.environ.get("WW_PREVIEW_CACHE")
    target = Path(command[-1])
    slot = None
    status = "disabled"
    if root:
        try:
            folder = Path(root)
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not folder.is_absolute() or not private(folder, True):
                raise ValueError("Cache directory is not private")
            key = (
                fingerprint(command, trace)
                if trace is not None
                else fingerprint(command)
            )
            slot = folder / f"storm-{size[0]}x{size[1]}.bin"
            if trace is not None:
                trace["previous"] = (
                    slot.read_bytes()[:16].decode("ascii", errors="replace")
                    if slot.exists() and private(slot)
                    else None
                )
            if restore(slot, key, target):
                return 0.0, "hit"
            status = "miss"
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            slot = None
            status = f"bypass: {exc}"
    start = perf_counter()
    subprocess.run(command, check=True, timeout=80, env=BUILD_ENV if root else None)
    elapsed = perf_counter() - start
    if slot is not None:
        try:
            publish(slot, key, target)
        except OSError:
            status = "write failed"
    return elapsed, status
