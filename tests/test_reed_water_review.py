from pathlib import Path

import numpy as np


def test_refracted_pool_preserves_banks_and_flat_water(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from storm_study import refract_bed

    image = np.random.default_rng(41).random((16, 960, 3), dtype=np.float32)
    water = np.zeros(image.shape[:2], "f")
    assert refract_bed(image, water) is image
    np.testing.assert_array_equal(refract_bed(image, water + 1), image)
    water[:, 120:600] = 1
    bent = refract_bed(image, water)
    np.testing.assert_array_equal(bent[water == 0], image[water == 0])
    assert np.max(abs(bent - image)) > 0.1
    other = image.copy()
    other[water == 0] = 30
    np.testing.assert_array_equal(refract_bed(other, water)[water > 0], bent[water > 0])


def test_recession_conserves_fork_deposits(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import reed_runoff as runoff

    from waxworks.environment.grassland import Grassland

    monkeypatch.setattr(runoff, "patch_rain", lambda opening: np.full((3, 3), 5.5))
    g = Grassland()
    _, full, _, before = runoff.fork_state(g, None, 33)
    _, dry, stored, after = runoff.fork_state(g, None, 38)
    assert full.max() > 0 and dry.max() == 0 and stored.max() > 0
    np.testing.assert_array_equal(before, after)
    assert abs(after.sum()) < 1e-12


def test_bank_detail_edges_and_contact(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_terrain import BankDetail

    from waxworks.environment.grassland import Grassland

    grid = np.zeros((121, 101, 3), "f")
    grid[:, :, :2] = np.stack(
        np.meshgrid(np.arange(101) / 10, np.arange(121) / 10), axis=-1
    )
    detail = BankDetail(grid, Grassland(), None)
    assert abs(detail.delta).max() > 0.01
    assert not detail.delta[:, ::8, ::8].any()
    tiles = np.concatenate([np.zeros((1, 9, 9), "f"), detail.delta])
    for axis in (0, 1):
        a, b = (
            np.moveaxis(detail.lookup, axis, 0)[:-1],
            np.moveaxis(detail.lookup, axis, 0)[1:],
        )
        np.testing.assert_allclose(
            tiles[a].take(-1, axis=2 + axis), tiles[b].take(0, axis=2 + axis), atol=1e-6
        )
    assert not tiles[
        detail.lookup[np.hypot(*grid[:, :, :2].transpose(2, 0, 1)) < 4.8]
    ].any()


def test_fork_selection_skips_unresolved_offscreen_and_blurred_views(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_terrain import fork_visible

    v = SimpleNamespace(
        eye=(7, 9, 12),
        front=(0, 0, -1),
        right=(1, 0, 0),
        up=(0, 1, 0),
        f=23040,
        w=7680,
        h=4320,
        focus=12,
        pupil=0.4,
    )
    assert fork_visible(v)
    v.eye = (0, 0, 12)
    assert not fork_visible(v)
    v.eye = (7, 9, 12)
    v.focus = 4
    assert not fork_visible(v)
    v.focus = 12
    v.f = 3000
    assert not fork_visible(v)


def test_shadow_control_rejects_fixed_or_missing_shadows(monkeypatch):
    import pytest

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_water_review import shadow_control

    depth = np.ones((100, 100), "f")
    bare = np.ones((100, 100, 3), "f")
    lit = bare.copy()
    lit[75:90, 40:60] *= 0.55
    args = depth, depth, lit, bare, (50, 50)
    assert shadow_control(*args, (0, 1, 1))["passed"]
    assert not shadow_control(*args, (0, -1, 1))["passed"]
    with pytest.raises(AssertionError, match="No cast shadow"):
        shadow_control(depth, depth, lit, lit, (50, 50), (0, 1, 1))


def test_film_visibility_bounds_keep_visible_candidates(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reed_visibility_review import candidate

    view = SimpleNamespace(
        eye=(0, 0, 0),
        front=(0, 0, 1),
        right=(1, 0, 0),
        up=(0, 1, 0),
        w=7680,
        h=4320,
        f=7680,
        focus=10,
        pupil=1,
    )
    assert candidate(view, np.array([[5.05, 0, 10]]), 0.2)
    assert not candidate(view, np.array([[7, 0, 10]]), 0.2)
    assert not candidate(view, np.array([[0, 0, 5]]), 0.2)
    view.pupil = 0
    assert candidate(view, np.array([[0, 0, 5]]), 0.2)
    assert not candidate(view, np.array([[0, 0, 14]]), 0.2)
