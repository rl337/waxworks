"""Exercise the production framing metadata at absolute presentation times."""

import json
from pathlib import Path

import numpy as np
import pytest

from scripts.reed_cache import reframe
from waxworks.production.framing import PortraitTrack

ROOT = Path(__file__).resolve().parents[1] / "productions/reed_bed"


def data():
    return json.loads((ROOT / "shot-framing.json").read_text()), json.loads(
        (ROOT / "timing.json").read_text()
    )["sections"]


def test_framing_follows_full_take_and_preserves_linear_values():
    track = PortraitTrack.from_shots(*data())
    assert track.frames == 5472
    assert track.center(0) == track.center(5471)
    assert track.center(3108) == 0.17
    assert track.center(3114) == pytest.approx(0.285)
    for h, w in [(480, 856), (1080, 1920), (2160, 3840)]:
        assert all(
            0 <= track.center(f) * w - h * 9 / 32 <= w - h * 9 / 16
            for f in range(track.frames)
        )
    rgb = np.zeros((480, 856, 3), dtype="f")
    rgb[:, 135:155] = 2.5
    assert reframe(rgb, 3108, (270, 480), track)[240, 135, 0] == 2.5
    assert reframe(rgb, 3072, (270, 480), track).max() == 0
    assert reframe(rgb, 3108, (856, 480), None) is rgb


def test_shot_design_requires_a_subject_and_bounded_crop_per_section():
    for field, value in [
        ("subject", ""),
        ("center_x", []),
        ("center_x", [[0, 0.03]]),
        ("center_x", [[0, 0.5], [240, 0.5]]),
        ("start_frame", 1),
    ]:
        metadata, sections = data()
        metadata["shots"][0][field] = value
        with pytest.raises(ValueError):
            PortraitTrack.from_shots(metadata, sections)
    metadata, sections = data()
    with pytest.raises(ValueError):
        PortraitTrack.from_shots(metadata, sections[:-1])
