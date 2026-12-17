"""Exercise the native strand pass without a bee, production or GPU."""

import shutil
from pathlib import Path

import numpy as np
import pytest

from waxworks.rendering.strand_sampling import StrandPass


@pytest.fixture
def camera(monkeypatch):
    pytest.importorskip("cv2")
    if not shutil.which("clang"):
        pytest.skip("Native preview requires clang")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_take import V, View, native

    rgb = np.zeros((19, 35, 3), dtype="f")
    depth = np.full(rgb.shape[:2], 20, dtype="f")
    view = View(35, 19, V(), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), V(0, 0, -1))
    view.f = 10
    view.rgb, view.depth = rgb.ctypes.data, depth.ctypes.data
    return native(), view, rgb, depth


def test_subpixel_chain_spans_tiles_and_respects_foreground(camera):
    native, view, rgb, depth = camera
    depth[:, 16] = 5
    # Thin horizontal line between base sample centres, spanning a tile boundary.
    points = [[[-6, 0.5, 10], [0, 0.5, 10], [6, 0.5, 10]]]
    for grid in (1, 4):
        strands = StrandPass(native, grid)
        strands.add_particles(points, 0.19, [1, 0, 0], [0, 0, -1], view.eye)
        assert 0 < strands.resolve(view) < depth.size
        assert strands.resolve(view) == 0
        assert not rgb[:, 16].any()
        if grid == 1:
            assert not rgb.any()
        else:
            assert 0 < rgb[9, 15, 0] < 0.5
            assert 0 < rgb[9, 17, 0] < 0.5
            assert not rgb[:, 24:].any()


def test_nearest_ribbon_wins_across_batches(camera):
    native, view, rgb, depth = camera
    result = []
    for order in [(6, 9), (9, 6)]:
        depth.fill(20)
        rgb.fill(0)
        strands = StrandPass(native)
        for z in order:
            strands.add_particles(
                [[[-3, 0, z], [3, 0, z]]],
                1,
                [1, 0, 0] if z == 6 else [0, 1, 0],
                [0, 0, -1],
                view.eye,
            )
        strands.resolve(view)
        result.append(rgb.copy())
        assert rgb[9, 17, 0] > 0 and rgb[9, 17, 1] == 0
    np.testing.assert_allclose(*result)
    with pytest.raises(ValueError):
        StrandPass(native, 3)
    with pytest.raises(ValueError):
        strands.add_particles(
            [[[0, 0, 1], [1, 0, 1]]], -1, [1, 1, 1], [0, 1, 0], view.eye
        )


@pytest.mark.parametrize("grid", [1, 2, 4])
def test_slender_diagonals_match_exhaustive_tiles(camera, grid):
    """Include reversed winding, clipped ends and exact quarter-grid boundaries."""
    from bench_take import native

    serial, view, rgb, depth = camera
    tiled = native(strand_lanes=3)
    rng = np.random.default_rng(741)
    for width in (0.0001, 0.03, 0.125, 0.5, 1.0):
        a = rng.uniform(-25, 25, (128, 3)).astype("f")
        b = rng.uniform(-25, 25, (128, 3)).astype("f")
        a[:, 2] = b[:, 2] = 10
        c = a.copy()
        c[:, 0] += width
        c[::2, 1] -= width
        xyz = np.stack([a, b, c], axis=1)
        xyz[::2] = xyz[::2, ::-1].copy()
        xyz[0] = [[-18, 8.375, 10], [18, -9.625, 10], [-18, 8.375 + width, 10]]
        colors = rng.random((len(a), 3), dtype="f")
        normals = np.tile([0, 0, -1], (len(a), 1))
        images = []
        for lib in (serial, tiled):
            rgb.fill(0)
            depth.fill(20)
            depth[:, 16] = 5
            strands = StrandPass(lib, grid)
            strands.add(xyz, colors, normals)
            assert strands.resolve(view) > 0
            images.append(rgb.copy())
        np.testing.assert_array_equal(*images)


def test_field_culling_preserves_depth_and_colour(camera):
    """Include offscreen, near-plane, crossing and subpixel faces in draw order."""
    from types import SimpleNamespace

    from bench_take import Take

    native, view, rgb, depth = camera
    board = SimpleNamespace(n=native, view=view)
    rng = np.random.default_rng(123)
    points = rng.uniform(-40, 40, (300, 3, 3))
    points[:, :, 2] = rng.uniform(2, 18, (300, 3))
    points[::9, 0, 2] = -1
    points[::3, :, 0] += 90
    points[1] = [[-17.5, 0, 10], [-16.5, 0, 10], [-17.5, 1, 10]]
    colours = rng.random((300, 3))
    images = []
    for fast in (False, True):
        rgb.fill(0)
        depth.fill(20)
        Take.draw(board, points[::-1], colours[::-1], 0.38, field=fast)
        assert rgb.any()
        images.append((rgb.copy(), depth.copy()))
    for before, after in zip(*images):
        np.testing.assert_array_equal(before, after)


def test_long_diagonal_only_bins_intersecting_tile_rows(camera):
    native, view, _, _ = camera
    view.w = view.h = 256
    rgb = np.zeros((256, 256, 3), dtype="f")
    depth = np.full(rgb.shape[:2], 20, dtype="f")
    view.rgb, view.depth = rgb.ctypes.data, depth.ctypes.data
    strands = StrandPass(native)
    strands.add_particles(
        [[[-140, 140, 10], [140, -140, 10]]], 1.5, [1, 0, 0], [0, 0, -1], view.eye
    )
    assert strands.resolve(view) < depth.size // 3
    assert np.all(rgb[:, :, 0].diagonal() > 0)
