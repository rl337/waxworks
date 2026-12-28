"""Verify ordered samples, native coverage and the resident CUDA conversation."""

from types import SimpleNamespace

import numpy as np
import pytest


@pytest.fixture
def modules(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_samples

    return reed_samples


def test_private_shutter_views_and_cleanup(modules):
    from threading import Barrier

    from reed_exposure import DELIVERY

    gate = Barrier(4)

    class Board:
        view = None

        def shot(self, t, opening):
            self.view = t
            gate.wait(timeout=5)
            assert self.view == t
            return opening + np.uint8(int(t * 100) % 120)

    cycle = SimpleNamespace(opening=np.full((1, 1, 3), 4, "u1"))
    board = Board()
    with modules.samples(cycle, 4):
        actual = modules.parallel_frame(cycle, 5256, 2, board, 198, True)
    ref = DELIVERY.expose(
        lambda t: cycle.opening + np.uint8(int((t - 198) * 100) % 120), 5256, 2
    )
    np.testing.assert_equal(actual, ref)
    assert board.view is None and cycle.sample_pool is None
    with pytest.raises(ValueError), modules.samples(cycle, 5):
        pass


def test_board_stage_hooks(modules):
    from bench_bee_sequence import Board
    from reed_profile import track
    from reed_study import BOARD

    with track(Board.render, BOARD) as rows:
        assert not rows


def test_tile_lanes_exact_on_odd_edges_and_overlapping_depth(modules):
    from bench_take import V, View, native

    from waxworks.rendering.strand_sampling import StrandPass

    rng = np.random.default_rng(95)
    xyz = rng.uniform(-1, 1, (500, 3, 3)).astype("f")
    xyz[:, :, 2] = rng.uniform(0.8, 1.8, (500, 1))
    colors = rng.random((500, 3), dtype="f")
    normals = rng.random((500, 3), dtype="f")
    results = []
    for lanes in [1, 3]:
        w, h = 97, 83
        rgb = np.zeros((h, w, 3), "f")
        depth = np.full((h, w), 1.5, "f")
        view = View(
            w=w,
            h=h,
            f=75,
            right=V(1, 0, 0),
            up=V(0, 1, 0),
            front=V(0, 0, 1),
            sun=V(0, 1, 0),
            rgb=rgb.ctypes.data,
            depth=depth.ctypes.data,
        )
        strands = StrandPass(native(strand_lanes=lanes), 4)
        strands.add(xyz, colors, normals)
        count = strands.resolve(view)
        assert count > 0
        results.append((rgb, depth, count))
    for a, b in zip(*results, strict=True):
        np.testing.assert_equal(a, b)


def test_resident_groups_one_context_and_bounded_reads(modules, monkeypatch):
    import subprocess
    import sys

    from storm_session import StormSession

    class Fake(StormSession):
        def start(self, entries, defines):
            self.child = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    """
import sys,struct
r=sys.stdin.buffer
w=sys.stdout.buffer
for i in range(2):
    assert struct.unpack("<i",r.read(4))==(1,)
    if i==0:
        assert r.read(5)==b'static'[:5]
        w.write(b'fake-device\\n')
        w.flush()
    assert r.read(6)==b'record'
    w.write(b'42.5\\n'+bytes(35251200))
    w.flush()
assert not r.read()
""",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            return 1.0

    session = Fake()
    shared = b"stati"

    def send(data, limit=35255296):
        return session.submit({}, b"", data, [b"record"], limit)

    with pytest.raises(ValueError):
        send(shared, 32)
    try:
        for expected in (1.0, 0.0):
            duration, name, reply = send(shared)
            assert duration == expected and name == "fake-device"
            assert len(reply) == 35251205
        with pytest.raises(ValueError):
            send(b"other")
    finally:
        session.close()
    assert session.child is None


def test_resident_report_requires_identical_frames_and_a_warm_batch(modules):
    from copy import deepcopy

    from reed_spark import compare_stats

    group = dict(batch_size=1, compile_seconds=3.0, kernel_ms=[[12.0]], resident=False)
    base = dict(
        rows=[dict(frame=i, samples=1, sha=str(i)) for i in range(2)],
        inputs={},
        wall=8,
        segments=[dict(cuda_batches=[group.copy(), group.copy()])],
    )
    warm = deepcopy(base)
    for row in warm["segments"][0]["cuda_batches"]:
        row["resident"] = True
    assert not compare_stats(base, warm)["reuse"]
    row["compile_seconds"] = 0
    report = compare_stats(base, warm)
    assert report["reuse"] and report["exact"]
    assert report["compile_seconds"] == [6, 3] and report["kernel_ms"] == [24, 24]
    warm["rows"][0]["sha"] = "changed"
    assert not compare_stats(base, warm)["exact"]


@pytest.mark.parametrize("lanes", [4, 8])
def test_ordered_bee_pairs_isolate_views_and_account_for_time(modules, lanes):
    from threading import Barrier

    gate = Barrier(2)

    class Cycle:
        levels = {4008: 1, 4009: 1, 4010: 1, 4011: 2, 4012: 1, 4014: 1}
        patch = SimpleNamespace(wing=None)
        sample_workers = lanes

        def frame(self, f):
            self.stats = {"frame": f}
            if f in (4008, 4009):
                assert self is not cycle
                self.patch.wing = f
                gate.wait(timeout=3)
                assert self.patch.wing == f
            else:
                assert self is cycle
            return f

    cycle = Cycle()
    guards = []
    rows = []
    for f, image, elapsed in modules.ordered_frames(
        cycle, list(cycle.levels), guard=lambda: guards.append(True)
    ):
        assert f == image == cycle.stats["frame"]
        rows.append((f, elapsed))
    assert [f for f, _ in rows] == list(cycle.levels)
    assert rows[0][1] == rows[1][1] > 0
    assert len(guards) == len(rows)
    assert cycle.patch.wing is None


def test_ordered_bee_failure_and_fallback(modules):
    class Cycle:
        levels = {4008: 1, 4009: 1}
        patch = None
        sample_workers = 4

        def frame(self, f):
            self.stats = {}
            if self is not cycle and f == 4009:
                raise RuntimeError("second frame")
            return f

    cycle = Cycle()
    frames = [4008, 4009]
    with pytest.raises(RuntimeError, match="second frame"):
        next(modules.ordered_frames(cycle, frames))
    for workers in (0, 2, 3):
        cycle.sample_workers = workers
        assert [im for _, im, _ in modules.ordered_frames(cycle, frames)] == frames


@pytest.mark.parametrize("level,bands", [(1, 2), (2, 1), (3, 1)])
def test_sand_budget_follows_active_shutters(modules, level, bands):
    from reed_growth import Growth

    seen = []

    class Take:
        sand_bands = 4

        def frame(self, t):
            seen.append(self.sand_bands)
            return np.zeros((1, 1, 3), dtype="u1")

    growth = SimpleNamespace(take=Take(), exposures=SimpleNamespace(map=map))
    Growth.expose(growth, 1080, level)
    assert seen == [bands] * (1 << level)
    assert growth.take.sand_bands == 4


def test_sand_bands_preserve_odd_height_and_neighbour_depth(modules):
    import ctypes as ct

    from bench_take import V, View, native

    lib = native()
    view = View(w=47, h=31, f=2000)
    view.eye = V(0, 0, 5)
    view.front = V(0, 0, -1)
    view.right = V(1, 0, 0)
    view.up = V(0, 1, 0)
    view.sun = V(0.6, 0, 0.8)
    depth = np.linspace(4.99, 5.01, view.h * view.w, dtype="f")
    before = depth.copy()
    view.depth = depth.ctypes.data

    def draw(count):
        rgb = np.full((view.h, view.w, 3), 0.5, dtype="f")
        view.rgb = rgb.ctypes.data
        # Supply pre-rasterised depth and colour, bypassing the grid triangles.
        lib.terrain_bands(ct.byref(view), 1, 0, None, count)
        return rgb

    reference = draw(1)
    assert (reference != 0.5).any(axis=(1, 2)).all()
    for count in (2, 3, 4):
        np.testing.assert_array_equal(draw(count), reference)
    np.testing.assert_array_equal(depth, before)


@pytest.mark.parametrize(
    "system,arch,cores,gib,expected",
    [
        ("darwin", "arm64", 18, 128, 8),
        ("darwin", "arm64", 16, 128, 8),
        ("darwin", "arm64", 12, 128, 4),
        ("darwin", "arm64", 18, 64, 4),
        ("darwin", "arm64", 18, 32, 1),
        ("linux", "aarch64", 20, 128, 4),
        ("linux", "x86_64", 20, 128, 1),
    ],
)
def test_delivery_worker_policy(
    modules, monkeypatch, system, arch, cores, gib, expected
):
    import platform

    import reed_growth as growth

    monkeypatch.delenv("WAXWORKS_REED_SERIAL", raising=False)
    monkeypatch.setattr(growth.sys, "platform", system)
    monkeypatch.setattr(platform, "machine", lambda: arch)
    monkeypatch.setattr(growth.os, "cpu_count", lambda: cores)
    caps = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": gib * 2**18}
    monkeypatch.setattr(growth.os, "sysconf", caps.__getitem__, raising=False)
    assert modules.lanes() == growth.shutter_workers() == expected
    assert bool(growth.delivery_passes()) == (expected > 1)
    monkeypatch.setenv("WAXWORKS_REED_SERIAL", "1")
    assert modules.lanes() == 1 and not growth.delivery_passes()


def test_eight_shutters_use_independent_views(modules, monkeypatch):
    from threading import Barrier

    import reed_growth
    from reed_exposure import DELIVERY

    monkeypatch.setattr(reed_growth, "shutter_workers", lambda: 8)
    gate = Barrier(8)

    def pixel(t):
        return np.full((1, 1, 3), int(t * 1000) % 256, "u1")

    class Scene:
        view = None

        def frame(self, t):
            self.view = t
            gate.wait(timeout=5)
            assert self.view == t
            return pixel(t)

        def shot(self, t, opening):
            return self.frame(t)

    take = Scene()
    with reed_growth.acceleration(take, reed_growth.delivery_passes()):
        assert take.growth.workers == 8
        np.testing.assert_array_equal(
            take.growth.expose(2964, 3), DELIVERY.expose(pixel, 2964, 3)
        )
    cycle = SimpleNamespace(opening=None)
    with modules.samples(cycle, modules.lanes()):
        np.testing.assert_array_equal(
            modules.parallel_frame(cycle, 5268, 3, take, 198, closing=True),
            DELIVERY.expose(lambda t: pixel(t - 198), 5268, 3),
        )
    assert take.view is None and cycle.sample_pool is None


def test_shot_worker_policy(modules, monkeypatch):
    from reed_production import BLEND, GROWTH, RETURN, VISITS, delivery_workers

    from waxworks.rendering.devices import Device, Discovery

    for name, expected in (("NVIDIA GB10", 8), ("NVIDIA RTX 4090", 4)):
        monkeypatch.setattr(
            Discovery, "probe", lambda self, api: Device(api, True, name)
        )
        for frames in ([GROWTH, VISITS - 1], [RETURN, BLEND - 1]):
            assert delivery_workers(frames, 4) == expected
            assert delivery_workers(frames, 1) == 1
            assert delivery_workers(frames, 8) == 8
        for frames in ([VISITS], [BLEND], [GROWTH, RETURN], [GROWTH - 1]):
            assert delivery_workers(frames, 4) == 4


def test_shot_restores_boards_on_error(modules, monkeypatch):
    import bench_take

    monkeypatch.setattr(modules.os, "cpu_count", lambda: 16)
    monkeypatch.setattr(
        bench_take,
        "native",
        lambda **kw: SimpleNamespace(
            shadow_rows=SimpleNamespace(), depth2=SimpleNamespace()
        ),
    )
    patch = SimpleNamespace(n=object())
    closing = SimpleNamespace(n=object())
    cycle = SimpleNamespace(patch=patch, closing=closing)
    with pytest.raises(RuntimeError, match="failed seek"), modules.samples(cycle, 8):
        assert cycle.patch.fast_field
        assert cycle.closing.terrain_workers == 4
        assert cycle.closing.post is cycle.closing.growth
        raise RuntimeError("failed seek")
    assert cycle.patch is patch and cycle.closing is closing
    assert cycle.sample_pool is None
    assert not hasattr(patch, "post") and not hasattr(closing, "terrain_workers")


def test_preview_shares_whole_seconds_within_one_renderer(modules):
    from reed_spark import preview_frames

    levels = [0] * 5472
    assert preview_frames([0, 1, 2], levels) == list(range(72))
    assert preview_frames([226, 227], levels) == list(range(5424, 5472))
    for seconds in (
        [],
        [0, 2],
        [1, 1],
        [-1],
        [228],
        [37, 38],
        [127, 128],
        [197, 198],
        [221, 222],
        list(range(9)),
    ):
        with pytest.raises(ValueError):
            preview_frames(seconds, levels)
    assert len(preview_frames([130, 131], [3] * 5472)) == 48
    with pytest.raises(ValueError):
        preview_frames([130, 131, 132], [3] * 5472)


def test_cached_storm_worker_requires_matching_inputs_and_intact_bytes(
    modules, tmp_path, monkeypatch
):
    import storm_binary_cache as cache

    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "cache"
    monkeypatch.setenv("WW_PREVIEW_CACHE", str(folder))
    target = tmp_path / "resident"
    calls = []

    def compile_worker(command, **kwargs):
        calls.append(command)
        target.write_bytes(b"worker")

    monkeypatch.setattr(cache.subprocess, "run", compile_worker)
    monkeypatch.setattr(cache, "fingerprint", lambda cmd: cmd[0] * 64)

    def run(key):
        target.unlink(missing_ok=True)
        status = cache.build([key, str(target)], (856, 480))[1]
        assert target.read_bytes() == b"worker"
        return status

    assert run("a") == "miss"
    assert run("a") == "hit"
    assert run("b") == "miss"
    slot = next(folder.iterdir())
    slot.write_bytes(slot.read_bytes() + b"corrupt")
    assert run("b") == "miss"
    folder.chmod(0o755)
    assert run("b").startswith("bypass")
    assert len(calls) == 4


def test_storm_cache_never_assumes_unknown_inputs_are_unchanged(
    modules, monkeypatch, tmp_path
):
    import storm_binary_cache as cache

    def unavailable(command):
        raise OSError("Missing toolchain information")

    monkeypatch.setenv("WW_PREVIEW_CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(cache, "fingerprint", unavailable)
    calls = []
    monkeypatch.setattr(cache.subprocess, "run", lambda *a, **kw: calls.append(a))
    for _ in range(2):
        assert cache.build(["nvcc", "resident"], (856, 480))[1].startswith("bypass")
    assert len(calls) == 2


def test_preview_build_key_tracks_headers_flags_and_driver(
    modules, tmp_path, monkeypatch
):
    from pathlib import Path

    import storm_binary_cache as cache

    cuda = tmp_path / "cuda"
    for directory in ("bin", "nvvm/bin", "nvvm/libdevice", "lib64"):
        (cuda / directory).mkdir(parents=True)
    for name in ("bin/nvcc", "lib64/libcudart_static.a", "lib64/libcudadevrt.a"):
        (cuda / name).write_bytes(b"tool")
    tool = str(cuda / "bin/nvcc")
    monkeypatch.setattr(cache.shutil, "which", lambda _, **kwargs: tool)
    monkeypatch.setattr(
        cache,
        "Path",
        lambda p: cuda / "bin/nvcc" if p == "/var/lib/dpkg/status" else Path(p),
    )
    monkeypatch.setattr(cache.Path, "cwd", Path.cwd, raising=False)
    driver = ["gb10"]

    def output(args, **kwargs):
        if "-M" in args:
            return f"worker: {Path.cwd()}/resident.cu {Path.cwd()}/header.h"
        return driver[0] if args[0] == "nvidia-smi" else "v1"

    monkeypatch.setattr(cache.subprocess, "check_output", output)
    command = [tool, "-O3", "resident.cu", "-o", "resident"]
    keys = []
    for job in ("a", "b"):
        root = tmp_path / job
        (root / "scripts").mkdir(parents=True)
        monkeypatch.chdir(root)
        for path in (
            "resident.cu",
            "header.h",
            "scripts/storm_air.cuh",
            "scripts/storm_volume.c",
        ):
            Path(path).write_bytes(b"source")
        keys.append(cache.fingerprint(command))
    assert keys[0] == keys[1]
    assert cache.fingerprint([tool, "-O2", *command[2:]]) != keys[0]
    driver[0] = "updated"
    assert cache.fingerprint(command) != keys[0]
    driver[0] = "gb10"
    Path("header.h").write_bytes(b"changed")
    assert cache.fingerprint(command) != keys[0]
