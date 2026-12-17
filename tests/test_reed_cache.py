"""EXR transport integrity, coverage scheduling and mixed playback."""

import json

import numpy as np
import pytest

from scripts import reed_cache as cache
from scripts import reed_idle as idle


def test_uncovered_before_minimum_then_hd_and_uhd():
    ready = {h: {} for h in cache.WIDTH}
    levels = [0] * 72
    clips = {0: "old"}
    stills = dict.fromkeys(range(24, 48))

    def next_job():
        return cache.plan(ready, clips, stills, levels, idle.choose)

    assert next_job() == (480, [2], 48)
    ready[1080][71] = "scene-linear"
    assert next_job() == (480, [2], 49)
    ready[480].update(dict.fromkeys(range(48, 72)))
    assert next_job() == (480, [0, 1], 72)
    ready[480].update(dict.fromkeys(range(48)))
    assert next_job() == (1080, [0, 1, 2], 72)
    ready[1080].update(ready[480])
    assert next_job() == (2160, [0, 1, 2], 72)
    ready[2160].update(ready[480])
    assert next_job() == (None, [], 72)


def test_half_float_roundtrip_and_mixed_review(tmp_path, monkeypatch):
    pytest.importorskip("OpenEXR")
    monkeypatch.syspath_prepend(str(idle.ROOT / "scripts"))
    import cv2
    from reed_exposure import integrate

    a = np.full((480, 856, 3), 3.5, "f")
    rgb = integrate([a, np.zeros_like(a)], 2)
    assert rgb.max() == 1.75
    data = rgb.astype("<f2").tobytes()
    rows = [dict(frame=1, source="scene-linear", pixel_hash=cache.digest(data))]
    body = json.dumps(dict(rows=rows, segments=[dict(bytes=4)])).encode() + b"\nclip"
    envelope = cache.digest(body).encode() + b"  output\n" + body
    p = tmp_path / "wire"
    for bad in (data[:-1], bytes(len(data))):
        p.write_bytes(envelope + bad)
        with p.open("rb") as stream, pytest.raises(ValueError):
            cache.receive(stream, 5000, [1], tmp_path, 480)
    p.write_bytes(envelope + data)
    with p.open("rb") as stream:
        cache.receive(stream, 5000, [1], tmp_path, 480)
    root = tmp_path / "preview"
    dest = root / "new" / "480p"
    cache.install(tmp_path, dest, rows, 480, idle.atomic)
    assert cache.inventory(dest, 480) == {1: "scene-linear"}
    quality = tmp_path / "quality"
    quality.mkdir()
    still = quality / "000000.png"
    assert cv2.imwrite(str(still), np.zeros((480, 856, 3), "u1"))
    idle.atomic(
        root / "new" / "legacy.json",
        dict(key="a" * 64, stills={still.name: cache.digest(still.read_bytes())}),
    )
    video = cache.assemble(root, "new", idle.cached, 480, 0, 2)
    cap = cv2.VideoCapture(str(video))
    try:
        assert cap.read()[1].mean() < 5
        assert cap.read()[1].mean() > 200
    finally:
        cap.release()
    (dest / "000001.exr").write_bytes(b"broken")
    assert not cache.inventory(dest, 480)


def test_archive_marks_display_only_frames_and_keeps_original_preview(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(idle.ROOT / "scripts"))
    import reed_draft
    import reed_exposure
    import reed_production
    import reed_worker

    frame = np.array([[[0, 128, 255]]], dtype="u1")
    cycle = SimpleNamespace(inputs={}, storm_frames=lambda frames: [frame])
    monkeypatch.setattr(reed_exposure, "load_plan", lambda: [0] * 5472)
    monkeypatch.setattr(
        reed_production, "with_cycle", lambda levels, frames, work, **kw: work(cycle)
    )
    displayed = []
    monkeypatch.setattr(
        reed_draft, "encode", lambda sec, images, **kw: displayed.extend(images)
    )
    stats = reed_worker.render(
        [0], tmp_path, local_cuda=False, preview=True, archive=True
    )
    assert stats["rows"][0]["source"] == "sdr-derived"
    assert np.array_equal(displayed[0], frame)
    raw = np.fromfile(tmp_path / "pixels", dtype="<f2")
    assert np.allclose(raw, [0, (128 / 255) ** (1 / 0.455), 1], atol=0.0002)


def test_revisions_keep_stale_coverage_and_prioritise_holes(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(idle.ROOT / "scripts"))
    from reed_revisions import mark, scan

    def install(height, epoch):
        (tmp_path / "000048.exr").write_bytes(b"test")
        cache.install(
            tmp_path,
            tmp_path / f"{height}p",
            [dict(frame=48, source="scene-linear")],
            height,
            idle.atomic,
            epoch,
        )

    install(2160, 0)
    assert mark(tmp_path, 48, 49, None, idle.atomic) == 1
    available, current, satisfied, dirty = scan(tmp_path)
    assert 48 in available[2160] and 48 not in current[2160]
    assert all(frames == {48} for frames in dirty.values())

    def job(clips):
        return cache.plan(available, clips, {}, [0] * 96, idle.choose, satisfied, dirty)

    assert job({0, 1, 2}) == (480, [3], 72)
    assert job({0, 1, 2, 3}) == (480, [2], 96)
    install(1080, 1)
    _, current, satisfied, dirty = scan(tmp_path)
    assert 48 in current[1080] and 48 not in current[2160]
    assert dirty == {480: set(), 1080: set(), 2160: {48}}
    install(2160, 1)
    assert all(48 in frames for frames in scan(tmp_path)[2].values())
    mark(tmp_path, 48, 49, 480, idle.atomic)
    assert scan(tmp_path)[3] == {480: {48}, 1080: set(), 2160: set()}
    for bounds in [(-1, 1), (2, 2), (0, 5473)]:
        with pytest.raises(ValueError):
            mark(tmp_path, *bounds, None, idle.atomic)


def test_foreground_and_idle_share_publication_across_intervening_edit(
    tmp_path, monkeypatch
):
    from threading import Event

    monkeypatch.syspath_prepend(str(idle.ROOT / "scripts"))
    import reed_draft
    import reed_exposure
    import reed_spark
    from reed_revisions import mark, scan

    write_atomic = idle.atomic
    root = tmp_path / "test"
    monkeypatch.setattr(idle, "CACHE", tmp_path)
    monkeypatch.setattr(idle, "fingerprint", lambda: "test")
    monkeypatch.setattr(reed_exposure, "load_plan", lambda: [0] * 48)

    def run(seconds, *, preview, preview_height, idle, notify, archive):
        assert preview and preview_height == 480
        rows = []
        for s in seconds:
            name = "trial.mp4" if len(seconds) == 1 else f"take-{s:03d}.mp4"
            reed_draft.encode(
                s,
                (np.zeros((480, 856, 3), "u1") for _ in range(24)),
                path=tmp_path / name,
                size=(856, 480),
            )
            for f in range(s * 24, s * 24 + 24):
                (archive / f"{f:06d}.exr").write_bytes(b"sample")
                rows.append(dict(frame=f, sha="hash", source="scene-linear"))
        if len(seconds) == 2:
            mark(root, 3, 4, None, write_atomic)
        return tmp_path, dict(rows=rows)

    monkeypatch.setattr(reed_spark, "run", run)
    assert idle.render_shared("test", 480, [0, 1], Event()) == [1]
    assert idle.cached(root / "480p") == {1}
    assert scan(root)[3][480] == {3}
    idle.foreground([0], 480)
    assert idle.cached(root / "480p") == {0, 1}
    assert not scan(root)[3][480]
    assert scan(root)[3][1080] == {3}
    assert idle.ReedPreview().next_height() == 1080


def test_review_mark_uses_source_resolution_and_stays_in_corner(monkeypatch):
    import cv2

    labels = []
    draw = cv2.putText

    def capture(image, text, *args):
        labels.append(text)
        return draw(image, text, *args)

    monkeypatch.setattr(cv2, "putText", capture)
    frame = np.full((1080, 1920, 3), 128, "u1")
    cache.review_mark(frame, 480, "EXR SDR-derived", stale=True)
    assert labels == ["480p  |  EXR SDR-derived  |  UPSCALED  |  STALE"]
    assert np.all(frame[:960] == 128) and np.all(frame[:, :800] == 128)
    assert np.any(frame[960:, 800:] != 128)
    cache.review_mark(frame, 2160, "EXR linear")
    assert labels[-1] == "2160p  |  EXR linear"
