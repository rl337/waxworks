"""Physical shell contact and material-space continuity for the flower study."""

from types import SimpleNamespace

import pytest

np = pytest.importorskip("numpy")
fruit = pytest.importorskip("waxworks.environment.pimpernel_fruit")
contact = pytest.importorskip("waxworks.environment.shell_contact")
textures = pytest.importorskip("waxworks.environment.plant_textures")


def test_crossing_faces_with_no_vertex_inside_the_other_layer():
    def sheet(width, height, z):
        x, y = np.meshgrid([-width, width], [-height, height])
        return np.stack([x, y, np.full_like(x, z)], axis=-1)[None]

    petal = sheet(0.8, 0.1, -0.1)
    sepal = sheet(0.1, 0.8, 0.0)
    a, b = contact.separate(petal, sepal, np.eye(3))
    assert a[..., 2].min() - b[..., 2].max() >= 0.06 - 1e-12
    assert a[..., 2].min() > -0.1 and b[..., 2].max() < 0
    np.testing.assert_array_equal(a[..., :2], petal[..., :2])
    # A separated layer has no spurious attraction to its neighbour.
    clear = petal + [0, 0, 1]
    untouched, other = contact.separate(clear, sepal, np.eye(3))
    np.testing.assert_array_equal(untouched, clear)
    np.testing.assert_array_equal(other, sepal)
    # Lock the stiffer layer completely.
    moved, fixed = contact.separate(petal, sepal, np.eye(3), upper_share=1)
    np.testing.assert_array_equal(fixed, sepal)
    assert moved[..., 2].min() >= 0.06 - 1e-12


def test_shrinking_lobes_clear_sepals_at_the_reported_time(monkeypatch):
    reactions = []

    def inspect(upper, lower, frame):
        a, b = contact.separate(upper, lower, frame)

        # Independently bound all opposing quad pairs, including between
        # vertices, with an axis-aligned box in the flower's local frame.
        def bounds(points):
            p = points @ frame
            quads = np.stack(
                [p[:, :-1, :-1], p[:, 1:, :-1], p[:, :-1, 1:], p[:, 1:, 1:]], axis=-2
            ).reshape(-1, 4, 3)
            return quads.min(1), quads.max(1)

        lo, hi = bounds(a)
        base, top = bounds(b)
        # Group by sepal so most non-overlapping patches are discarded.
        for bottom, cap in zip(base.reshape(5, -1, 3), top.reshape(5, -1, 3)):
            select = (
                (lo[:, 2] < cap[:, 2].max() + 0.06 - 1e-9)
                & (lo[:, 0] < cap[:, 0].max() + 0.06)
                & (hi[:, 0] > bottom[:, 0].min() - 0.06)
                & (lo[:, 1] < cap[:, 1].max() + 0.06)
                & (hi[:, 1] > bottom[:, 1].min() - 0.06)
            )
            box_min, box_max = lo[select, None], hi[select, None]
            overlap = box_min[:, :, 2] < cap[:, 2] + 0.06 - 1e-9
            for dim in (0, 1):
                overlap &= (box_min[:, :, dim] < cap[:, dim] + 0.06) & (
                    box_max[:, :, dim] > bottom[:, dim] - 0.06
                )
            assert not overlap.any()
        reactions.append(
            np.concatenate(
                [
                    ((a - upper) @ frame[:, 2]).ravel(),
                    ((lower - b) @ frame[:, 2]).ravel(),
                ]
            )
        )
        return a, b

    monkeypatch.setattr(fruit, "separate", inspect)
    for frame in range(7 * 24, 259):
        list(fruit.reproductive(1, frame / 24, np.zeros(12)))
    assert len(reactions) == 91
    assert max(reactions[24]) > 0.1
    assert np.max(np.abs(np.diff(reactions, axis=0))) < 0.15


def test_rest_positions_follow_organs_across_topology_and_pose_changes():
    def organ(sample, name):
        return next(o for o in sample if o[0] == name)

    def check(start, end, name):
        a, b = organ(start, name), organ(end, name)
        assert not np.array_equal(a[1], b[1])
        assert textures.rest_positions([a]) == textures.rest_positions([b])
        assert textures.rest_positions([a, b]) == textures.rest_positions([a]) * 2

    check(textures.pimpernel.pose(0), textures.pimpernel.pose(4), "coat1")
    check(
        textures.pimpernel_growth.pose(4), textures.pimpernel_growth.pose(20), "main2/1"
    )
    flower = fruit.pose(5)
    ripe = fruit.pose(18.5)
    for name in ("bud1-bowl", "bud1-pedicel", "bud1-sepal1", "bud1-lid"):
        check(flower, ripe, name)
    check(ripe, fruit.pose(20.4), "seed-0")
    a = organ(textures.pimpernel.pose(15), "root-to-tip")
    b = organ(flower, "root-to-tip")
    assert textures.rest_positions([b]).startswith(textures.rest_positions([a]))
    with pytest.raises(ValueError, match="rest topology"):
        textures.rest_positions([("coat1", a[1][:1])])


@pytest.mark.parametrize("size", [35, 72])
def test_renderer_validates_rest_buffer_size(size):
    from waxworks.rendering.metal_motion import MetalMotionProbe

    renderer = object.__new__(MetalMotionProbe)
    pose = SimpleNamespace(order=range(1), rest_positions=bytes(size))
    with pytest.raises(ValueError, match="rest positions"):
        renderer.render_macro(
            pose,
            bytes(12),
            8,
            8,
            samples=1,
            target_x=0,
            target_z=0,
            tilt=1,
            distance=0.01,
            span=0.005,
            aperture=0,
        )
