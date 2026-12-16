"""Geometry and timing checks for the continuous juvenile plant study."""

from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
plant = pytest.importorskip("waxworks.environment.pimpernel")


def test_coat_swelling_split_and_rest():
    def halves(t):
        return [plant.coat(t, sign)[1].reshape(-1, 3) for sign in (-1, 1)]

    a, b = halves(0)
    assert 1 < np.ptp(a[:, 0]) < 1.5
    assert np.ptp(halves(2.4)[0][:, 0]) > np.ptp(a[:, 0])
    assert np.allclose(a[0], b[0])
    left, right = halves(5)
    assert np.linalg.norm(left[0] - right[0]) > 0.3
    for x, y in zip(halves(8), halves(15)):
        assert np.array_equal(x, y)


def test_contact_anchor_and_shared_neck():
    # Compare the same buried path coordinate, independent of tip length.
    for t in (6, 6.5, 7, 10, 14):
        length = 0.015 + 0.985 * plant.ramp(t, 3, 7.6)
        assert np.allclose(plant.root(t, 0.53 / length), plant.root(15, 0.53))
        mesh = plant.plant_axis(t)[0]
        split = mesh.face_regions["radicle"][1]
        assert split == mesh.face_regions["stem"][0]
        assert (
            len(set(mesh.faces[:split].ravel()) & set(mesh.faces[split:].ravel())) == 16
        )
        corner_attributes = []
        axis = plant.pose(t, corner_attributes=corner_attributes)[0]
        assert np.array_equal(axis[1], mesh.vertices[mesh.faces])
        assert np.allclose(
            corner_attributes[0][:, :, 3], mesh.vertex_weights["shoot"][mesh.faces]
        )
        assert np.array_equal(
            axis[3][split - 31 : split : 2, 2], axis[3][split : split + 32 : 2, 0]
        )
    assert plant.root(3, 1)[2] > 0 > plant.root(6, 1)[2]


def test_persistent_organs_at_shutter_times_and_seek():
    final = plant.pose(15)
    assert len({organ[0] for organ in final}) == 10
    assert "apex" in {organ[0] for organ in final}
    for t in (0, 3.25, 5.81, 9.02, 13.4, 15, 5.81):
        sample = plant.pose(t)
        for (name, faces, colors, normals, _), last in zip(sample, final, strict=True):
            assert name == last[0] and faces.shape == last[1].shape
            assert np.isfinite(faces).all() and np.isfinite(colors).all()
            assert normals.shape == faces.shape
            assert np.all(np.linalg.norm(normals.astype(float), axis=-1) > 125)
    for prefix in ("cotyledon", "true", "tip"):
        blades = [o[1] for o in final if o[0].startswith(prefix)]
        assert len(blades) == 2
        assert all(np.ptp(faces[:, :, 0]) > 0.4 for faces in blades)
    with pytest.raises(ValueError):
        plant.pose(-0.01)


def test_framing_and_replay(monkeypatch):
    pytest.importorskip("imageio_ffmpeg")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from pimpernel_study import KEYS, LOCK, SIZE, camera, locked, packet

    for i in KEYS:
        t = i / 24
        scene = packet(t)[0]
        points = np.frombuffer(scene.vertices, "<f4").reshape(-1, 3)
        for c, (w, h) in ((camera(t), SIZE), (locked(), LOCK)):
            f = np.array([-0.22, 1.0, -c["tilt"]])
            f /= np.linalg.norm(f)
            right = np.cross(f, [0, 0, 1])
            right /= np.linalg.norm(right)
            relative = points[points[:, 2] >= 0] - [c["target_x"], 0, c["target_z"]]
            screen = relative @ np.stack([right, np.cross(right, f)]).T
            screen *= (
                c["distance"] / (relative @ f + c["distance"])[:, None] / c["span"]
            )
            assert abs(screen * [1, w / h]).max() < 0.48, (i, c)
    saved = packet(3.25)[0].vertices
    packet(12)
    assert packet(3.25)[0].vertices == saved


def test_weighted_collar_preserves_anchors_and_spreads_bend():
    weights = plant.collar_weights(np.arange(71))
    assert np.allclose(weights.sum(axis=1), 1)
    assert not weights[:31, 1].any()
    assert not weights[47:, 0].any()
    assert np.all(np.diff(weights[:, 1]) >= 0)
    for t in np.linspace(4, 12, 97):
        path = plant.root_shoot_centerline(t)[0]
        assert np.allclose(path[:31], plant.root(t, np.linspace(0, 1, 41))[::-1][:31])
        assert np.allclose(path[47:], plant.shoot(t)[0][7:])
        tangent = np.diff(path[29:49], axis=0)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        assert (tangent[:-1] * tangent[1:]).sum(1).min() > np.cos(np.deg2rad(10))


def test_invalid_focus_behind_lens_rejected():
    from waxworks.rendering.metal_motion import MetalMotionProbe

    renderer = object.__new__(MetalMotionProbe)
    with pytest.raises(ValueError, match="lens"):
        renderer.render_macro(
            None,
            b"",
            1,
            1,
            samples=1,
            target_x=0,
            target_z=0,
            distance=0.01,
            tilt=1,
            aperture=0.001,
            span=0.01,
            focus_offset=-0.01,
        )


def test_one_rest_mesh_for_growth_and_leaf_attachments():
    binding = plant.root_shoot_deformer()
    assert len(binding.rest_heights) == 90
    for t in (0, 4.5, 6.1, 8.5, 12.5, 15):
        mesh, *nodes = plant.plant_axis(t)
        assert binding is plant.root_shoot_deformer()
        assert np.array_equal(mesh.faces, binding.rest_mesh.faces)
        centres = mesh.vertices.reshape(90, 16, 3).mean(1)
        assert np.allclose(centres, plant.sample_guide_curve(t)[0])
        assert np.allclose(centres[[70, 82, 89]], nodes)


def test_interveinal_folds_leave_midrib_and_margin_in_place():
    def points(maturity, **settings):
        return plant.blade(
            "test", np.zeros(3), 0, 8, 3, 0, 1, False, maturity, **settings
        )[1]

    np.testing.assert_array_equal(points(0), points(0, corrugation=0))
    relief = points(1, corrugation=0) - points(1)
    np.testing.assert_allclose(relief[:, :, :2], 0)
    drops = relief[::2, 0, 2].reshape(32, 24)
    np.testing.assert_allclose(drops[:, [0, 12]], 0)
    assert 0.035 < drops.max() < 0.09
    # Several shallow troughs along the blade, separated by raised ribs.
    section = drops[:, 18]
    peaks = (section[1:-1] > section[:-2]) & (section[1:-1] > section[2:])
    assert peaks.sum() >= 4


def test_raised_scales_and_colour_match_at_both_seed_coat_seams():
    for a, b in zip(plant.coat_profile(-1)[1:], plant.coat_profile(1)[1:], strict=True):
        np.testing.assert_allclose(a[:, [0, -1]], b[:, [0, -1]], atol=1e-12)


def test_progressive_tear_and_delayed_coat_release():
    a, _ = plant._coat_points(2.5, -1)
    b, _ = plant._coat_points(2.5, 1)
    np.testing.assert_allclose(a[:, [0, -1]], b[:, [0, -1]], atol=1e-10)
    assert np.ptp(a[:, 0, 1]) > 0.1
    _, front = plant._coat_points(3.55, 1)
    assert front[0, 0] > 0 and front[-1, 0] == 0
    for sign in (-1, 1):

        def height(t):
            return plant.coat(t, sign)[1][:, :, 2].mean()

        assert height(6.35) > height(4) + 0.75
        assert height(8) < height(6.9) - 0.7

        def thickness(t):
            return np.ptp(plant.cotyledon(t, plant.shoot(t)[1], sign)[1][:, :, 1])

        assert thickness(6.95) < thickness(6.35) * 0.8
