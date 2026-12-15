"""Exercise production frame selection without a GPU or private project."""

import json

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
