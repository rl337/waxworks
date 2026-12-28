"""Camera and optical continuity across the Reed Bed production joins."""

from pathlib import Path

import numpy as np
import pytest


@pytest.fixture(autouse=True)
def scripts_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))


def test_approach_preserves_corolla_and_finishes_at_visit():
    from bee_route import UP
    from bench_bee_patch import Patch
    from bench_take import Take, rotation
    from reed_production import Approach

    from waxworks.environment.flower_load import ArchedVisit
    from waxworks.environment.pimpernel_fruit import flower_frame

    take = Take.__new__(Take)
    take.rot = rotation(0.37)
    take.shift = np.array([0, 0, -0.195])
    take.draba = np.zeros(3)
    path, x, y, z = flower_frame(1, 5)
    take.landing = take.rooted(path[-1] + z * 0.65)
    patch = Patch.__new__(Patch)
    patch.first = ArchedVisit()
    from bee_route import STEM

    patch.stem = STEM
    approach = Approach(take, patch)
    stem, rot = patch.first.frame(0)
    axes = take.rooted(path[-1] + np.stack([x, y, z]))
    mapped = (axes - approach.origin) @ approach.basis + approach.tip
    np.testing.assert_allclose(mapped, stem[-1] * 1000 + rot, atol=1e-6)
    eye, target, vertical, focal = approach.optics(take, 128)
    expected = patch.camera(0, np.zeros(3))
    np.testing.assert_allclose([eye, target], expected)
    np.testing.assert_allclose(vertical, UP, atol=1e-8)
    assert focal == pytest.approx(1.12)


def test_closing_tilt_stays_above_meadow_and_rejoins_sky(monkeypatch):
    from bench_bee_patch import Patch
    from reed_return import Return, horizon

    scene = Return.__new__(Return)
    scene.offset = np.zeros(3)
    scene.age = 24
    monkeypatch.setattr(Patch, "camera", lambda *args: (np.zeros(3), np.zeros(3)))
    for s in np.arange(24, 30, 1 / 24):
        scene.elapsed = s
        eye, target = scene.camera(70, np.zeros(3))
        assert eye[2] > 80
    front = (target - eye) / np.linalg.norm(target - eye)
    assert front[2] == pytest.approx(np.sin(0.09))
    sky = np.random.default_rng(5).integers(0, 256, (197, 351, 3), dtype="u1")
    np.testing.assert_array_equal(horizon(np.zeros_like(sky), sky, 30, front[2]), sky)
    np.testing.assert_array_equal(scene.shot(29.96, sky), sky)


def test_shadow_footprint_and_highlight_headroom():
    from reed_lens import shadow_filter, tone_map

    widths = []
    for w in (1920, 3840, 5760):
        mask = np.zeros((11, w), "f")
        mask[:, w // 2 :] = 1
        profile = shadow_filter(mask, 1.8)[5]
        var = np.diff(profile) @ (np.arange(w - 1) - w // 2 + 1) ** 2
        widths.append(np.sqrt(var) / w)
    np.testing.assert_allclose(widths, widths[1], rtol=0.06)
    rgb = np.array([0.6, 0.8, 1.0, 1.2], "f").reshape(1, 4, 1)
    assert np.all(np.diff(tone_map(rgb).ravel().astype(int)) > 0)


def test_dry_return_keeps_the_seed_bed_and_only_draws_broken_straw(monkeypatch):
    from bench_bee_patch import Patch
    from reed_return import BARE, Return, dry_plain

    scene = Return.__new__(Return)
    core = np.zeros((5, 5, 12), "f")
    core[..., 0], core[..., 1] = np.meshgrid(np.arange(-2, 3), np.arange(-2, 3))
    core[..., 3:6] = [0.2, 0.12, 0.05]
    extended, scene.debris = dry_plain(core, np.zeros(3))
    mid = len(extended) // 2
    np.testing.assert_array_equal(extended[mid - 2 : mid + 3, mid - 2 : mid + 3], core)
    fragments, _ = scene.debris
    assert np.max(np.ptp(fragments[..., 2], axis=1)) < 5
    calls = []
    monkeypatch.setattr(Patch, "draw_plants", lambda *_: calls.append("living"))
    scene.draw = lambda tri, rgb: calls.append(
        "broken" if tri is fragments else "unexpected"
    )
    for scene.elapsed in [0, BARE, 27.5, 0]:
        scene.draw_plants(70)
    assert calls == ["living", "broken", "broken", "living"]


def test_weather_handoff_preserves_first_frame():
    from bench_take import Take

    take = Take.__new__(Take)
    storm = np.full((324, 576, 3), 100, "u1")
    take.scale = 1
    take.plate = [storm]
    take.foreground = storm * 2
    take.wide_mask = 1
    assert take.composite_wide(storm, 29) is storm
    assert take.composite_wide(storm, 36) is storm
    assert np.all(take.composite_wide(storm, 37) == 150)
    assert np.all(take.composite_wide(storm, 38) == 200)


def test_meadow_ages_with_fruit_and_is_seekable(monkeypatch):
    import reed_return as closing

    scene = closing.Return.__new__(closing.Return)
    scene.green = np.ones((1, 3, 3), "f")
    scene.wilt = -scene.green
    scene.fresh = np.ones((1, 3), "f")
    scene.straw = scene.fresh * .5
    scene.maturity = 0
    scene.floor = None
    monkeypatch.setattr(closing, "reproductive", lambda *_: ())
    scene.render = lambda _: (scene.senescence, *scene.field)
    early = scene.shot(3)
    late = scene.shot(9)
    assert all(np.all(a > b) for a, b in zip(early[1:], late[1:]))
    assert 0 < early[0] < late[0] < 1
    for a, b in zip(scene.shot(3), early):
        np.testing.assert_array_equal(a, b)
