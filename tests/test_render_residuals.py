"""PERF-12 research diagnostic fixtures. Requires the render study extras."""

import pytest

np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")
compare = pytest.importorskip("scripts.render_residuals").compare


@pytest.fixture
def takes(tmp_path):
    paths = tmp_path / "a", tmp_path / "b"
    for path in paths:
        path.mkdir()
        for i in range(3):
            Image.new("RGB", (8, 8), (100, 100, 100)).save(path / f"{i:04}.png")
    return paths


@pytest.mark.parametrize(
    "changes,expected",
    [
        ([], {}),
        ([(0, 1, 2, 8)], {}),
        ([(1, 1, 2, 9)], {"peak": 9, "flicker": 9}),
        ([(1, 0, 0, 4), (1, 2, 0, 4), (1, 1, 1, 4)], {"cluster": 3}),
        ([(i, 3, 4, 5) for i in range(3)], {"consecutive": 3}),
        ([(0, 6, 7, -5), (1, 6, 7, 5)], {"consecutive": 2, "flicker": 10}),
        ([(0, 1, 2, 5), (2, 1, 2, 5)], {}),
        ([(1, x, y, 4) for x in range(8) for y in range(8)], {"cluster": 64}),
    ],
)
def test_gate(takes, changes, expected):
    for frame, x, y, delta in changes:
        path = takes[1] / f"{frame:04}.png"
        with Image.open(path) as img:
            img.putpixel((x, y), (100, 100 + delta, 100))
            img.save(path)
    result = compare(*takes, 0, 3)
    assert result["passed"] == (not expected)
    assert {key for row in result["frames"] for key in row["failed"]} == expected.keys()
    for key, value in expected.items():
        assert result["maxima"][key] == value
    if "peak" in expected:
        assert result["frames"][1]["peak"] == (9, [1, 2])


@pytest.mark.parametrize("fault", ["missing", "corrupt", "size", "settings"])
def test_invalid(takes, fault):
    path = takes[1] / "0001.png"
    if fault == "missing":
        path.unlink()
    elif fault == "corrupt":
        path.write_bytes(b"oops")
    elif fault == "size":
        Image.new("RGB", (9, 8)).save(path)
    else:
        for i, folder in enumerate(takes):
            (folder / "settings.txt").write_text(str(dict(spp=i + 1)))
    with pytest.raises((ValueError, OSError)):
        compare(*takes, 0, 3)


def test_sparse_frames_do_not_imply_temporal_adjacency(takes):
    original, candidate = takes
    for f in (0, 2):
        path = candidate / f"{f:04}.png"
        with Image.open(path) as im:
            im.putpixel((0, 0), (105, 100, 100))
            im.save(candidate / f"{f:06}.png")
        path.unlink()
    report = compare(original, candidate, 0, 3, frames=[2, 0])
    assert report["passed"]
    assert report["maxima"]["consecutive"] == 1
    assert len(compare(original, candidate, 0, 3, frames=[2])["frames"]) == 1
