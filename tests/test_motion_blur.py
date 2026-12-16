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


def test_adaptive_dolly_reversal_and_cap():
    pytest.importorskip("numpy")
    from waxworks.rendering.macro_lens import AdaptiveShutter

    policy = AdaptiveShutter(2, MotionBlur(4, 180))
    for speed, count in [(0, 1), (96, 1), (192, 2), (385, 8), (1e5, 16)]:
        blur = policy.select(lambda t: [(0, 0), (t * speed, 0)], 0, 24)
        assert len(blur.times(0, 24)) == count
    assert policy.select(lambda t: [abs(t) * 192, 0], 0, 24).subdivisions == 1
    assert policy.select(lambda t: [0, float("nan")], 0, 24) == policy.limit
    with pytest.raises(ValueError):
        AdaptiveShutter(0)


def test_viewport_exposure_and_motion():
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    from waxworks.rendering.macro_lens import AdaptiveShutter
    from waxworks.rendering.viewport_motion import ViewportMotion

    rng = np.random.default_rng(22)
    img = rng.integers(10, 105, (180, 320, 3), dtype=np.uint8)
    policy = AdaptiveShutter(2, MotionBlur(3, 180))
    metric = ViewportMotion()
    size = (640, 360)
    bright = metric.measure(img, img * 2 + 10, size)
    assert metric.select(bright, policy).subdivisions == 0
    pan = metric.measure(img, np.roll(img, 6, axis=1), size)
    assert pan[0] == pytest.approx(12, abs=0.5)
    assert metric.select(pan, policy).subdivisions == 2
    motion = img.copy()
    motion[45:90, 80:120] = img[45:90, 74:114]
    small = metric.measure(img, motion, size)
    assert small[0] < 1 and small[1] > 8
    assert metric.select(small, policy).subdivisions >= 2
    assert metric.select(None, policy) == policy.limit
