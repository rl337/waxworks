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


@pytest.fixture
def shutter(monkeypatch):
    pytest.importorskip("cv2")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_exposure

    return reed_exposure


def test_motion_spans_chunks_but_pins_scene_joins(shutter):
    edges = [0] * (228 * 24 - 1)
    edges[23] = 2
    edges[24 * 128] = 3
    schedule = shutter.levels(edges)
    assert len(schedule) == 5472
    assert schedule[22:26] == [0, 2, 2, 0]
    assert schedule[3071:3074] == [0, 0, 3]


def test_motion_exposes_absolute_times_and_preserves_wing_budget(shutter):
    times = []

    def sample(t):
        times.append(t)
        return np.full((1, 1, 3), 255 if t > 84 else 0, dtype=np.uint8)

    for level in (3, 1, 2, 0):
        times.clear()
        result = shutter.expose(sample, 2016, level)
        assert len(times) == 2**level
        assert np.mean(times) == pytest.approx(84)
        assert min(times) > 84 - 0.2 / 24 and max(times) < 84 + 0.2 / 24
        assert np.all(result == (186 if level else 0))
        scene = SimpleNamespace()
        shutter.wings(scene, level)
        assert len(scene.wing_blur.times(1, scene.motion_fps)) * len(times) == 16
    with pytest.raises(ValueError, match="Incomplete"):
        shutter.integrate([], 2)


def test_invalid_shutter_schedule(shutter, tmp_path):
    import json

    path = tmp_path / "schedule.json"
    values = [0] * 5472
    for level in (0, 4, -1, True):
        values[23] = level
        path.write_text(json.dumps(dict(fps=24, angle=144, levels=values)))
        if type(level) is int and level == 0:
            assert shutter.load_plan(path) == values
        else:
            with pytest.raises(ValueError):
                shutter.load_plan(path)


def test_auto_motion_refresh_and_boundary_jump(shutter, tmp_path):
    plan = tmp_path / "exposure.json"
    image = np.random.default_rng(42).integers(0, 255, (120, 240, 3), dtype=np.uint8)
    reads = []

    def source(s):
        return tmp_path / str(s)

    def decode(file):
        reads.append(file.name)
        return [np.roll(image, int(file.read_text()), axis=1)] * 24

    def scan():
        return shutter.detect(plan, source, decode)

    for s in (0, 2, 5):
        source(s).write_text("0")
    assert scan()[23:25] == [3, 3]
    source(1).write_text("0")
    assert scan()[23:49] == [0] * 26
    reads.clear()
    source(1).write_text("04")
    moved = scan()
    assert moved[23:25] == moved[47:49] == [3, 3]
    assert moved[25:47] == [0] * 22
    assert reads == ["0", "1", "2"]
    reads.clear()
    assert scan() == moved
    assert reads == []
    source(1).unlink()
    assert scan()[24:48] == [3] * 24


@pytest.mark.parametrize("fps", [24, 30, 60])
def test_variable_render_cadence_preserves_delivery_clock(shutter, fps):
    clock = shutter.ExposureClock(fps)
    calls = []

    def sample(t):
        calls.append(t)
        return np.zeros((1, 1, 3), dtype=np.uint8)

    outputs = []
    for i in range(fps):
        level = (0, 3, 1, 2)[i % 4]
        start = len(calls)
        outputs.append(clock.expose(sample, fps * 180 + i, level))
        assert len(calls) - start == 2**level
        assert np.mean(calls[start:]) == pytest.approx(180 + i / fps, abs=1e-10)
    assert len(outputs) == fps
    assert all(a < b for a, b in zip(calls, calls[1:]))
    assert clock.times(181 * fps, 0) == (181,)


def test_production_shutter_matches_batched_delivery(shutter):
    from reed_production import FRAMES, Cycle

    assert FRAMES == 5472
    levels = [0] * FRAMES
    levels[397] = 1
    levels[398] = 3
    calls = []

    def weather(times, consume):
        calls.append(list(times))
        for t in times:
            consume(t, np.full((1, 1, 3), round(t * 1000) % 256, np.uint8))
        return [{"samples": len(times)}]

    cycle = Cycle(levels, [397, 398], weather)
    delivery = cycle.storm_frames([397, 398])
    for frame in (398, 397, 398):
        np.testing.assert_array_equal(cycle.frame(frame), delivery[frame - 397])
        assert cycle.stats["scene_samples"] == len(calls[-1])
        assert cycle.stats["cuda_batches"] == [{"samples": len(calls[-1])}]
    assert calls[0] == calls[2] + calls[1]
    assert calls[1] == calls[3]


def test_production_rejects_board_output_and_out_of_bounds(shutter, tmp_path):
    from reed_production import FRAMES, SIZE, with_cycle

    path = tmp_path / "board.png"
    Image.new("RGB", (576, 324)).save(path)
    with pytest.raises(ValueError):
        validate(path, SIZE)
    for frames in ([], [-1], [FRAMES]):
        with pytest.raises(ValueError):
            with_cycle([0] * FRAMES, frames, None)


@pytest.mark.parametrize("size", [(856, 480), (1920, 1080)])
def test_storm_preview_planes(size):
    from scripts.storm_cuda import decode, frame_bytes

    pixels = size[0] * size[1]
    length = pixels * 4 + pixels // 4
    assert frame_bytes(False, True, True, size) == length
    packet = b"25.5\n" + bytes(length)
    result = decode(packet, [840], {}, mist=True, uhd=True, output_size=size)
    assert len(result[840][1]) == length
    with pytest.raises(ValueError):
        decode(packet[:-1], [840], {}, mist=True, uhd=True, output_size=size)
