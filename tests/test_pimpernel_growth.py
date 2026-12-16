"""Check the juvenile handoff, attached organs and absolute-time animation."""

import pytest

np = pytest.importorskip("numpy")
seed = pytest.importorskip("waxworks.environment.pimpernel")
growth = pytest.importorskip("waxworks.environment.pimpernel_growth")


def geometry(t):
    organs = growth.pose(t)
    by_name = {name: triangles for name, triangles, *_ in organs}
    assert len(by_name) == len(organs)
    return by_name


def ring(triangles, index):
    # The first triangle of each quad starts on its lower ring.
    if index * 32 == len(triangles):
        return triangles[-32::2, 2].mean(axis=0)
    return triangles[index * 32 : (index + 1) * 32 : 2, 0].mean(axis=0)


def test_handoff_preserves_existing_vertices():
    start = geometry(0)
    for name, triangles, *_ in seed.pose(seed.DURATION):
        if name.startswith("tip"):
            name = "main0/" + name[3:]
        np.testing.assert_allclose(start[name][: len(triangles)], triangles, atol=1e-12)


def test_opposite_leaves_and_axillary_attachments():
    for t in (0, 6.25, 13, 20.5, 24):
        organs = geometry(t)
        axis = organs["root-to-tip"]

        def node(index):
            return ring(axis, 82 + index * growth.STEPS)

        for i, parent in enumerate((0, 0, 1, 1)):
            branch = organs[f"lateral{i}/stem"]
            np.testing.assert_allclose(ring(branch, 0), node(parent), atol=1e-12)
        for i, parent in enumerate((3, 4, 4, 5)):
            np.testing.assert_allclose(
                ring(organs[f"bud{i}-pedicel"], 0), node(parent), atol=1e-12
            )
        for j in range(7):
            tips = []
            for sign in (-1, 1):
                leaf = organs[f"main{j}/{sign}"]
                columns = 24 if j == 0 else 48
                base = leaf[: columns * 2 : 2, 0]
                # The blade overlaps the sidewall just inside the node.
                offset = base[columns // 2] - node(j + 1)
                ring_index = 82 + (j + 1) * growth.STEPS
                section = (
                    axis[ring_index * 32 : (ring_index + 1) * 32 : 2, 0]
                    if j < 6
                    else axis[-32::2, 2]
                )
                radius = np.linalg.norm(section - node(j + 1), axis=1).mean()
                assert 0.88 * radius < np.linalg.norm(offset[:2]) < 0.94 * radius
                assert abs(offset[2]) < 0.002
                tips.append(leaf[-1, 1, :2] - node(j + 1)[:2])
            assert np.dot(*tips) < 0


def test_buds_extend_and_replay_without_topology_changes():
    first = geometry(12)
    last = geometry(24)
    replay = geometry(12)
    assert last.keys() == first.keys()
    for name, triangles in first.items():
        assert last[name].shape == triangles.shape
        assert np.isfinite(last[name]).all()
        np.testing.assert_array_equal(triangles, replay[name])
    for i in range(4):
        for j in range(5):
            name = f"bud{i}-lobe{j}"
            assert np.ptp(first[name], axis=(0, 1)).max() < 0.01
            assert np.ptp(last[name], axis=(0, 1)).max() > 1
    with pytest.raises(ValueError):
        growth.pose(25)


def test_packed_cotyledons_rise_green_and_abscise():
    def parts(t):
        return {o[0]: o for o in seed.pose(t)}

    closed, raised, expanded = map(parts, (0, 6.2, 14))
    for sign in (-1, 1):
        key = f"cotyledon{sign}"
        lobe = closed[key][1]
        assert np.ptp(lobe, axis=(0, 1)).min() > 0.29
        assert np.ptp(lobe[:, :, 0]) > 0.85
        assert (lobe[:, :, 1] * sign > 0).all()
        assert raised[key][1][:, :, 2].mean() > lobe[:, :, 2].mean() + 0.4
        assert expanded[key][2][:, 1].mean() > expanded[key][2][:, 0].mean()
        assert expanded[key][1].shape == geometry(10)[key].shape
        assert geometry(10)[key][:, :, 2].max() < 1
        assert geometry(2)[key][:, :, 2].min() > 2


def test_central_tip_and_lateral_leaf_bases_survive_emergence():
    for t in (7, 10, 12, 15):
        sample = {o[0]: o[1] for o in seed.pose(t)}
        _, _, node, second, apex = seed.sample_guide_curve(t)
        assert sample["apex"][:, :, 2].max() > apex[2]
        for prefix, origin in [("true", second), ("tip", apex)]:
            roots = [
                sample[prefix + str(sign)][24, 0, :2] - origin[:2] for sign in (1, -1)
            ]
            assert np.dot(*roots) < 0
            assert min(map(np.linalg.norm, roots)) > 0.02
