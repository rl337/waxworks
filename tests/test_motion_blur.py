import pytest

from waxworks.rendering.macro_lens import MotionBlur


def test_temporal_subdivision():
    assert MotionBlur(0).times(2, 24) == (2,)
    assert MotionBlur(5, 0).times(2, 24) == (2,)
    for level in range(1, 11):
        ts = MotionBlur(level).times(0, 24)
        assert len(ts) == 2**level
        assert -1 / 96 < ts[0] < ts[-1] < 1 / 96
        assert ts == tuple(-t for t in reversed(ts))


def test_swept_coverage():
    np = pytest.importorskip("numpy")
    scratch = np.empty((2, 4), dtype="f")

    def moving(t):
        scratch.fill(0)
        scratch[int(t > 0)] = [1, 0, 0, 1]
        return scratch

    result = MotionBlur(3).apply(moving, 0, 24)
    np.testing.assert_allclose(result, [[0.5, 0, 0, 0.5]] * 2)
    assert scratch[1, 0] == 1
    with pytest.raises(ValueError):
        MotionBlur().apply(lambda t: np.zeros(1 if t < 0 else 2), 0, 24)


@pytest.mark.parametrize(
    "level,angle", [(-1, 180), (11, 90), (True, 90), (2, 361), (2, float("nan"))]
)
def test_invalid(level, angle):
    with pytest.raises(ValueError):
        MotionBlur(level, angle)
