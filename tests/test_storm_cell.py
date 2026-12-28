"""LIVE-08. Repeatable storm recipes and native control layout."""

import re
from dataclasses import fields, replace
from pathlib import Path

import pytest

from waxworks.environment.storm import (
    StormApproach,
    StormCell,
    StormOpening,
    condensation_height_km,
    presets,
)


def test_storm_controls_match_native_layout():
    source = (
        Path(__file__).resolve().parents[1] / "scripts/storm_volume.c"
    ).read_text()
    block = source.split("typedef struct {")[1].split("} Storm;")[0]
    names = re.findall(r"\w+", block.replace("float ", ""))
    assert names == [f.name for f in fields(StormCell) if f.name != "seed"]


def test_recipes_restore_independent_parameters():
    cells = presets()
    assert len(set(cells.values())) == 4
    for cell in cells.values():
        assert StormCell.from_json(cell.to_json()) == cell
    isolated = replace(cells["striated"], rain=0)
    assert isolated.bands == cells["striated"].bands
    assert cells["striated"].rain > 0


@pytest.mark.parametrize(
    "change",
    [
        {"seed": -1},
        {"radius_km": 0},
        {"rotation_rad_s": float("nan")},
        {"sun_z": -1},
        {"band_spacing_km": 0},
        {"rain": -1},
        {"opacity": True},
    ],
)
def test_invalid_storm_parameters(change):
    with pytest.raises(ValueError):
        StormCell(**change)


def test_chico_approach_preserves_condensation_level():
    track = StormApproach()
    assert condensation_height_km(22, 9) == track.initial.base_km
    assert condensation_height_km(10, 10) == 0
    times = (0, 300, 600, 900)
    cells = [track.sample(t) for t in times]
    assert [c.distance_km for c in cells] == pytest.approx([23, 17.6, 12.2, 6.8])
    assert all(replace(c, distance_km=23) == track.initial for c in cells)
    assert [track.base_row(t) for t in times] == pytest.approx(
        [0.6425, 0.619, 0.574, 0.458], abs=0.001
    )


def test_approach_limits():
    with pytest.raises(ValueError):
        condensation_height_km(9, 22)
    for t in (-1, float("nan"), 1200):
        with pytest.raises(ValueError):
            StormApproach().sample(t)


def test_particle_field_seeking_and_rain_transport(tmp_path):
    import ctypes as ct
    import shutil
    import subprocess
    from dataclasses import asdict

    np = pytest.importorskip("numpy")
    clang = shutil.which("clang")
    if not clang:
        pytest.skip("Native storm study requires clang")
    source = Path(__file__).resolve().parents[1] / "scripts/storm_volume.c"
    output = tmp_path / "field.so"
    subprocess.run(
        [clang, "-shared", "-fPIC", str(source), "-o", str(output), "-lm"], check=True
    )
    native = ct.CDLL(str(output))
    native.field_size.restype = ct.c_size_t
    native.prepare_field.argtypes = [ct.c_void_p] * 3 + [ct.c_float]
    native.prepare_field.restype = None
    cell = StormApproach().initial
    lut = np.random.default_rng(cell.seed).uniform(-1, 1, 128**3).astype("f")
    grid = np.empty(native.field_size(), "f")

    native.prepare_cluster.argtypes = native.prepare_field.argtypes + [ct.c_int]
    native.prepare_cluster.restype = None

    def sample(t, recipe=cell, *, cluster=False):
        params = asdict(recipe)
        del params["seed"]
        block = (ct.c_float * len(params))(*params.values())
        prepare = native.prepare_cluster if cluster else native.prepare_field
        extra = (
            (2 if cluster == "opening" else int(cluster == "wide"),) if cluster else ()
        )
        prepare(lut.ctypes.data, block, grid.ctypes.data, t, *extra)
        return grid.reshape(144, 128, 256).copy()

    opening = StormOpening()

    def stage(sec):
        return sample(sec * opening.rate, opening.sample(sec), cluster="opening")

    assert stage(0).max() < 0.072
    assert stage(21)[:24].any()
    assert stage(21)[24:].sum() > stage(6)[24:].sum()
    assert not stage(38).any()
    first = sample(300)
    grouped = sample(300, cluster=True)
    later = sample(450)
    assert np.array_equal(grouped, sample(300, cluster=True))
    assert np.all(grouped >= first)
    for side in (slice(0, 85), slice(155, None)):
        for height in (slice(0, 24), slice(24, None)):
            assert np.any(grouped[height, :, side] > first[height, :, side])
    assert not np.array_equal(grouped, sample(300, cluster="wide"))
    del grouped
    assert np.array_equal(first, sample(300))
    for region in (slice(0, 24), slice(24, None)):
        assert first[region].max() > 0
        assert not np.array_equal(first[region], later[region])
    assert not np.array_equal(first[20], first[12])
    shifted = sample(300, replace(cell, rain_offset_km=cell.rain_offset_km + 1))
    assert np.allclose(first[:24, :, :-7], shifted[:24, :, 7:], atol=0.0001)
    assert not np.array_equal(first[24:30], shifted[24:30])
    assert np.array_equal(first[40:], shifted[40:])

    native.illuminate.argtypes = [ct.c_void_p] * 6 + [ct.c_int] * 3 + [ct.c_float]
    native.illuminate.restype = None

    def lighting(distance, coverage, haze=1):
        recipe = replace(cell, distance_km=distance, haze=haze)
        sample(300, recipe)
        params = asdict(recipe)
        del params["seed"]
        block = (ct.c_float * len(params))(*params.values())
        rgb = np.zeros((36, 64, 3), dtype="uint8")
        rays = np.zeros((36, 64), dtype="uint8")
        land = np.full_like(rays, coverage)
        native.illuminate(
            grid.ctypes.data,
            lut.ctypes.data,
            block,
            rgb.ctypes.data,
            rays.ctypes.data,
            land.ctypes.data,
            64,
            0,
            36,
            300,
        )
        return rgb[:, :, 1], rays

    assert lighting(23, 0)[0].any()
    assert not lighting(23, 255)[0].any()
    assert lighting(7, 255)[0].any()
    assert lighting(14, 0)[1].any()
    assert not lighting(14, 0, 0)[1].any()


def test_opening_clears_haze():
    opening = StormOpening()
    samples = [opening.sample(i) for i in range(39)]
    assert samples[0].haze == samples[-1].haze == 0
    assert samples[20].haze > 0
    with pytest.raises(ValueError):
        opening.sample(-1)


def test_lightning_envelopes_and_sound_handoff():
    import csv

    from waxworks.environment.storm import OPENING_FLASHES

    path = Path(__file__).resolve().parents[1] / "docs/reed-bed-lightning.csv"
    if not path.exists():
        pytest.skip("Optional Reed Bed production cue sheet unavailable")
    rows = list(csv.DictReader(path.read_text().splitlines()))
    assert sum(e.grounded for e in OPENING_FLASHES) == 2
    assert len(OPENING_FLASHES) == 29
    for row, event in zip(rows, OPENING_FLASHES, strict=True):
        assert int(row["start_frame"]) == event.frame
        assert int(row["thunder_frame"]) == event.thunder_frame() > event.frame
        assert (row["event"] == "ground") == event.grounded
        assert event.strength(int(row["peak_frame"])) == event.gain
        assert event.strength(event.frame - 1) == event.strength(event.frame + 11) == 0
        assert -1 <= float(row["pan"]) <= 1
    for frame in range(912):
        assert sum(e.strength(frame) > 0 for e in OPENING_FLASHES) <= 1


def test_particle_discharge_endpoints_and_replay(tmp_path, monkeypatch):
    import ctypes as ct
    import shutil
    import subprocess
    from dataclasses import asdict

    np = pytest.importorskip("numpy")
    pytest.importorskip("imageio_ffmpeg")
    clang = shutil.which("clang")
    if not clang:
        pytest.skip("Native storm study requires clang")
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    import storm_study

    lib = tmp_path / "charges.so"
    subprocess.run(
        [
            clang,
            "-O2",
            "-shared",
            "-fPIC",
            str(scripts / "storm_volume.c"),
            "-o",
            str(lib),
            "-lm",
        ],
        check=True,
    )
    native = ct.CDLL(str(lib))
    opening = StormOpening()
    params = asdict(opening.initial)
    seed = params.pop("seed")
    block = (ct.c_float * len(params))(*params.values())
    lut = np.random.default_rng(seed).uniform(-1, 1, 128**3).astype("f")
    events, channels = storm_study.discharge_plan(native, lut, block, opening)
    assert (events, channels) == storm_study.discharge_plan(native, lut, block, opening)
    assert {c["cell"] for c in channels.values()} == {0, 1, 2}
    cloud = np.empty((3, 2240, 5), "f")
    for frame, c in channels.items():
        cell = opening.sample(frame / 24)
        t = frame * opening.rate / 24
        native.charged_particles(lut.ctypes.data, block, cloud.ctypes.data, t)
        particles = cloud[c["cell"], c["slots"]]
        assert particles[0, 3] < 0 < particles[1, 3]
        assert list(particles[:, 4]) == c["cycles"]
        offset = [
            cell.center_km + 0.001 * cell.drift_m_s * t,
            cell.distance_km,
            cell.base_km,
        ]
        assert np.allclose(particles[:, :3] + offset, np.array(c["nodes"])[[0, -1]])
    assert any(f.grounded for f in events)
    native.field_size.restype = ct.c_size_t
    grid = np.empty(native.field_size(), "f")
    history = storm_study.RainHistory(native, lut, block, opening, 160, 90)
    assert not history.sample(240, grid).any()
    mid = history.sample(504, grid).copy()
    arrivals = history.arrivals.copy()
    assert arrivals.any() and np.all(arrivals <= mid)
    assert mid.any() and not mid[-1].any()
    late = history.sample(850, grid).copy()
    assert np.mean(late > 0) > 0.9
    assert not history.arrivals.any()
    assert late[-1].any() and np.all(late >= mid)
    assert np.array_equal(late, history.sample(911, grid))
    assert np.array_equal(mid, history.sample(504, grid))
    assert np.array_equal(arrivals, history.arrivals)
    basins = np.zeros((90, 160), "f")
    basins[:, 80:] = 1
    np.testing.assert_array_equal(storm_study.pool_mask(1, basins, 1), basins)
    plan = storm_study.plan_drops(history, grid, basins)
    assert plan == storm_study.plan_drops(history, grid, basins)
    kinds = set()
    for f, drops in plan.items():
        history.sample(f, grid)
        for x, y, _, wet, _ in drops:
            assert history.arrivals[y - history.top, x] > 0
            kinds.add(bool(wet))
    assert kinds == {True, False}
    from PIL import Image

    background = Image.new("RGB", (160, 90), (90, 90, 90))
    rings = {10: [(80, 80, 1, True, 0)]}
    mask = np.ones_like(mid)
    mask[:, :80] = 0
    draw = storm_study.foreground_rain
    assert draw(background, rings, 9, mask).tobytes() != background.tobytes()
    wave = np.asarray(draw(background, rings, 18, mask))
    assert (wave[:, :80] == 90).all() and (wave[:, 80:] != 90).any()
    assert draw(background, rings, 28, mask).tobytes() == background.tobytes()
    edge = {10: [(159, 89, 1, True, 0)]}
    assert draw(background, edge, 18, mask).size == background.size
    dirt = {10: [(80, 80, 1, False, 0)]}
    assert draw(background, dirt, 10, mask).tobytes() != background.tobytes()
    assert draw(background, dirt, 14, mask).tobytes() == background.tobytes()
    lut.fill(-0.5)
    neutral_events, neutral_channels = storm_study.discharge_plan(
        native, lut, block, opening
    )
    assert not neutral_channels and not neutral_events

    # A neutral foreground slab should hide the same emitter at 10 km.
    native.sunset.argtypes = (
        [ct.c_void_p] * 4 + [ct.c_int] * 3 + [ct.c_float, ct.c_int, ct.c_void_p]
    )
    native.sunset.restype = None
    params.update(distance_km=10, center_km=0, sun_strength=0, texture=0)
    block = (ct.c_float * len(params))(*params.values())
    grid = np.zeros((144, 128, 256), "f")
    grid[32:41, 61:68, 116:125] = 0.8
    source = (ct.c_float * 36)(0, 0, 0, -0.6, *([0, 10, 3, 0.33] * 8))

    def patch(emitter):
        rgb = np.zeros((90, 160, 3), "u1")
        native.sunset(
            grid.ctypes.data,
            lut.ctypes.data,
            block,
            rgb.ctypes.data,
            160,
            0,
            90,
            0,
            144,
            emitter,
        )
        return rgb[34:37, 79:81].mean()

    bright = patch(source) - patch(None)
    grid[24:38, 35:47, 110:130] = 1
    assert bright > 50 and patch(source) - patch(None) < bright * 0.2


def test_solar_motion_and_loop():
    opening = StormOpening()
    sun = opening.solar
    cell = opening.initial
    end = opening.sample(38)
    assert end.sun_x > cell.sun_x and end.sun_z < cell.sun_z
    assert end == opening.sample(38)
    assert sun.direction(cell, 0) == sun.direction(cell, 86400)
    samples = [sun.lighting(cell, i * 150) for i in range(577)]
    assert samples[0] == samples[-1]
    assert min(d for _, d in samples) == 0
    assert max(abs(a[1] - b[1]) for a, b in zip(samples, samples[1:])) < 0.04
    assert all(c.sun_strength == 0 for c, d in samples if d == 0)


def test_full_moon_opposes_sun_and_sets_in_west():
    opening = StormOpening()
    solar, cell = opening.solar, opening.initial
    for t in range(0, 86400, 600):
        sun = solar.direction(cell, t)
        moon, fill = solar.full_moon(cell, t)
        assert moon == tuple(-v for v in sun)
        assert fill == max(0, moon[2])
    moon, fill = solar.full_moon(cell, 43200)
    assert moon[1] > 0 and fill > 0
    assert solar.full_moon(cell, 86400) == solar.full_moon(cell, 0)


def test_airborne_splash_has_round_antialiased_edges(monkeypatch):
    from PIL import Image

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from storm_study import splash_drop

    layer = Image.new("RGBA", (20, 20))
    splash_drop(layer, 10.5, 10.5, 8, (220, 235, 243), 160)
    alpha = layer.getchannel("A")
    assert alpha.getpixel((10, 10)) == 160
    assert alpha.getpixel((13, 13)) < 80
    assert 0 < alpha.getpixel((14, 10)) < 160
    assert alpha.getpixel((14, 14)) == 0
    splash_drop(layer, 0.25, 0.25, 6, (220, 235, 243), 180)
    assert layer.getpixel((0, 0))[3] > 0


@pytest.mark.parametrize(
    "grounded,start,gain,peak,expected_peak",
    [(False, 10, 0.5, 12, 0.5), (True, 20, 2, 21, 2)],
)
def test_synthetic_flash_envelope_and_distance_delay_without_production_cues(
    grounded, start, gain, peak, expected_peak
):
    from waxworks.environment.storm import LightningFlash

    # Newly authored neutral cases: 3.43km, 343m/s, 40x time, 24fps => 6frames.
    flash = LightningFlash(start, 0, 3.43, 0, grounded, gain)
    assert flash.thunder_frame() == start + 6
    assert flash.strength(start - 1) == 0
    assert flash.strength(peak) == expected_peak
    assert flash.strength(start + 11) == 0
    assert all(0 <= flash.strength(f) <= gain for f in range(start, start + 12))
