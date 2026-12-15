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


def test_water_dispersion_orders_the_primary_caustic():
    from scripts.storm_cuda import bow_table

    table = bow_table()
    assert table.shape == (2000, 3)
    assert np.isfinite(table).all() and table.min() >= 0
    red, green, blue = (table.argmax(axis=0) + 0.5) * 0.025
    assert 40 < blue < green < red < 43
    assert abs(red - 42) < 0.5
    assert table[round(45 / 0.025)].max() == 0


@pytest.mark.parametrize("morning,mist", [(False, False), (False, True), (True, True)])
def test_storm_batch_preserves_binary_boundaries(morning, mist):
    from scripts.storm_cuda import FRAME_BYTES, decode

    size = FRAME_BYTES + int(mist) * 288 * 162 * 4 + int(morning) * 576 * 324 * 3
    header = b"1.2\n" * 5
    body = header + b"\n" * size + header + b"x" * size
    result = decode(body, [19, 4], {}, morning, mist)
    assert result[19][1] == b"\n" * size
    assert result[4][1] == b"x" * size
    for invalid in (body[:-1], body + b"x", body.replace(b"1.2", b"nan", 1)):
        with pytest.raises(ValueError):
            decode(invalid, [19, 4], {}, morning, mist)


def test_draft_readback_includes_resolved_sky_lighting_and_mist():
    from scripts.storm_cuda import decode

    pixels = 3840 * 2160
    size = 3 * pixels + 4 * (pixels // 16) + 4 * (pixels // 4)
    assert 2 * size < 104_000_000 < 3 * size
    with pytest.raises(ValueError):
        decode(b"245.2\nshort", [397], {}, mist=True, uhd=True)
    stats, image = decode(b"245.2\n" + bytes(size), [397], {}, mist=True, uhd=True)[397]
    assert stats["kernel_ms"] == [245.2]
    assert len(image) == size


def test_draft_accepts_only_complete_uhd_frames(tmp_path, monkeypatch):
    from scripts import reed_draft

    monkeypatch.setattr(reed_draft, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="Bad UHD frame"):
        reed_draft.encode(12, [np.zeros((324, 576, 3), dtype=np.uint8)])
    assert not reed_draft.segment(12).exists()
