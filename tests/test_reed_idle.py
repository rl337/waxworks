"""Idle preview scheduling, cancellation and cache integrity."""

import hashlib
import json
import subprocess

from scripts import reed_idle as idle


def test_chunks_follow_clock_and_skip_cached_holes():
    levels = [0] * 5472
    assert idle.choose(set(range(228)), levels) == list(range(8))
    assert idle.choose({4, 5, 7}, levels) == [4, 5]
    for boundary in (38, 128, 198, 222):
        assert idle.choose({boundary - 1, boundary}, levels) == [boundary - 1]
    assert idle.choose({80, 81, 82}, [3] * 5472) == [80, 81]
    assert idle.choose({227}, levels) == [227]


def test_idle_lease_terminates_active_group_on_eof(tmp_path):
    marker = tmp_path / "started"
    cmd = idle.leased_worker(f"touch {marker}; echo ready; sleep 90", 3)
    with subprocess.Popen(
        ["bash", "-c", cmd], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        p.stdin.write(b"abc")
        p.stdin.flush()
        assert p.stdout.readline() == b"ready\n"
        assert marker.exists()
        p.stdin.close()
        assert p.wait(timeout=3) == 125


def test_foreground_priority_and_pause(monkeypatch, tmp_path):
    switch = tmp_path / "enabled"
    monkeypatch.setattr(idle, "QUEUE", tmp_path)
    monkeypatch.setattr(idle, "ENABLED", switch)
    priority = idle.Priority()
    assert priority.is_set()
    switch.touch()
    idle.enqueue()
    idle.enqueue()
    assert len(list((tmp_path / "pending").glob("*.json"))) == 1
    assert not priority.is_set()
    (tmp_path / "pending" / "foreground.json").touch()
    assert priority.is_set()


def test_partial_or_broken_segments_never_count(tmp_path):
    path = tmp_path / "take-003.mp4"
    path.write_bytes(b"clip")
    assert not idle.cached(tmp_path)
    row = {
        "second": 3,
        "frames": ["hash"] * 24,
        "sha256": hashlib.sha256(b"clip").hexdigest(),
    }
    path.with_suffix(".json").write_text(json.dumps(row))
    assert idle.cached(tmp_path) == {3}
    path.write_bytes(b"damaged")
    assert not idle.cached(tmp_path)
    path.with_suffix(".json").write_text("{")
    assert not idle.cached(tmp_path)


def test_lower_tier_always_wins_and_complete_is_idle():
    levels = [0] * 5472
    all_seconds = set(range(228))
    ready = {480: all_seconds - {227}, 1080: set()}
    assert idle.schedule(ready, levels) == (480, [227])
    ready[480].add(227)
    assert idle.schedule(ready, levels) == (1080, list(range(8)))
    ready[1080].update(all_seconds)
    assert idle.schedule(ready, levels) == (None, [])
    ready[480].remove(12)
    assert idle.schedule(ready, levels) == (480, [12])
    assert idle.choose({0, 1}, [3] * 5472, 1080) == [0]


def test_hd_worker_encode_publish_and_frame_selection(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import cv2
    import numpy as np
    import pytest

    monkeypatch.syspath_prepend(str(idle.ROOT / "scripts"))
    import reed_exposure
    import reed_production
    import reed_worker

    def schedule(levels, frames, deliver, *, local_cuda, session_size, output_size):
        assert output_size == (1920, 1080)

        def frames_for_second(indices):
            return [np.full((1080, 1920, 3), 5 * (i - 24), dtype="u1") for i in indices]

        return deliver(SimpleNamespace(inputs={}, storm_frames=frames_for_second))

    monkeypatch.setattr(reed_exposure, "load_plan", lambda: [0] * 5472)
    monkeypatch.setattr(reed_production, "with_cycle", schedule)
    monkeypatch.setattr(idle, "CACHE", tmp_path / "cache")
    report = reed_worker.render(
        list(range(24, 48)),
        tmp_path,
        local_cuda=False,
        preview=True,
        preview_height=1080,
    )
    (tmp_path / "take-001.mp4").rename(tmp_path / "trial.mp4")
    priority = SimpleNamespace(is_set=lambda: False)
    hd = idle.tier_folder("test", 1080)
    low = idle.tier_folder("test", 480)
    with pytest.raises(ValueError, match="Incomplete preview"):
        idle.publish(low, [1], (tmp_path, report), priority, 480)
    idle.publish(hd, [1], (tmp_path, report), priority, 1080)
    assert idle.cached(hd) == {1} and not idle.cached(low)
    for index in (24, 35, 47):
        image = cv2.imread(str(idle.inspect_frame(hd, index, 1080)))
        assert image.shape == (1080, 1920, 3)
        assert abs(float(image.mean()) - 5 * (index - 24)) < 3
    assert idle.playback(hd, 1).exists()


def test_project_rotation_and_global_tiers(tmp_path):
    from scripts.preview_queue import select
    from waxworks.di import ProjectConfigs
    from waxworks.production.manager import ProductionManager
    from waxworks.production.project import ProductionWorkspace

    manager = ProductionManager(ProductionWorkspace(tmp_path))
    configs = ProjectConfigs(manager)
    for ident, height in (("alpha", 1080), ("beta", 480), ("gamma", 480)):
        manager.create(ident, ident, "Mina", "public" if ident == "beta" else "private", "film")
        path = manager.source(ident, "project_config.py")
        path.write_text(path.read_text() + f"""
    def get_timeline_renderer_class(self):
        return Timeline

from waxworks.di import TimelineRenderer
class Timeline(TimelineRenderer):
    project_id = '{ident}'
    def command(self):
        raise AssertionError
    def idle_preview(self):
        return self
    def next_height(self):
        return {height}
""")
    manager.create("unsupported", "No timeline", "Mina", kind="film")
    ident, _, report = select(manager, configs, "")
    assert ident == "beta", report
    assert report["unsupported"] == "No timeline renderer"
    assert select(manager, configs, "beta")[0] == "gamma"
    assert select(manager, configs, "gamma")[0] == "beta"
    manager.set_active("beta", False)
    manager.set_active("gamma", False)
    assert select(manager, configs, "beta")[0] == "alpha"


def test_queue_edits_keep_render_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(idle, "ROOT", tmp_path)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    queue = scripts / "preview_queue.py"
    queue.write_text("slot = 'spark'")
    assert idle._render_input(queue) is None
    worker = scripts / "reed_idle.py"
    worker.write_text("class Priority: pass\nclass ReedPreview: pass\ndef render_shared(): return 480")
    original = idle._render_input(worker)
    worker.write_text(
        "class Priority: enabled = True\nclass ReedPreview: preview_slot = 'spark'\n"
        "def enqueue(): pass\ndef render_shared(): return 480"
    )
    assert idle._render_input(worker) == original
    worker.write_text("def render_shared(): return 1080")
    assert idle._render_input(worker) != original
    other = tmp_path / "preview_queue.py"
    other.write_bytes(b"project input")
    assert idle._render_input(other) == b"project input"


def test_automatic_preview_ceiling_preserves_lower_tiers(tmp_path):
    from scripts.preview_queue import select
    from waxworks.di import ProjectConfigs
    from waxworks.production.manager import ProductionManager
    from waxworks.production.project import ProductionWorkspace

    manager = ProductionManager(ProductionWorkspace(tmp_path))
    configs = ProjectConfigs(manager)
    for ident, height in (("low", 480), ("hd", 1080), ("uhd", 2160)):
        manager.create(ident, ident, "Mina", kind="film")
        path = manager.source(ident, "project_config.py")
        path.write_text(path.read_text() + f'''
    def get_timeline_renderer_class(self):
        return Timeline

from waxworks.di import TimelineRenderer
class Timeline(TimelineRenderer):
    project_id = {ident!r}
    def command(self):
        raise AssertionError("No render should be launched during selection")
    def idle_preview(self):
        return self
    def next_height(self):
        return {height}
    def render_batch(self, stop):
        raise AssertionError("UHD must never render automatically")
''')
    ident, _, report = select(manager, configs, "")
    assert ident == "low"
    assert report["uhd"] == "Paused by preview policy: 2160p exceeds 1080p"
    manager.set_active("low", False)
    assert select(manager, configs, "low")[0] == "hd"
    manager.set_active("hd", False)
    ident, adapter, report = select(manager, configs, "hd")
    assert ident is None and adapter is None
    assert "Paused by preview policy" in report["uhd"]
