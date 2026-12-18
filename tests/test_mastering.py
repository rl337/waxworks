"""Reed Bed picture delivery and wide-range weather regression checks."""

from contextlib import nullcontext
from importlib.util import find_spec
from pathlib import Path

import pytest

from waxworks.production.delivery import ExportTarget
from waxworks.production.mastering import Look, PictureProfile

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    monkeypatch.setenv("PYTHONPATH", str(ROOT / "src"))


def test_linear_look():
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    with pytest.raises(ValueError):
        PictureProfile(ExportTarget.THREADS, True)
    with pytest.raises(ValueError):
        Look(exposure=float("nan"))
    ramp = np.repeat(np.array([[0, 0.18, 1, 2, 4]], "f")[..., None], 3, axis=2)
    for hdr in (True, False):
        image = Look().apply(ramp, hdr=hdr)
        assert np.all(np.diff(image, axis=1) > 0)
        assert image.max() <= 1 and image.min() == 0
    assert Look(exposure=1).apply(ramp)[0, 1, 0] > Look().apply(ramp)[0, 1, 0]
    with pytest.raises(ValueError):
        Look().apply(ramp.astype("uint8"))


@pytest.mark.parametrize("hdr", [False, True])
def test_picture_roundtrip(tmp_path, hdr):
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    pytest.importorskip("imageio_ffmpeg")
    if not find_spec("av"):
        pytest.skip("Optional delivery decoder")
    from picture_delivery import encode, validate

    profile = PictureProfile(ExportTarget.YOUTUBE, hdr)
    dest = tmp_path / "picture"
    frames = [(i, np.full((72, 128, 3), v, "f")) for i, v in enumerate([0, 0, 2])]
    receipt = encode(
        dest,
        profile,
        Look(),
        frames,
        start=0,
        stop=3,
        size=(128, 72),
        fps=24,
        provenance={},
        check=nullcontext,
    )
    assert receipt["output"]["frames"] == 3
    assert "possible-hold" in receipt["quality"][1]["flags"]
    assert "exposure-jump" in receipt["quality"][2]["flags"]
    with pytest.raises(ValueError):
        validate(dest / "picture.mp4", profile, (128, 72), 4, 24)


def test_audit_blocks(tmp_path, monkeypatch):
    pytest.importorskip("cv2")
    pytest.importorskip("imageio_ffmpeg")
    import reed_master

    profile = PictureProfile(ExportTarget.YOUTUBE, True)
    current = {480: {1: "sdr-derived", 2: "scene-linear"}}
    monkeypatch.setattr(
        reed_master, "scan", lambda root: ({480: {0, 1, 2}}, current, None, None)
    )
    _, blocks = reed_master.select(tmp_path, profile, 0, 5, False)
    assert [b["reason"] for b in blocks] == [
        "stale",
        "sdr-derived",
        "undersampled",
        "missing-exr",
    ]
    assert blocks[-1]["stop"] == 5


def test_float_weather_payload():
    np = pytest.importorskip("numpy")
    from storm_cuda import StormCuda, frame_bytes

    device = object.__new__(StormCuda)
    device.hdr_sky = True
    sky = np.full((8, 16, 3), 400, "<f2")
    raw = sky.tobytes() + bytes([87]) * 32 + bytes([255]) * 128
    assert len(raw) == frame_bytes(False, True, True, (16, 8), True)
    device.results = {0: ({}, raw)}
    masks = np.empty(32, "uint8")
    air = np.empty(128, "uint8")
    device(
        None, None, None, None, 0, None, None, np.empty(sky.shape, "uint8"), masks, air
    )
    assert np.all(device.sky_key == 400) and np.all(masks == 87) and np.all(air == 255)


def test_transition_shutter_uses_last_float_plate():
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    pytest.importorskip("imageio_ffmpeg")
    from bench_take import Take
    from reed_exposure import DELIVERY

    take = object.__new__(Take)
    take.wide = np.full((8, 16, 3), 2.0, "f")
    take.plate = [take.wide]
    early = DELIVERY.times(912, 3)[0]
    assert early < 38 and take.frame(early) is take.wide


def test_exposure_recovery_retrigger_and_random_access():
    from waxworks.production.mastering import AutoExposure

    ae = AutoExposure()
    readings = {f: (4 if f in (40, 55) else 0) for f in range(100)}
    for hdr, limit in [(False, 1.5), (True, 0.85)]:
        ev = ae.curve(readings, hdr=hdr)
        assert ev[40] == ev[41] == 0
        assert 0 > ev[42] > ev[43] > ev[44] > ev[45] == ev[47] == -limit
        assert ev[47] < ev[55] < 0
        assert ev[60] == min(ev.values()) == -limit
        assert ev[55 + ae.duration] == 0
        for start in (43, 59, 74, 84):
            clip = ae.curve(
                {f: readings[f] for f in reversed(range(start - ae.history, 100))},
                hdr=hdr,
            )
            assert all(ev[f] == clip[f] for f in range(start, 100))
    with pytest.raises(ValueError):
        ae.curve({0: 0, 2: 1})
    with pytest.raises(ValueError):
        AutoExposure(attack=0)


def test_meter_region_and_constant_light():
    from waxworks.production.mastering import AutoExposure

    np = pytest.importorskip("numpy")
    image = np.ones((32, 64, 3), "f")
    image[:, 32:] = 8
    ae = AutoExposure(region=(0, 0, 0.5, 1))
    assert ae.meter(image) == pytest.approx(0, abs=1e-6)
    assert AutoExposure().meter(image) > 2
    assert not any(ae.curve(dict.fromkeys(range(100), 2)).values())


def test_master_uses_verified_preroll(tmp_path, monkeypatch):
    import json

    np = pytest.importorskip("numpy")
    exr = pytest.importorskip("OpenEXR")
    pytest.importorskip("cv2")
    pytest.importorskip("imageio_ffmpeg")
    if not find_spec("av"):
        pytest.skip("Optional delivery decoder")
    import reed_master
    from reed_cache import install

    from waxworks.production.mastering import AutoExposure

    monkeypatch.setattr(ExportTarget, "size", property(lambda self: (128, 72)))
    profile = PictureProfile(ExportTarget.THREADS)
    for f in range(40):
        pixels = np.full((480, 856, 3), 4 if f == 33 else 0.1, "<f2")
        path = tmp_path / f"{f:06d}.exr"
        exr.File(
            dict(frameIndex=f, waxworksSource="scene-linear"), {"RGB": pixels}
        ).write(str(path))
        install(
            tmp_path,
            tmp_path / "480p",
            [dict(frame=f, source="scene-linear")],
            480,
            lambda p, d: p.write_text(json.dumps(d)),
        )

    def run(start, auto=AutoExposure()):
        result = reed_master.master(
            tmp_path, profile, Look(), start, 40, proof=True, auto=auto
        )
        return Path(result["folder"])

    full, clip = run(0), run(36)

    def source(folder):
        return json.loads((folder / "receipt.json").read_text())["source"]

    assert source(clip)["exposure_ev"] == {
        str(f): source(full)["exposure_ev"][str(f)] for f in range(36, 40)
    }
    assert source(clip)["exposure_ev"]["38"] == -1.5
    assert run(36) == clip and run(36, None) != clip
    (tmp_path / "480p/000033.exr").unlink()
    with pytest.raises(ValueError, match="missing-exr"):
        run(36)
    assert run(36, None).exists()


def test_highlight_fade_preserves_halo_and_recovers_disc():
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    source = np.array([[[2.2, 1.24, 0.7], [23.31, 12.89, 5.36]]], "f")
    original = Look().apply(source)
    proof = Look(highlight_fade=0.96).apply(source)
    assert np.array_equal(proof[0, 0], original[0, 0])
    assert proof[0, 1].min() > 0.96
    assert proof[0, 1].max() <= 1
    with pytest.raises(ValueError):
        Look(highlight_fade=1.1)
