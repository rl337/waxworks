"""Regression tests for comparing timed hybrid renders."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def review(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_review

    return reed_review


def test_split_storm_does_not_bill_interleaved_cpu_work(review):
    text = """{'device': 'GB10', 'batch_size': 8, 'job_seconds': 45}
Finished film/take-046.mp4 23.5
{'device': 'GB10', 'batch_size': 4, 'job_seconds': 24}
Finished film/take-012.mp4 1.2
Finished film/take-118.mp4 62.7"""
    rows = review.timings(text)
    assert rows[46] == (23.5, [])
    assert rows[118] == (62.7, [])
    assert rows[12][0] == 1.2
    assert sum(b["job_seconds"] for b in rows[12][1]) == 69


def test_whole_clip_comparison_checks_plan_and_totals(review, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    old = tmp_path / "old"
    new = tmp_path / "new"
    for folder in (old, new):
        folder.mkdir()
        (folder / "levels.json").write_text("[0]")
    source = dict(
        request=dict(id="job"),
        sources={},
        clips=[dict(scene="bee", start=165, review="bee.mp4", samples=240)],
    )
    monkeypatch.setattr(review, "baseline", lambda *_: (old, source))
    monkeypatch.setattr(review, "compare_clip", lambda *_: dict(frames=240))
    logs = Path("build/ci/metal/results")
    logs.mkdir(parents=True)
    (logs / "job.log").write_text(
        "".join(f"Finished movie/take-{s}.mp4 12.0\n" for s in range(165, 175))
    )
    for s in range(165, 175):
        (new / f"metrics-{s}.json").write_text(json.dumps(dict(elapsed=2, samples=24)))
    review.compare("old", [], new)
    result = json.loads((new / "comparison.json").read_text())
    assert result["complete"] and result["clips"][0]["speedup"] == 6
    (new / "levels.json").write_text("[1]")
    with pytest.raises(ValueError, match="Exposure plan"):
        review.compare("old", [], new)
