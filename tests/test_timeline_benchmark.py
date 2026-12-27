"""Exercise production frame selection without a GPU or private project."""

import json
from pathlib import Path

import pytest

from waxworks.actions.frames import FrameActions
from waxworks.di import build_injector


def test_absolute_frames_use_production_receipts(tmp_path):
    image = pytest.importorskip("PIL.Image")
    actions = build_injector().inject(FrameActions)
    calls = []

    def render(frame):
        calls.append(frame)
        return image.new("RGB", (2, 1), (frame, 0, 0))

    def validate(path):
        with image.open(path) as png:
            png.load()
            assert png.size == (2, 1)

    identity = {"project": "another-film", "fps": 30}
    out = tmp_path / "bench"
    rows = actions.benchmark(
        out,
        identity,
        validate,
        {"normal": render},
        [17, 0, 5],
        frame_count=18,
        passes=2,
    )
    assert calls == [17, 17, 0, 5, 17, 0, 5]
    assert [r["frame"] for r in rows] == calls[1:]
    assert all(r["frame_seconds"] >= r["render_seconds"] >= 0 for r in rows)
    assert json.loads((out / "benchmark.json").read_text())["frames"] == [17, 0, 5]
    film = actions.open(tmp_path / "film", identity, validate)
    film.render(17, render)
    assert (
        film.checkpoints.path(17).read_bytes()
        == (out / "normal/frames/000017.png").read_bytes()
    )
    assert len((out / "frames.jsonl").read_text().splitlines()) == 6


@pytest.mark.parametrize("selection", [[], [1, 1], [-1], [18], [False], [2.5]])
def test_invalid_selection_before_warmup(tmp_path, selection):
    with pytest.raises(ValueError):
        FrameActions().benchmark(
            tmp_path / "trial",
            {},
            pytest.fail,
            {"a": pytest.fail},
            selection,
            frame_count=18,
        )
    assert not (tmp_path / "trial").exists()


def test_one_scene_one_renderer_two_schedules(tmp_path):
    from waxworks.production.frame_scene import FrameScene

    image = pytest.importorskip("PIL.Image")
    calls = []

    def render_frame(frame):
        calls.append(frame)
        return image.new("RGB", (4, 4), (frame, 0, 0))

    def validate(path):
        with image.open(path) as png:
            png.verify()

    scene = FrameScene(
        {"project": "film"}, 8, validate, {"selected": render_frame}, "selected"
    )
    actions = build_injector().inject(FrameActions)
    ordinary = actions.render(tmp_path / "film", scene, [7, 0])
    assert calls == [7, 0]
    calls.clear()
    measured = actions.render(tmp_path / "study", scene, [7, 0], benchmark=True)
    assert calls == [7] + [7, 0] * 4
    assert [r["pixel_sha256"] for r in measured] == [
        r["pixel_sha256"] for r in ordinary
    ] * 4
    assert (tmp_path / "film/render.json").exists()
    assert (tmp_path / "study/benchmark.json").exists()


@pytest.mark.parametrize(
    "ident,frames", [("first-light", [0]), ("riverbed-resonance", [103, 0])]
)
def test_project_worker_and_quality_match_between_modes(ident, frames):
    from waxworks.di import ProjectConfigs, TimelineRenderer

    configs = build_injector().inject(ProjectConfigs)
    folders = {"first-light": "001_tasklight", "riverbed-resonance": "rain_cave"}
    rows = configs.manager.discover()
    present = any(
        r.get("id") == ident or Path(r["path"]).name == folders[ident] for r in rows
    )
    if not present:
        pytest.skip(f"Optional production checkout unavailable: {ident}")
    graph = configs.injector(ident)
    renderer = graph.inject(TimelineRenderer)
    script, ordinary = renderer.render("sample", frames)
    worker, measured = renderer.render("sample", frames, benchmark=True)
    assert script == worker and script.is_file()
    assert "--benchmark" not in ordinary
    measured.remove("--benchmark")
    output = ordinary.index("--output") + 1
    assert "/renders/" in ordinary[output] and "/benchmarks/" in measured[output]
    measured[output] = ordinary[output]
    assert measured == ordinary
    with pytest.raises(ValueError):
        renderer.render("sample", [renderer.frame_count])


@pytest.mark.parametrize(
    "ident,frames,quality,radius",
    [
        ("short-take", [0], "review", 1.75),
        ("long-take", [103, 0], "final", 0.625),
    ],
)
def test_isolated_project_keeps_worker_and_nondefault_quality_across_schedules(
    tmp_path, ident, frames, quality, radius
):
    from waxworks.di import ProjectConfigs, TimelineRenderer, WaxworksConfig
    from waxworks.production.manager import ProductionManager

    host = build_injector(WaxworksConfig(workspace=tmp_path))
    manager = host.inject(ProductionManager)
    manager.create(ident, "Neutral mesh command fixture", "Test author")
    source = manager.source(ident)
    (source / "source/worker.py").write_text(
        "from waxworks.models import UVSphere\ndef model(radius):\n    return UVSphere(radius).mesh(12)\n"
    )
    (source / "project_config.py").write_text(f"""
from waxworks.di import ProjectConfig as Base, ProjectConfig as ActiveConfig, TimelineRenderer
from waxworks.production.manager import ProductionManager
from waxworks.rendering.python_renderer import PythonRenderer
class FixtureTimeline(TimelineRenderer):
    project_id = {ident!r}
    frame_count = 200
    def __init__(self, manager: ProductionManager, config: ActiveConfig):
        self.manager, self.config = manager, config
    def command(self):
        worker = self.manager.source(self.project_id, 'source/worker.py')
        return worker, ['--quality', self.config.quality, '--radius-m', str(self.config.radius)]
class ProjectConfig(Base):
    quality = {quality!r}
    radius = {radius!r}
    def get_renderer_class(self): return PythonRenderer
    def get_timeline_renderer_class(self): return FixtureTimeline
""")
    renderer = host.inject(ProjectConfigs).injector(ident).inject(TimelineRenderer)
    worker, normal = renderer.render("sample", frames)
    other, measured = renderer.render("sample", frames, benchmark=True)
    assert worker == other == source / "source/worker.py"
    assert (
        normal[:4] == measured[:4] == ["--quality", quality, "--radius-m", str(radius)]
    )
    assert normal[normal.index("--selected-frames") + 1 :] == list(map(str, frames))
    assert measured[measured.index("--selected-frames") + 1 :] == list(map(str, frames))
    measured.remove("--benchmark")
    output = normal.index("--output") + 1
    assert (
        Path(normal[output])
        == tmp_path / "build/productions" / ident / "renders/sample"
    )
    assert (
        Path(measured[output])
        == tmp_path / "build/productions" / ident / "benchmarks/sample"
    )
    measured[output] = normal[output]
    assert measured == normal
    with pytest.raises(ValueError):
        renderer.render("sample", [200])
