"""Offline PERF-12 experiment check for checkouts containing native studies."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


def test_packed_ray_simulation():
    runner = Path("productions/rain_cave/native_experiments/cuda/validate.py")
    if not runner.exists() or not shutil.which("c++"):
        pytest.skip("native study and C++17 compiler required")
    result = subprocess.check_output(
        [sys.executable, runner, "--simulate"], text=True, timeout=60
    )
    report = json.loads(Path(result.splitlines()[0]).read_text())
    assert report["mode"] == "simulation"
    assert report["device"] == "CPU"
    assert report["probes"] == 8460
    assert report["failures"] == 0
    assert report["max_abs_rgb"] <= 1e-5
