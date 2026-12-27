"""MESH-27: intended shape dimensions derive cages, not vice versa."""

import json

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import build_injector
from waxworks.mesh import MeshTransform, SubdivisionSurface
from waxworks.models import SubdivisionCylinder, SubdivisionSphere
from waxworks.models.primitives import Box, Cylinder, Sphere


def radial_bounds(mesh, axes=(0, 1, 2)):
    """Exact radial extrema of delivered triangles, including their interiors."""
    xyz = np.asarray(mesh.vertices)[:, axes]
    tri = xyz[np.asarray(mesh.triangles)]
    if len(axes) == 2:
        # Cylinder caps include the axis: inspect only nonplanar-in-Z side faces.
        full = np.asarray(mesh.vertices)[np.asarray(mesh.triangles)]
        tri = tri[np.ptp(full[:, :, 2], axis=1) > 1e-10]
        minima = []
        for k in range(3):
            a, b = tri[:, k], tri[:, (k + 1) % 3]
            d = b - a
            t = np.clip(
                -np.einsum("ij,ij->i", a, d)
                / np.maximum(np.einsum("ij,ij->i", d, d), 1e-30),
                0,
                1,
            )
            minima.append(np.linalg.norm(a + t[:, None] * d, axis=1))
        return float(np.min(minima)), float(np.linalg.norm(tri, axis=2).max())
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    n = np.cross(b - a, c - a)
    n2 = np.einsum("ij,ij->i", n, n)
    proj = n * (np.einsum("ij,ij->i", a, n) / n2)[:, None]
    inside = np.ones(len(tri), dtype=bool)
    edges = []
    for p, q in ((a, b), (b, c), (c, a)):
        inside &= np.einsum("ij,ij->i", np.cross(q - p, proj - p), n) >= -1e-15
        d = q - p
        t = np.clip(-np.einsum("ij,ij->i", p, d) / np.einsum("ij,ij->i", d, d), 0, 1)
        edges.append(np.linalg.norm(p + t[:, None] * d, axis=1))
    lower = np.where(inside, np.linalg.norm(proj, axis=1), np.min(edges, axis=0))
    return float(lower.min()), float(np.linalg.norm(tri, axis=2).max())


def test_independently_derive_unit_sphere_profile_with_fixed_bounded_fit():
    base = SubdivisionSphere(1).subdivision_modifier(levels=1).materialize()
    direction = np.asarray(base.vertices)
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    group = np.repeat(np.arange(3), (8, 12, 6))

    def evaluate(scales):
        base.vertices = list(map(tuple, direction * scales[group, None]))
        return np.asarray(base.subdivision_modifier(levels=3).materialize().vertices)

    origin = evaluate(np.ones(3))
    basis = np.stack(
        [
            (evaluate(np.ones(3) + np.eye(3)[k] * 0.01) - origin) / 0.01
            for k in range(3)
        ],
        axis=2,
    )
    scales = np.full(3, 1.19)
    for _ in range(8):
        p = origin + np.einsum("vkg,g->vk", basis, scales - 1)
        r = np.linalg.norm(p, axis=1)
        jac = np.einsum("vk,vkg->vg", p, basis) / r[:, None]
        scales += np.linalg.lstsq(jac, 1 - r, rcond=None)[0]
    independent = direction * scales[group, None]
    np.testing.assert_allclose(
        Sphere(1).control_mesh().vertices, independent, atol=2e-12, rtol=0
    )
    assert len(independent) == 26 and len(base.faces) == 24


@pytest.mark.parametrize(
    "level,bound",
    [
        (0, 0.24),
        (1, 0.055),
        (2, 0.012),
        (3, 0.0035),
        (4, 0.004),
        (5, 0.0045),
        (6, 0.0045),
    ],
)
def test_sphere_delivered_surface_error_is_qualified_per_finite_level(level, bound):
    mesh = Sphere(1).subdivision_modifier(levels=level).triangulated()
    lower, upper = radial_bounds(mesh)
    assert max(abs(lower - 1), abs(upper - 1)) < bound


@pytest.mark.parametrize("n,bound", [(4, 0.017), (6, 0.0033), (8, 0.0013)])
def test_cylinder_nominal_radius_height_and_whole_delivered_side(n, bound):
    shape = Cylinder(radius_m=1, height_m=2, ring_vertices=n)
    delivered = shape.subdivision_modifier().triangulated()
    lower, upper = radial_bounds(delivered, (0, 1))
    assert max(abs(lower - 1), abs(upper - 1)) < bound
    assert (
        min(p[2] for p in delivered.vertices) == -1
        and max(p[2] for p in delivered.vertices) == 1
    )
    assert shape.control_radius_m > shape.radius_m
    # The alignment surface is not the larger authoring cage.
    assert max(p[0] for p in shape.control_mesh().vertices) > max(
        p[0] for p in delivered.vertices
    )


@pytest.mark.parametrize("factory", [Sphere, Cylinder])
def test_radius_scale_transform_and_named_set_domains(factory):
    a = factory(1).subdivision_modifier(vertex_set_name="refined")
    b = factory(2).subdivision_modifier(vertex_set_name="refined")
    aa, bb = a.materialize(), b.materialize()
    # Cylinder height is a separate semantic dimension; only radial dimensions scale.
    axes = (0, 1, 2) if factory is Sphere else (0, 1)
    np.testing.assert_allclose(
        np.asarray(bb.vertices)[:, axes],
        2 * np.asarray(aa.vertices)[:, axes],
        atol=2e-15,
        rtol=0,
    )
    assert aa.vertex_set("refined") == bb.vertex_set("refined")
    cage = factory(1).control_mesh()
    t = MeshTransform(translation_m=(0.5, 0.7, -0.1), rotation_degrees=(17, 23, 41))
    transformed = SubdivisionSurface(
        cage.transformed(t), levels=3, sharp_edges=factory(1).sharp_edges()
    ).materialize()
    np.testing.assert_allclose(
        transformed.vertices, aa.transformed(t).vertices, atol=2e-15, rtol=0
    )


@pytest.mark.parametrize("value", [0, -1, True, float("nan"), float("inf")])
def test_intent_radius_validation(value):
    for cls in (Sphere, Cylinder):
        with pytest.raises(ValueError):
            cls(radius_m=value)


def test_box_dimensions_and_legacy_cages_remain_exact():
    np.testing.assert_array_equal(
        np.ptp(Box((2, 4, 6)).subdivision_modifier().materialize().vertices, axis=0),
        (2, 4, 6),
    )
    raw = SubdivisionSphere(cage_radius_m=1)
    np.testing.assert_allclose(
        np.linalg.norm(raw.control_mesh().vertices, axis=1), 1, atol=1e-15, rtol=0
    )
    assert len(raw.control_mesh().vertices) == 8
    assert (
        SubdivisionSurface.from_dict(raw.subdivision_modifier().to_dict()).to_dict()
        == raw.subdivision_modifier().to_dict()
    )
    assert (
        SubdivisionCylinder(1, 2, 8).control_mesh().vertices
        == SubdivisionCylinder(cage_radius_m=1, height_m=2, ring_vertices=8)
        .control_mesh()
        .vertices
    )


def test_preferred_cli_shape_intent_and_explicit_legacy_paths(capsys):
    actions = build_injector().inject(AssetActions)
    for name, model in [
        ("sphere", Sphere(0.1)),
        ("cylinder", Cylinder(0.1)),
        ("box", Box()),
    ]:
        assert main(["assets", "primitive", "--shape", name]) == 0
        record = json.loads(capsys.readouterr().out)
        expected = actions.subdivision_primitive(model)
        assert record["recipe"] == expected.to_dict()
        assert record["result"]["levels"] == expected.levels
    assert main(["assets", "primitive", "--shape", "sphere", "--radius-m", "2"]) == 0
    record = json.loads(capsys.readouterr().out)
    assert record["recipe"] == Sphere(2).subdivision_modifier().to_dict()
    for name, model in [
        ("sphere", SubdivisionSphere(2)),
        ("cylinder", SubdivisionCylinder(2)),
    ]:
        assert (
            main(["assets", "primitive", "--shape", name, "--cage-radius-m", "2"]) == 0
        )
        record = json.loads(capsys.readouterr().out)
        assert record["recipe"] == model.subdivision_modifier(levels=2).to_dict()
    with pytest.raises(SystemExit):
        main(
            [
                "assets",
                "primitive",
                "--shape",
                "sphere",
                "--radius-m",
                "1",
                "--cage-radius-m",
                "2",
            ]
        )
