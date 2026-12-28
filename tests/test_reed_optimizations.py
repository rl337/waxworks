"""Reed Bed optimisations must preserve geometry and delivery contracts."""

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.di import build_injector
from waxworks.environment.bumblebee import BeePose


def test_body_cache_tracks_only_relevant_articulation():
    bee = build_injector().inject(AssetActions).bumblebee(density=0.04)
    cache = {}
    first = list(bee.mesh(body_cache=cache))
    second = list(bee.mesh(BeePose(stroke=0.4), body_cache=cache))
    assert len(cache) == len(bee.body)
    assert all(first[i] is second[i] for i in cache)
    for pose in [BeePose(nod=0.1), BeePose(curl=0.2), BeePose()]:
        for a, b in zip(bee.mesh(pose), bee.mesh(pose, body_cache=cache), strict=True):
            assert a.name == b.name
            for field in ("triangles", "colors", "normals"):
                np.testing.assert_array_equal(getattr(a, field), getattr(b, field))


def test_session_bounds_and_duplicate_times():
    from scripts.storm_cuda import StormCuda

    device = StormCuda.__new__(StormCuda)
    device.uhd = True
    device.session_size = 8
    device.shared = b""
    device.records = {}
    data = np.zeros(1, "f")

    def capture(t):
        device.capture(data, data, b"", None, t, 432, data)

    capture(0)
    with pytest.raises(ValueError, match="Duplicate"):
        capture(0)
    for t in range(1, 8):
        capture(t)
    with pytest.raises(ValueError, match="full"):
        capture(8)


def test_failed_tile_job_preserves_cpu_surfaces(monkeypatch):
    import struct
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_take import V, View, native

    from waxworks.rendering.coverage import CudaCoverage

    raster = build_injector().inject(CudaCoverage)
    rgb = np.zeros((16, 16, 3), "f")
    depth = np.full((16, 16), 100, "f")
    view = View(
        w=16,
        h=16,
        right=V(1, 0, 0),
        up=V(0, 1, 0),
        front=V(0, 0, 1),
        f=4,
        rgb=rgb.ctypes.data,
        depth=depth.ctypes.data,
    )

    def reject(host, packet, count, budget):
        assert struct.unpack("<4i", packet[:16]) == (1, 1, 1, 0)
        raise RuntimeError("rejected")

    monkeypatch.setattr(raster, "execute", reject)
    with pytest.raises(RuntimeError, match="rejected"):
        raster.draw(
            "test",
            native(coverage=True),
            view,
            [[-1, -1, 1], [1, -1, 1], [0, 1, 1]],
            [1, 1, 1],
            trans=0.4,
        )
    assert not rgb.any()
    assert (depth == 100).all()


def test_storm_local_cuda_is_explicit():
    from scripts.storm_cuda import StormCuda

    graph = build_injector()
    with pytest.raises(ValueError):
        StormCuda(graph, None)
    with pytest.raises(ValueError):
        StormCuda(graph, "remote", local_cuda=True)
    assert StormCuda(graph, None, local_cuda=True).policy.target.host is None


def test_spark_worker_replays_exposures_and_measures_before_encoding(
    tmp_path, monkeypatch
):
    from pathlib import Path
    from types import SimpleNamespace

    from PIL import Image

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_draft
    import reed_exposure
    import reed_production
    import reed_worker

    def schedule(levels, frames, deliver, *, local_cuda, session_size):
        assert local_cuda and session_size == 8
        return deliver(
            SimpleNamespace(
                inputs={},
                storm_frames=lambda fs: [np.full((2, 2, 3), f, dtype="u1") for f in fs],
            )
        )

    def encode(second, images, *, path, expected):
        assert [int(x[0, 0, 0]) for x in images] == [1, 2]
        assert expected == 2

    monkeypatch.setattr(reed_draft, "encode", encode)
    monkeypatch.setattr(reed_exposure, "load_plan", lambda: [0, 1, 2])
    monkeypatch.setattr(reed_production, "with_cycle", schedule)
    monkeypatch.setattr(reed_worker.subprocess, "run", lambda *args, **kwargs: None)
    for i in [1, 2]:
        Image.new("RGB", (2, 2), (1, 1, 1)).save(tmp_path / f"ref-{i}.png")
    results = reed_worker.render([1, 2], tmp_path, local_cuda=True)
    assert all(r["growth_passes"] == [] for r in results["rows"])
    assert [r["changed"] for r in results["rows"]] == [0, 4]
    assert [r["samples"] for r in results["rows"]] == [2, 4]


def test_spark_schedule_keeps_shutter_plan_bounded():
    from scripts.reed_spark import schedule

    levels = [1] * (228 * 24)
    assert schedule(16, levels) == [384, 385, 386, 387]
    assert schedule(123, levels) == [2964, 2965]
    assert schedule(153, levels) == [3684, 3685]
    assert schedule(37, levels, True) == list(range(888, 912))
    levels[0] = 2
    assert schedule(38, levels, True) == list(range(912, 936))
    for second in (0, -1, 128, 228):
        with pytest.raises(ValueError):
            schedule(second, levels, True)


def test_draba_temporal_matches_every_organ_after_random_seeks():
    from functools import partial

    from waxworks.environment.draba_temporal import DrabaLeaves
    from waxworks.environment.spring_draba import draba

    model = DrabaLeaves()
    leaves = partial(model.generate, model.transform.evaluate)
    for age in [0, 4, 10, 6.9, 19.2, 23, 1.42, 4]:
        a = draba(np.random.default_rng(22), 53, age)
        b = draba(np.random.default_rng(22), 53, age, leaves=leaves)
        for left, right in zip(a, b, strict=True):
            assert left[0] == right[0]
            for x, y in zip(left[1:], right[1:], strict=True):
                np.testing.assert_array_equal(x, y)


def test_temporal_visibility_control_restores_binding(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_temporal import visible_pixels

    class Take:
        temporal_leaves = "initial"

        def frame(self, t):
            assert t == 1.5
            image = np.zeros((3, 3, 3), "u1")
            if self.temporal_leaves is None:
                image[0, 1, :] = 1
            return image

    take = Take()
    assert visible_pixels(take, 1.5) == 1
    assert take.temporal_leaves == "initial"


def test_profile_resolves_production_boundaries_and_releases_on_failure(monkeypatch):
    import sys
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_take import Take
    from reed_profile import track

    m = sys.monitoring
    if m.get_tool(m.PROFILER_ID) is not None:
        pytest.skip("Another profiler owns the process")
    with pytest.raises(RuntimeError, match="abort"), track(Take.frame):
        raise RuntimeError("abort")
    assert m.get_tool(m.PROFILER_ID) is None
    assert not m.get_local_events(m.PROFILER_ID, Take.frame.__code__)


def test_growth_parallel_passes_match_reference(monkeypatch):
    import ctypes as ct
    from pathlib import Path
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_take import V, View, native
    from reed_growth import acceleration

    rng = np.random.default_rng(64)
    take = SimpleNamespace()
    h, w = 205, 83
    depth = rng.uniform(5, 10, (h * 2, w * 2)).astype("f")
    depth[::4, :2] = 1e8
    original = native()
    with acceleration(take, ("shadow", "post")):
        engine = take.growth
        z = engine.depth(depth)
        np.testing.assert_array_equal(z, depth.reshape(h, 2, w, 2).min((1, 3)))
        view = View(
            w=w,
            h=h,
            f=175,
            right=V(1, 0, 0),
            up=V(0, 1, 0),
            front=V(0, 0, 1),
            sun=V(0.6, 0.8, 0),
            depth=z.ctypes.data,
        )
        expected = np.zeros_like(z)
        original.shadows(ct.byref(view), expected.ctypes.data)
        actual = np.zeros_like(z)
        engine.shadows(view, actual, z)
        np.testing.assert_array_equal(actual, expected)
        rgb = rng.random((h, w, 3), dtype="f")
        noise = rng.normal(0, 0.004, (h, w)).astype("f")
        light = rgb * 1.32
        excess = np.maximum(light - 0.54, 0)
        light -= excess**2 / (excess + 0.52)
        frame = np.uint8(
            255 * np.clip(np.clip(light, 0, 1) ** 0.455 + noise[..., None], 0, 1)
        )
        np.testing.assert_array_equal(engine.tone(rgb, noise), frame)
        blur = rng.random((h, w), dtype="f")
        b = blur[..., None]
        np.testing.assert_array_equal(
            engine.focus(frame, frame[::-1], blur),
            np.uint8(frame * (1 - b) + frame[::-1] * b),
        )
    assert take.growth is None


def test_parallel_sample_ownership_and_seek(monkeypatch):
    from pathlib import Path
    from threading import Barrier

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_exposure import DELIVERY
    from reed_growth import acceleration

    barrier = Barrier(4)

    def colour(t):
        return np.full((1, 1, 3), int(t * 2000) % 256, "u1")

    class Take:
        view = None

        def frame(self, t):
            self.view = t
            barrier.wait(timeout=5)
            assert self.view == t
            return colour(t)

    take = Take()
    with acceleration(take, ("parallel",)):
        for f in (2964, 2604, 2964):
            np.testing.assert_array_equal(
                take.growth.expose(f, 2), DELIVERY.expose(colour, f, 2)
            )
            assert take.view is None


def test_growth_delivery_is_bounded_and_has_serial_control(monkeypatch):
    import platform
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_growth as g

    monkeypatch.delenv("WAXWORKS_REED_SERIAL", raising=False)
    monkeypatch.setattr(g.sys, "platform", "linux")
    monkeypatch.setattr(platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(g.os, "cpu_count", lambda: 16)
    caps = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": 2**25}
    monkeypatch.setattr(g.os, "sysconf", caps.__getitem__)
    assert g.delivery_passes() == ("shadow", "post", "parallel")
    monkeypatch.setenv("WAXWORKS_REED_SERIAL", "1")
    assert g.delivery_passes() == ()
    monkeypatch.delenv("WAXWORKS_REED_SERIAL")
    caps["SC_PHYS_PAGES"] = 2**22
    assert g.delivery_passes() == ()


def test_native_tuft_binding_two_species(monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_growth import acceleration

    sites = np.zeros((2, 10), "f")
    sites[:, 3] = [2, 3]
    sites[:, 5] = [2, 10]
    take = SimpleNamespace(sites=sites)
    with acceleration(take, ("grass", "clock")):
        evaluate = take.growth.clock
        first = evaluate([[5]])[0]
        assert first.shape == (2, 24)
        assert 0 < first[0, 8] < 1 and first[1, 8] == 0
        mature = evaluate([[100]])[0]
        np.testing.assert_equal(mature[:, 8:16], np.ones((2, 8)))
        np.testing.assert_allclose(mature[:, 17], [0.4, 1.55])
        np.testing.assert_equal(first, evaluate([[5]])[0])


def test_resident_schedule_only_shares_compatible_scenes():
    from scripts.reed_spark import batch

    levels = [0] * (228 * 24)
    assert batch([70, 62], levels) == [1692, 1693, 1500, 1501]
    assert batch([62, 70], levels, True) == list(range(1488, 1512)) + list(
        range(1680, 1704)
    )
    for invalid in ([], [62, 62], [37, 38], [127, 128], [197, 198], [228]):
        with pytest.raises(ValueError):
            batch(invalid, levels)
    levels[1500] = 1
    with pytest.raises(ValueError):
        batch([62, 70], levels, True)


def test_resident_transport_validates_all_boundaries():
    from scripts.reed_spark import unpack

    frames = [1500, 1501, 1692, 1693]
    header = b"0000ftyp"
    blob = header + b"a" + header + b"bb"
    report = dict(
        rows=[dict(frame=f) for f in frames],
        segments=[
            dict(second=62, count=2, bytes=9),
            dict(second=70, count=2, bytes=10),
        ],
    )
    assert unpack(report, blob, frames) == {
        "take-062.mp4": header + b"a",
        "take-070.mp4": header + b"bb",
    }
    for bad in [blob[:-1], blob + b"x", blob.replace(b"ftyp", b"bad!")]:
        with pytest.raises(ValueError):
            unpack(report, bad, frames)
    report["segments"].reverse()
    with pytest.raises(ValueError):
        unpack(report, blob, frames)


def test_resident_cycle_opens_once_and_closes_on_second_encoder_failure(
    tmp_path, monkeypatch
):
    from pathlib import Path
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_draft
    import reed_exposure
    import reed_production
    import reed_worker

    events = []

    def schedule(levels, frames, deliver, **options):
        events.append("open")
        try:
            return deliver(
                SimpleNamespace(inputs={}, stats={}, frame=lambda f: np.array([f]))
            )
        finally:
            events.append("closed")

    def encode(second, images, *, path, expected):
        events.append((path.name, [int(im[0]) for im in images], expected))
        if second == 70:
            raise RuntimeError("encoder")

    monkeypatch.setattr(reed_exposure, "load_plan", lambda: [0] * 5472)
    monkeypatch.setattr(reed_production, "with_cycle", schedule)
    monkeypatch.setattr(reed_draft, "encode", encode)
    with pytest.raises(RuntimeError, match="encoder"):
        reed_worker.render([1500, 1501, 1692, 1693], tmp_path, local_cuda=False)
    assert events == [
        "open",
        ("take-062.mp4", [1500, 1501], 2),
        ("take-070.mp4", [1692, 1693], 2),
        "closed",
    ]


def test_review_clips_resume_from_last_missing_second(tmp_path, monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_draft
    import reed_exposure
    import reed_production

    monkeypatch.chdir(tmp_path)
    plate = tmp_path / reed_draft.STORM_PLATE
    plate.write_bytes(b"plate")
    monkeypatch.setattr(reed_exposure, "ROOT", tmp_path)
    monkeypatch.setattr(reed_exposure, "DIRECTORY", tmp_path)
    monkeypatch.setattr(reed_exposure, "detect", lambda: [0] * 5472)
    events = []

    def schedule(values, frames, deliver, session_size):
        return deliver(SimpleNamespace(frame=lambda f: f))

    def encode(s, images, path):
        assert list(images) == list(range(s * 24, (s + 1) * 24))
        path.touch()
        events.append(s)

    def join(seconds, name, folder):
        assert all((folder / reed_draft.segment(s).name).exists() for s in seconds)
        events.append(name)

    monkeypatch.setattr(reed_production, "with_cycle", schedule)
    monkeypatch.setattr(reed_draft, "encode", encode)
    monkeypatch.setattr(reed_draft, "join", join)
    selected = list(range(45, 55)) + list(range(118, 128))
    reed_exposure.motion(selected)
    assert events == selected[:10] + ["review-045-4k"] + selected[10:] + [
        "review-118-4k"
    ]
    events.clear()
    next(tmp_path.glob("*/take-049.mp4")).unlink()
    reed_exposure.motion(selected)
    assert events == ["review-118-4k", 49, "review-045-4k"]
    assert not list(reed_exposure.review_ranges(range(228)))


def test_worn_landmark_normals_follow_scaled_faces_and_ignore_translation(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_take import landmark_normals

    faces = np.array(
        [[[0, 0, 0], [2, 0, 0], [0, 1, 0]], [[0, 0, 0], [0, 0, 2], [2, 0, 0]]],
        dtype=float,
    )
    normals = landmark_normals(faces)
    assert normals.dtype == np.int8
    np.testing.assert_array_equal(normals, landmark_normals(faces + [4, -3, 7]))
    np.testing.assert_array_equal(normals[0, 0], normals[1, 0])
    np.testing.assert_array_equal(normals[0, 0], [0, 114, 57])
    np.testing.assert_array_equal(normals[0, 2], [0, 0, 127])
