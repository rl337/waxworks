from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from scripts.reed_timeline import validate


def test_board_contract(tmp_path):
    path = tmp_path / "board.png"
    Image.new("RGB", (576, 324)).save(path)
    validate(path)
    Image.new("RGBA", (576, 324)).save(path)
    with pytest.raises(ValueError):
        validate(path)


def test_weather_checkpoints_preserve_contacts(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from storm_study import RainHistory

    history = RainHistory.__new__(RainHistory)
    history.water = np.zeros((1, 1), "f")
    history.arrivals = np.zeros_like(history.water)
    history.lut = history.water
    history.height, history.top = 1, 0
    history.last = -1
    history.snapshots = {}
    history.block, history.distance = [0], 0
    history.opening = SimpleNamespace(
        rate=40, sample=lambda s: SimpleNamespace(distance_km=s)
    )

    def contact(*args):
        history.arrivals.fill(1 + history.block[0])

    history.contact = contact
    expected = []
    for index in range(112):
        water = history.sample(index, history.lut).copy()
        expected.append(water)
        if index % 48 == 0:
            history.snapshots[index] = water.copy()
    for index in (48, 47, 96, 101, 0, 95, 49, 49):
        np.testing.assert_array_equal(history.seek(index, history.lut), expected[index])
