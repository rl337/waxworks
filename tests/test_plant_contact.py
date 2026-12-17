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


def test_wrinkling_lobes_clear_sepals_at_the_reported_time(monkeypatch):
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
    # The ovary stays small through release, so contact may be unnecessary.
    assert np.min(reactions) >= -1e-10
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


@pytest.mark.parametrize("index", range(4))
def test_corolla_area_and_solid_clearance_through_release(index):
    def areas(petals):
        a, b, c = petals.transpose(2, 0, 1, 3)
        return np.linalg.norm(np.cross(b - a, c - a), axis=-1).sum(1) * 0.5

    for t in np.r_[7.0, np.arange(7.25, 10.8, 0.25), 10.8, np.arange(260, 286) / 24]:
        path, x, y, axis = fruit.flower_frame(index, t)
        frame = np.column_stack([x, y, axis])
        parts = {
            name: (tri - path[-1]) @ frame
            for name, tri, *_ in fruit.reproductive(index, t, None)
            if any(
                k in name
                for k in ("lobe", "sepal", "lid", "bowl", "filament", "anther", "hair")
            )
        }
        lobes = np.stack([p for n, p in parts.items() if "lobe" in n])
        if t == 7:
            rest = areas(lobes)
        np.testing.assert_allclose(areas(lobes), rest, rtol=0.05)
        # Test whole triangles against a cylinder enclosing the actual fruit.
        p = np.concatenate(
            [
                faces
                for name, faces in parts.items()
                if any(k in name for k in ("lobe", "filament", "hair", "anther"))
            ]
        )
        cap = np.concatenate(
            [p for n, p in parts.items() if n.endswith(("lid", "bowl"))]
        )
        radius = np.linalg.norm(cap[:, :, :2], axis=-1).max()
        direction = p[:, :, :2].mean(1)
        direction /= np.maximum(np.linalg.norm(direction, axis=1, keepdims=True), 1e-12)
        radial = (p[:, :, :2] * direction[:, None]).sum(-1).min(1)
        assert (
            (radial > radius + 0.03)
            | (p[:, :, 2].min(1) > cap[:, :, 2].max() + 0.03)
            | (p[:, :, 2].max(1) < cap[:, :, 2].min() - 0.03)
        ).all()
        if t >= 10.8:
            sepals = np.concatenate([p for n, p in parts.items() if "sepal" in n])
            lo, hi = sepals.min(1) - 0.015, sepals.max(1) + 0.015
            a, b = p.min(1), p.max(1)
            near = ((a < hi.max(0)) & (b > lo.min(0))).all(1)
            assert not ((a[near, None] < hi) & (b[near, None] > lo)).all(-1).any()


def test_blade_material_coordinates_and_margin_variation():
    organs = fruit.mature()[0]
    topology = tuple((name, len(p)) for name, p, *_ in organs)
    uv = textures.blade_coordinates(topology)
    start = 0
    damaged = []
    for name, p, rgb, _, bump in organs:
        coords = uv[start : start + len(p)]
        start += len(p)
        if name.startswith("main"):
            assert bump > 0
            assert np.all(coords[::2, 2] == -coords[1::2, 2])
            assert abs(coords[0, 2]) in (32, 64)
            np.testing.assert_allclose(coords[0, :2], [0, -1])
            damaged.append((rgb[:, 0] > rgb[:, 1]).any())
        elif name.startswith("bud"):
            assert not coords.any()
    assert any(damaged) and not all(damaged)


def _triangles_cross(a, b):
    # Both meshes are in the same flower-local frame. Only
    # candidate pairs whose triangle bounds overlap need edge tests.
    al, ah = a.min(1), a.max(1)
    bl, bh = b.min(1), b.max(1)
    ia = np.where(((al < bh.max(0)) & (ah > bl.min(0))).all(1))[0]
    if not len(ia):
        return False
    mask = (al[ia, 2, None] < bh[:, 2]) & (ah[ia, 2, None] > bl[:, 2])
    for k in (0, 1):
        mask &= (al[ia, k, None] < bh[:, k]) & (ah[ia, k, None] > bl[:, k])
    i, j = np.nonzero(mask)
    if not len(i):
        return False
    aa, bb = a[ia[i]], b[j]
    # In each direction test edges crossing the opposing face plane,
    # then check whether the crossing lies inside all three sides.
    for first, second in ((aa, bb), (bb, aa)):
        normal = np.cross(second[:, 1] - second[:, 0], second[:, 2] - second[:, 0])
        d = ((first - second[:, :1]) * normal[:, None]).sum(-1)
        pairs, edges = np.where(d * np.roll(d, -1, axis=1) < 0)
        if not len(pairs):
            continue
        start = first[pairs, edges]
        end = first[pairs, (edges + 1) % 3]
        w = d[pairs, edges] / (d[pairs, edges] - d[pairs, (edges + 1) % 3])
        hit = start + w[:, None] * (end - start)
        tri = second[pairs]
        sides = np.cross(np.roll(tri, -1, axis=1) - tri, hit[:, None] - tri)
        if ((sides * normal[pairs, None]).sum(-1) >= 0).all(1).any():
            return True
    return False


@pytest.mark.parametrize("index", range(4))
def test_scarlet_lobes_clear_the_calyx_during_opening(index):
    delay = (1.65, 0, 0.81, 3.32)[index]
    for frame in range(int(delay * 24), int((delay + 4) * 24) + 1):
        t = max(0, frame / 24 - delay)
        path, x, y, axis = fruit.flower_frame(index, t)
        parts = list(fruit.reproductive(index, t, None))

        def faces(part):
            mesh = np.concatenate([p for name, p, *_ in parts if part in name])
            return (mesh - path[-1]) @ np.column_stack([x, y, axis])

        for name, _, rgb, *_ in parts:
            if "lobe" in name:
                assert rgb[:, 0].mean() > 2 * rgb[:, 1].mean()
        assert not _triangles_cross(faces("lobe"), faces("sepal")), (index, t)


def test_pimpernel_ages_from_older_tips_through_seed_set():
    def colors(organs):
        return {
            name: rgb
            for name, _, rgb, *_ in organs
            if name.startswith(("main", "true", "lateral"))
        }

    first = colors(fruit.juvenile(24 - 1 / 24))
    bloom = colors(fruit.pose(0))
    ripe = colors(fruit.pose(21))
    replay = colors(fruit.pose(0))
    for name, green in first.items():
        np.testing.assert_array_equal(green, bloom[name])
        np.testing.assert_array_equal(green, replay[name])

    def yellow(rgb):
        return np.mean(rgb[:, 0] > rgb[:, 1])

    for sign in ("1", "-1"):
        new = "main6/" + sign
        assert yellow(bloom[new]) == yellow(ripe[new]) == 0
        old = "true" + sign
        assert yellow(bloom[old]) < yellow(ripe[old])
        assert yellow(bloom[old][-384:]) > yellow(bloom[old][:384])
    # Brown tissue is localised at the edge of an older blade.
    blade = ripe["main0/-1"].reshape(32, 24, 2, 3)
    brown = blade[..., 0] > 1.65 * blade[..., 1]
    assert 0 < brown.mean() < 0.15
    assert not brown[:24, 4:-4].any()


@pytest.mark.parametrize("t", [2.5, 3.5, 4.33, 5.1, 6.35, 6.9, 7.25])
def test_cotyledons_fill_the_coat_and_clear_the_fracture(t):
    plant = textures.pimpernel
    organs = plant.pose(t)
    coats = [p for n, p, *_ in organs if n.startswith("coat")]
    lobes = [p for n, p, *_ in organs if n.startswith("cotyledon")]
    for shell in coats:
        for lobe in lobes:
            assert not _triangles_cross(shell, lobe)
    if t <= 6.35:
        outer = np.concatenate(coats).reshape(-1, 3)
        inner = np.concatenate(lobes).reshape(-1, 3)
        assert np.all(np.ptp(inner, axis=0) > 0.85 * np.ptp(outer, axis=0))
        np.testing.assert_allclose(inner.mean(0), outer.mean(0), atol=0.04)


@pytest.mark.parametrize("t", [2.5, 3.5, 4.33, 5.1, 6.35, 6.7])
def test_lined_coat_has_room_for_folded_reserves(t):
    from scripts.bench_seed import lined_lobe, shell_layers

    plant = textures.pimpernel
    for sign in (-1, 1):
        _, tri, pigment, *_ = plant.coat(t, sign)
        _, inner, rim = shell_layers(tri, pigment, plant.UP, levels=0)
        lobe = plant.cotyledon(t, plant.shoot(t)[1], sign)[1]
        fitted = lined_lobe(lobe, t, np.eye(3), 0)
        assert not _triangles_cross(inner[..., :3], fitted)
        assert not _triangles_cross(rim[..., :3], fitted)
