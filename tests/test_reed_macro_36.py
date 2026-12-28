import numpy as np

from waxworks.environment.meadow_macro import refine_fragment


def test_torn_edges_keep_diagonal_and_fade_to_parent():
    points = np.array(
        [[[0.0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 0], [1, 0, 0], [1, 1, 0]]]
    )

    def area(weight):
        mesh = refine_fragment(points, points, "membrane", weight)
        np.testing.assert_array_equal(mesh[1, 2, :3], mesh[4, 1, :3])
        np.testing.assert_allclose(mesh[:, :, :3], mesh[:, :, 3:])
        a, b, c = mesh[:, :, :3].transpose(1, 0, 2)
        signed = np.cross(b - a, c - a)[:, 2]
        assert np.all(signed > 0)
        return signed.sum() / 2

    assert area(0) == 1
    assert 0 < area(1) < area(0.5) < 1


def test_stem_refinement_preserves_end_caps_and_shared_edges():
    angle = np.arange(6) * np.pi / 3
    r = np.arange(11)[:, None]
    rings = np.stack(
        np.broadcast_arrays(r, np.cos(angle) + np.sin(r), np.sin(angle)), axis=-1
    )
    a, c = rings[:-1], rings[1:]
    b, d = np.roll(a, -1, axis=1), np.roll(c, -1, axis=1)
    points = np.stack([a, b, c, c, b, d], axis=2).reshape(-1, 3, 3)
    for weight in (0, 0.5, 1):
        mesh = refine_fragment(points, np.ones_like(points), "twig", weight)
        faces = mesh.reshape(10, 6, 2, 4, 3, 6)
        np.testing.assert_allclose(faces[0, :, 0, 0, 1, :3], (a[0] + b[0]) / 2)
        np.testing.assert_allclose(faces[-1, :, 1, 2, 0, :3], (c[-1] + d[-1]) / 2)
        np.testing.assert_array_equal(faces[:, :, 0, 1, 2], faces[:, :, 1, 0, 1])
        np.testing.assert_array_equal(faces[:-1, :, 1, 2, 0], faces[1:, :, 0, 0, 1])
