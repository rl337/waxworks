"""Replaceable coordinate strategies, captured ownership and Config/CLI injection."""

import json
import math
from dataclasses import dataclass

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import AffineMesh, MeshTransform, QuadSphereMesh
from waxworks.models import (
    QuadSphere,
    QuadSphereLayout,
    RadialCubeLayout,
    SpherifiedCubeLayout,
)


@pytest.mark.parametrize("layout", [RadialCubeLayout(), SpherifiedCubeLayout()])
@pytest.mark.parametrize("n", [1, 4, 12, 64])
def test_layout_unit_radius_symmetry_counts_and_exact_recipe_roundtrip(layout, n):
    recipe = QuadSphere(0.7, layout).mesh_modifier(divisions=n, vertex_set_name="owned")
    assert recipe.stored_vertex_count == 0
    part = recipe.materialize()
    assert (len(part.vertices), len(part.faces)) == (6 * n * n + 2, 6 * n * n)
    assert all(math.isclose(math.hypot(*p), 0.7, abs_tol=2e-15) for p in part.vertices)
    rounded = {tuple(round(v, 12) for v in p) for p in part.vertices}
    assert all(tuple(round(-v, 12) for v in p) in rounded for p in part.vertices)
    restored = QuadSphereMesh.from_dict(json.loads(json.dumps(recipe.to_dict())))
    assert restored.to_dict() == recipe.to_dict()
    assert restored.materialize().to_dict() == part.to_dict()
    placed = recipe.transform_modifier(MeshTransform(translation_m=(1, 2, 3)))
    assert (
        AffineMesh.from_dict(json.loads(json.dumps(placed.to_dict())))
        .materialize()
        .to_dict()
        == placed.materialize().to_dict()
    )


def test_distinct_coordinates_shared_topology_and_legacy_radial_exactness():
    radial = QuadSphere(1).mesh_modifier(divisions=4)
    other = QuadSphere(1, SpherifiedCubeLayout()).mesh_modifier(divisions=4)
    a, b = radial.materialize(), other.materialize()
    assert a.faces == b.faces and a.vertices != b.vertices
    expected = []
    for i in range(5):
        for j in range(5):
            for k in range(5) if i in (0, 4) or j in (0, 4) else (0, 4):
                p = (2 * i / 4 - 1, 2 * j / 4 - 1, 2 * k / 4 - 1)
                length = math.hypot(*p)
                expected.append(tuple(1 * (v / length) for v in p))
    assert a.vertices == expected
    assert radial.to_dict()["kind"] == "waxworks.quad-sphere/1"
    assert other.to_dict()["kind"] == "waxworks.quad-sphere/2"
    # No implicit membership transfer when a caller constructs a new layout.
    assert b.vertex_set_names() == ()


def test_caller_layout_is_captured_before_deferred_evaluation():
    class Choice(QuadSphereLayout):
        selected = RadialCubeLayout()

        def snapshot(self):
            return self.selected.snapshot()

        def unit_point(self, x, y, z):
            raise AssertionError("Mutable owner must not be retained/evaluated")

    choice = Choice()
    recipe = QuadSphere(1, choice).mesh_modifier(divisions=4)
    choice.selected = SpherifiedCubeLayout()
    assert (
        recipe.materialize().to_dict()
        == QuadSphere(1).control_mesh(divisions=4).to_dict()
    )


def test_custom_runtime_layout_has_explicit_persistence_and_numeric_boundary():
    @dataclass(frozen=True)
    class Custom(QuadSphereLayout):
        def snapshot(self):
            return self

        def unit_point(self, x, y, z):
            return RadialCubeLayout().unit_point(x, y, z)

    value = QuadSphere(1, Custom()).mesh_modifier(divisions=4)
    assert (
        value.materialize().vertices == QuadSphere(1).control_mesh(divisions=4).vertices
    )
    with pytest.raises(ValueError, match="persistence"):
        value.to_dict()

    @dataclass(frozen=True)
    class Bad(Custom):
        def unit_point(self, x, y, z):
            return (0, 0, 0)

    with pytest.raises(ValueError, match="unit-sphere"):
        QuadSphere(1, Bad()).control_mesh(divisions=4)
    record = QuadSphere(1, SpherifiedCubeLayout()).mesh_modifier(divisions=4).to_dict()
    record["layout"] = {"kind": "Python.callback"}
    with pytest.raises(ValueError, match="layout"):
        QuadSphereMesh.from_dict(record)


@pytest.mark.acceptance
def test_config_default_and_explicit_layout_reach_deferred_and_eager_cli(
    tmp_path, capsys
):
    class Config(WaxworksConfig):
        def get_quad_sphere_layout_class(self):
            return SpherifiedCubeLayout

    config = Config(workspace=tmp_path)
    actions = build_injector(config).inject(AssetActions)
    expected = QuadSphere(1, SpherifiedCubeLayout()).mesh_modifier(divisions=12)
    assert (
        actions.quad_sphere_modifier(radius_m=1, divisions=12).to_dict()
        == expected.to_dict()
    )
    assert (
        actions.quad_sphere_modifier(
            radius_m=1, divisions=12, layout=RadialCubeLayout()
        ).to_dict()["kind"]
        == "waxworks.quad-sphere/1"
    )
    assert (
        main(
            ["assets", "quad-sphere-modifier", "--radius-m", "1", "--divisions", "12"],
            config=config,
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out) == expected.to_dict()
    assert (
        main(
            ["assets", "mesh-quad-sphere", "--radius-m", "1", "--segments", "12"],
            config=config,
        )
        == 0
    )
    np.testing.assert_allclose(
        json.loads(capsys.readouterr().out)[0]["vertices"],
        expected.materialize().vertices,
        atol=0,
        rtol=0,
    )
    assert (
        main(
            [
                "assets",
                "quad-sphere-modifier",
                "--radius-m",
                "1",
                "--divisions",
                "12",
                "--layout",
                "radial",
            ],
            config=config,
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out)["kind"] == "waxworks.quad-sphere/1"


def test_builtin_subclass_cannot_silently_persist_as_its_parent():
    class Rotated(RadialCubeLayout):
        def unit_point(self, x, y, z):
            a, b, c = super().unit_point(x, y, z)
            return b, c, a

    value = QuadSphere(1, Rotated()).mesh_modifier(divisions=4)
    assert (
        value.materialize().vertices != QuadSphere(1).control_mesh(divisions=4).vertices
    )
    with pytest.raises(ValueError, match="persistence"):
        value.to_dict()
