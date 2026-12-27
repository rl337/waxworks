"""Harlan's original primitive workflow through shared actions and CLI."""

import json

import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import Mesh, MeshInstance, MeshTransform
from waxworks.models import Cylinder, MeshObject, UVSphere

pytestmark = pytest.mark.acceptance


def test_harlan_builds_deferred_quad_sphere_then_explicitly_materializes_via_cli(
    tmp_path, capsys
):
    from waxworks.mesh import QuadSphereMesh
    from waxworks.models import QuadSphere

    class MarkedActions(AssetActions):
        def quad_sphere_modifier(self, **kwargs):
            kwargs["vertex_set_name"] = "configured_generation"
            return super().quad_sphere_modifier(**kwargs)

    class Config(WaxworksConfig):
        def get_asset_actions_class(self):
            return MarkedActions

    config = Config(workspace=tmp_path)
    action = build_injector(config).inject(AssetActions)
    assert (
        main(
            ["assets", "quad-sphere-modifier", "--radius-m", "1", "--divisions", "12"],
            config=config,
        )
        == 0
    )
    recipe = json.loads(capsys.readouterr().out)
    expected = action.quad_sphere_modifier(radius_m=1, divisions=12)
    assert recipe == expected.to_dict()
    assert expected.stored_vertex_count == 0 and expected.logical_vertex_count == 866
    path = tmp_path / "sphere.json"
    path.write_text(json.dumps(recipe))
    assert (
        main(["assets", "materialize-mesh", "--input", str(path)], config=config) == 0
    )
    assert (
        json.loads(capsys.readouterr().out)
        == action.materialize_mesh(QuadSphereMesh.from_dict(recipe)).to_dict()
    )
    assert (
        main(
            ["assets", "mesh-quad-sphere", "--segments", "12", "--radius-m", "1"],
            config=config,
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out) == json.loads(
        json.dumps([QuadSphere(1).mesh(12)[0].to_dict()])
    )
    assert (
        main(
            [
                "assets",
                "quad-sphere-modifier",
                "--divisions",
                "64",
                "--max-vertices",
                "24577",
            ],
            config=config,
        )
        == 1
    )
    assert "budget" in capsys.readouterr().err


def test_harlan_bisects_then_keeps_symmetry_virtual_until_explicit_cli_materialization(
    tmp_path, capsys
):
    from waxworks.mesh import AffineMesh, MeshPlane, MirroredMesh, PolygonMesh

    class MarkedAction(AssetActions):
        def symmetry_modifier(self, *args, **kwargs):
            # Observable routing through the Config-owned action.
            kwargs["vertex_set_name"] = "configured_mirror"
            return super().symmetry_modifier(*args, **kwargs)

    class Config(WaxworksConfig):
        def get_asset_actions_class(self):
            return MarkedAction

    config = Config(workspace=tmp_path)
    action = build_injector(config).inject(AssetActions)
    source = PolygonMesh.from_mesh(UVSphere(0.12).mesh(12)[0]).with_vertex_set(
        "original"
    )
    plane = MeshPlane((0.075, 0, 0), (1, 0.2, 0.1))
    cut = action.bisect_mesh(source, plane, keep="negative", vertex_set_name="temple")
    path = tmp_path / "request.json"
    path.write_text(
        json.dumps(
            dict(
                source=source.to_dict(),
                plane=plane.to_dict(),
                keep="negative",
                vertex_set_name="temple",
            )
        )
    )
    assert main(["assets", "bisect-mesh", "--input", str(path)], config=config) == 0
    assert json.loads(capsys.readouterr().out) == cut.to_dict()
    virtual = action.symmetry_modifier(cut)
    path.write_text(json.dumps(dict(source=cut.to_dict())))
    assert (
        main(["assets", "symmetry-modifier", "--input", str(path)], config=config) == 0
    )
    recipe = json.loads(capsys.readouterr().out)
    assert recipe == virtual.to_dict()
    assert "configured_mirror" in recipe["vertex_sets"]
    assert "vertices" not in recipe
    restored = MirroredMesh.from_dict(recipe)
    for value in [
        restored,
        restored.transform_modifier(MeshTransform(scale=(0.8, 1, 1))),
    ]:
        path.write_text(json.dumps(value.to_dict()))
        assert (
            main(["assets", "materialize-mesh", "--input", str(path)], config=config)
            == 0
        )
        actual = json.loads(capsys.readouterr().out)
        assert actual == action.materialize_mesh(value).to_dict()
        assert actual["vertex_sets"]["configured_mirror"] == list(
            value.logical_vertex_set("configured_mirror").indices
        )
    assert isinstance(value, AffineMesh)
    with pytest.raises(ValueError):
        action.materialize_mesh(cut)
    path.write_text(json.dumps(virtual.to_dict()))
    assert (
        main(
            ["assets", "materialize-mesh", "--input", str(path), "--max-vertices", "1"],
            config=config,
        )
        == 1
    )
    assert "budget" in capsys.readouterr().err


@pytest.mark.parametrize(
    "kind,model,extra",
    [
        ("sphere", UVSphere(0.2), []),
        ("cylinder", Cylinder(0.2, 0.3), ["--height-m", ".3"]),
    ],
)
def test_cli_matches_eager_action_mesh_methods(tmp_path, capsys, kind, model, extra):
    config = WaxworksConfig(workspace=tmp_path)
    args = [
        "assets",
        "mesh-" + kind,
        "--radius-m",
        ".2",
        "--segments",
        "12",
        "--scale",
        "-1",
        "2",
        "1",
        "--rotate-deg",
        "10",
        "20",
        "30",
        "--translate-m",
        "0",
        "0",
        "1",
    ] + extra
    assert main(args, config=config) == 0
    actual = json.loads(capsys.readouterr().out)
    (source,) = build_injector(config).inject(AssetActions).mesh(model, 12)
    expected = source.scaled((-1, 2, 1)).rotated((10, 20, 30)).translated((0, 0, 1))
    assert actual == json.loads(json.dumps([expected.to_dict()]))


def test_cli_uses_configured_action_and_rejects_bad_transform(tmp_path, capsys):
    class MarkedAction(AssetActions):
        def mesh(self, *args, **kwargs):
            parts = super().mesh(*args, **kwargs)
            for p in parts:
                p.name = "configured-action"
            return parts

    class Config(WaxworksConfig):
        def get_asset_actions_class(self):
            return MarkedAction

    config = Config(workspace=tmp_path)
    assert main(["assets", "mesh-sphere", "--segments", "12"], config=config) == 0
    assert json.loads(capsys.readouterr().out)[0]["name"] == "configured-action"
    assert (
        main(["assets", "mesh-cylinder", "--scale", "1", "0", "1"], config=config) == 1
    )
    assert "nonzero" in capsys.readouterr().err


def test_action_rejects_unsupported_and_bad_models(tmp_path):
    action = build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)
    with pytest.raises(ValueError):
        action.mesh("sphere")

    class BadModel(MeshObject):
        def mesh(self, segments=64):
            return [Mesh("bad", "clay", [(0, 0, 0)] * 3, [(0, 1, 2)])]

    with pytest.raises(ValueError):
        action.mesh(BadModel(), 12)


def test_bulk_cli_uses_same_transform_action_and_reports_cpu_execution(
    tmp_path, capsys
):
    (source,) = UVSphere(0.1).mesh(12)
    path = tmp_path / "batch.json"
    path.write_text(
        json.dumps(
            dict(
                sources=[source.to_dict()],
                instances=[
                    dict(source_index=0),
                    dict(
                        source_index=0,
                        transform=dict(translation_m=[0, 0, 1], scale=[-1, 1, 1]),
                    ),
                ],
            )
        )
    )
    config = WaxworksConfig(workspace=tmp_path)
    assert (
        main(["assets", "transform-meshes", "--input", str(path)], config=config) == 0
    )
    actual = json.loads(capsys.readouterr().out)
    expected = (
        build_injector(config)
        .inject(AssetActions)
        .transform_meshes(
            [source],
            [
                MeshInstance(0),
                MeshInstance(
                    0, MeshTransform(translation_m=(0, 0, 1), scale=(-1, 1, 1))
                ),
            ],
        )
    )
    assert actual["meshes"] == json.loads(
        json.dumps([p.to_dict() for p in expected.meshes])
    )
    assert actual["source_count"] == 1 and actual["instance_count"] == 2
    assert actual["capabilities"]["backend"] == "python"
    assert actual["capabilities"]["gpu_execution"] is False
    path.write_text(
        json.dumps(dict(sources=[source.to_dict()], instances=[dict(source_index=7)]))
    )
    assert (
        main(["assets", "transform-meshes", "--input", str(path)], config=config) == 1
    )
    assert "source index" in capsys.readouterr().err


def test_harlan_names_edits_unions_and_deletes_through_actions_and_cli(
    tmp_path, capsys
):
    from waxworks.mesh import VertexBox, VertexIndices, VertexSet

    config = WaxworksConfig(workspace=tmp_path)
    actions = build_injector(config).inject(AssetActions)
    (source,) = actions.mesh(Cylinder(0.075, 0.18), 12, vertex_set_name="original")
    (unnamed,) = actions.mesh(Cylinder(0.075, 0.18), 12)
    assert unnamed.vertex_set_names() == ()
    bottom = VertexBox((-0.1, -0.1, -0.09), (0.1, 0.1, -0.09))
    named = source.with_vertex_set("bottom", bottom)
    combined = named.with_vertex_set(
        "original", named.vertex_set("bottom") | VertexIndices((0,))
    )
    assert combined.vertex_set("original") == source.vertex_set("original")
    result = actions.transform_meshes(
        [named],
        [
            MeshInstance(
                0,
                MeshTransform(scale=(0.55, 0.7, 1)),
                VertexSet("bottom"),
                (0, 0, -0.09),
                vertex_set_name="edited",
            )
        ],
    ).meshes[0]
    assert result.vertex_set("edited") == named.vertex_set("bottom")
    removed = actions.transform_meshes(
        [result],
        [
            MeshInstance(
                0,
                vertices=VertexSet("edited"),
                vertex_set_name="edited",
                membership="remove",
            )
        ],
    ).meshes[0]
    assert removed.vertex_set("edited").indices == ()
    assert removed.vertices == result.vertices
    encoded = json.loads(json.dumps(result.to_dict()))
    request = tmp_path / "named.json"
    request.write_text(
        json.dumps(
            dict(
                sources=[encoded],
                instances=[
                    dict(
                        source_index=0,
                        vertices={"name": "bottom"},
                        vertex_set_name="edited",
                        membership="remove",
                    )
                ],
            )
        )
    )
    assert (
        main(["assets", "transform-meshes", "--input", str(request)], config=config)
        == 0
    )
    cli = json.loads(capsys.readouterr().out)
    assert cli["meshes"] == json.loads(json.dumps([removed.to_dict()]))
    assert (
        main(
            [
                "assets",
                "mesh-cylinder",
                "--segments",
                "12",
                "--vertex-set-name",
                "generated",
            ],
            config=config,
        )
        == 0
    )
    generated = json.loads(capsys.readouterr().out)[0]
    assert generated["vertex_sets"]["generated"] == list(range(26))
    request.write_text(
        json.dumps(
            dict(source=encoded, vertices={"indices": [0]}, vertex_set_name="deleted")
        )
    )
    expected = actions.delete_mesh_vertices(
        result, VertexIndices((0,)), vertex_set_name="deleted"
    )
    assert (
        main(["assets", "delete-mesh-vertices", "--input", str(request)], config=config)
        == 0
    )
    assert json.loads(capsys.readouterr().out) == json.loads(
        json.dumps(expected.to_dict())
    )
    assert expected.vertex_set("deleted").indices == ()
    assert len(expected.vertices) == 25 and len(expected.triangles) == 36


def test_harlan_cuts_fresh_quad_cylinder_and_replays_named_loop_via_cli(
    tmp_path, capsys
):
    from waxworks.mesh import PolygonMesh, VertexIndices, VertexSet

    config = WaxworksConfig(workspace=tmp_path)
    action = build_injector(config).inject(AssetActions)
    source = Cylinder(0.075, 0.18).control_mesh(24).with_vertex_set("original")
    # Lower/upper endpoints at the positive-X seam are found from authored positions.
    lower = next(i for i, v in enumerate(source.vertices) if v == (0.075, 0.0, -0.09))
    upper = next(i for i, v in enumerate(source.vertices) if v == (0.075, 0.0, 0.09))
    expected = action.loop_cut_mesh(source, (lower, upper), vertex_set_name="jaw_loop")
    assert expected.vertex_set("original").indices == tuple(range(50))
    assert expected.vertex_set("jaw_loop").indices == tuple(range(50, 74))
    shaped = expected.scaled((0.8, 0.9, 1), vertices=VertexSet("jaw_loop"))
    assert shaped.vertices[:50] == source.vertices
    assert len(shaped.triangulated().triangles) == 144
    path = tmp_path / "loop.json"
    path.write_text(
        json.dumps(
            dict(
                source=source.to_dict(),
                seed_edge=[lower, upper],
                vertex_set_name="jaw_loop",
            )
        )
    )
    assert main(["assets", "loop-cut", "--input", str(path)], config=config) == 0
    actual = json.loads(capsys.readouterr().out)
    assert actual == expected.to_dict()
    restored = PolygonMesh(**actual)
    assert restored.vertex_set("jaw_loop") == VertexIndices(tuple(range(50, 74)))
    assert (
        restored.scaled((0.8, 0.9, 1), vertices=VertexSet("jaw_loop")).to_dict()
        == shaped.to_dict()
    )
    assert (
        main(
            ["assets", "loop-cut", "--input", str(path), "--max-vertices", "73"],
            config=config,
        )
        == 1
    )
    assert "budget" in capsys.readouterr().err
    with pytest.raises(ValueError, match="PolygonMesh"):
        action.loop_cut_mesh(source.triangulated(), (lower, upper))


def test_harlan_explicitly_fills_concave_cut_through_config_action_and_cli(
    tmp_path, capsys
):
    from waxworks.mesh import MeshPlane
    from waxworks.models import QuadSphere

    class MarkedAction(AssetActions):
        def bisect_mesh(self, source, plane, **kwargs):
            kwargs["vertex_set_name"] = "configured_cap"
            return super().bisect_mesh(source, plane, **kwargs)

    class Config(WaxworksConfig):
        def get_asset_actions_class(self):
            return MarkedAction

    config = Config(workspace=tmp_path)
    actions = build_injector(config).inject(AssetActions)
    source = QuadSphere(1).control_mesh(divisions=12)
    plane = MeshPlane((0.79, 0, 0))
    expected = actions.bisect_mesh(
        source, plane, keep="negative", cap_mode="star", quad_mode="piecewise"
    )
    request = dict(
        source=source.to_dict(),
        plane=plane.to_dict(),
        keep="negative",
        cap_mode="star",
        quad_mode="piecewise",
    )
    path = tmp_path / "cut.json"
    path.write_text(json.dumps(request))
    assert main(["assets", "bisect-mesh", "--input", str(path)], config=config) == 0
    assert json.loads(capsys.readouterr().out) == expected.to_dict()
    assert "configured_cap" in expected.vertex_set_names()
    request["cap_mode"] = "unsupported"
    path.write_text(json.dumps(request))
    assert main(["assets", "bisect-mesh", "--input", str(path)], config=config) == 1
    captured = capsys.readouterr()
    assert not captured.out and "cap_mode" in captured.err
