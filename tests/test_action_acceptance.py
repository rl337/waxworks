"""Persona acceptance walks through real shared application actions.

Public-service numerical tests remain component tests; CLI tests cover adapters.
All authored inputs and run artifacts here are temporary or in-memory.
"""

import json
import subprocess
import sys
import zipfile
from dataclasses import replace

import pytest

from waxworks.actions import (
    AssetActions,
    FrameActions,
    GeneratorActions,
    InfoActions,
    OperatorActions,
    ProjectActions,
    SceneActions,
)
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.container_catalog import container_shapes
from waxworks.assets.minimalist_office_look import minimalist_office_look
from waxworks.di import WaxworksConfig, build_injector
from waxworks.environment.weather import WeatherKey, WeatherTimeline
from waxworks.paths import RepoRoot
from waxworks.rendering.dielectric import DielectricMaterial
from waxworks.rendering.material_study import study_request
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.render_contract import RenderStopped

pytestmark = pytest.mark.acceptance


class AcceptanceConfig(WaxworksConfig):
    def get_renderer_class(self):
        return PythonRenderer


@pytest.fixture
def host(tmp_path):
    return build_injector(
        AcceptanceConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    )


def test_harlan_dace_build_variants_and_look_without_changing_sources(host):
    assets = host.inject(AssetActions)
    assert host.inject(InfoActions).show()["catalog_assets"] == len(assets.list()["assets"])
    assert "waxworks.desk_lamp" in assets.list()["assets"]
    definition = assets.show(asset_id="waxworks.desk_lamp")
    detail = assets.instantiate(
        {"asset_id": "waxworks.desk_lamp", "parameters": {"height_m": 0.5, "lit": True}}
    )
    blockout = assets.instantiate(
        {
            "asset_id": "waxworks.desk_lamp",
            "construction": "primitive_blockout",
            "parameters": {"height_m": 0.5},
        }
    )
    assert detail["parameters"]["height_m"] == blockout["parameters"]["height_m"] == 0.5
    assert blockout["parts"][0]["part_id"] == "blockout"
    assert assets.show(asset_id="waxworks.desk_lamp") == definition
    with pytest.raises(AssetCompileError):
        assets.instantiate(
            {"asset_id": "waxworks.desk_lamp", "parameters": {"unknown": 1}}
        )
    scene = assets.instantiate({"scene_id": "waxworks.minimalist_office"})
    look = minimalist_office_look()
    original = assets.produce_look(look, scene)
    changed = assets.produce_look(look, scene, {"world": {"strength": 0.3}})
    assert original != changed and original["placements"] == changed["placements"]
    assert original == assets.produce_look(look, scene)
    with pytest.raises(AssetCompileError):
        assets.produce_look(look, scene, {"world": {"unknown": 1}})


def test_fangore_guidance_resumes_in_a_new_host_and_can_cancel(tmp_path):
    config = AcceptanceConfig(
        workspace=tmp_path, generator_store=tmp_path / "runs.json"
    )
    actions = build_injector(config).inject(GeneratorActions)
    assert "waxworks.parameterized_asset" in {r.recipe_id for r in actions.list()}
    first = actions.start(
        "waxworks.parameterized_asset", {"asset_id": "waxworks.desk_lamp"}
    )
    assert first.kind == "advice_requested"
    # Re-open persisted state in a separate interpreter through the same action API.
    code = (
        "from pathlib import Path; from waxworks.di import WaxworksConfig, build_injector; "
        "from waxworks.actions import GeneratorActions; "
        f"a=build_injector(WaxworksConfig(generator_store=Path({str(tmp_path/'runs.json')!r}))).inject(GeneratorActions); "
        f"assert a.inspect({first.run_id!r}) is not None"
    )
    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, timeout=30)
    resumed = build_injector(
        AcceptanceConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    ).inject(GeneratorActions)
    done = resumed.resume(
        first.run_id,
        expected_sequence=first.sequence,
        request_id=first.request_id,
        choice_id="parametric_detail",
    )
    assert done.kind == "completed" and done.payload["manifest"]["parts"]
    assert resumed.inspect(first.run_id) is not None
    pending = resumed.start(
        "waxworks.parameterized_asset", {"asset_id": "waxworks.desk_lamp"}
    )
    cancelled = resumed.cancel(pending.run_id, expected_sequence=pending.sequence)
    assert cancelled.kind == "cancelled"


def test_mina_private_default_reference_cache_and_public_round_trip(host, tmp_path):
    projects = host.inject(ProjectActions)
    created = projects.init("study", "Study", "Mina")
    assert created["visibility"] == "private"
    projects.set_active("study", True)
    assert [row["id"] for row in projects.list(active=True)] == ["study"]
    projects.set_active("study", False)
    assert projects.list(active=True) == []
    source = projects.source("study")
    projects.init("props", "Props", "Mina")
    (projects.source("props") / "assets/mesh.txt").write_text("shared original")
    (source / "assets/original.txt").write_text("authored original")
    manifest = json.loads((source / "production.json").read_text())
    manifest["dependencies"] = [{"scope": "production", "target": "props", "purpose": "Shared prop"}]
    manifest["references"] = [
        {
            "id": "bottle",
            "permalink": "https://example.com/bottle",
            "purpose": "Neck profile",
            "cache_path": "references/study/bottle.jpg",
        }
    ]
    (source / "production.json").write_text(json.dumps(manifest))
    cache = tmp_path / "build/references/study/bottle.jpg"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b"download")
    assert projects.validate("study", strict=True)["valid"]
    assert not projects.move("study", "public")["can_move"]
    before_dependency = projects.dependency("study", "production", "props", "assets/mesh.txt")
    projects.move("props", "public", apply=True)
    after_dependency = projects.dependency("study", "production", "props", "assets/mesh.txt")
    assert before_dependency != after_dependency and after_dependency.read_text() == "shared original"
    plan = projects.move("study", "public")
    assert not plan["applied"] and source.exists()
    projects.move("study", "public", apply=True, expected_digest=plan["digest"])
    assert (
        projects.source("study", "assets/original.txt").read_text()
        == "authored original"
    )
    projects.move("study", "private", apply=True)
    assert (
        projects.show("study")["visibility"] == "private"
        and cache.read_bytes() == b"download"
    )
    (source / "assets/bottle.jpg").write_bytes(cache.read_bytes())
    assert not projects.validate("study")["valid"]
    assert not projects.move("study", "public")["can_move"]
    assert {row["id"] for row in projects.list()} == {"study", "props"}
    with pytest.raises(ValueError):
        projects.source("study", "../escape")


def test_mina_pack_and_pete_preview_contain_real_artifacts(host, tmp_path):
    actions = host.inject(AssetActions)
    preview = actions.preview(tmp_path / "preview", 12)
    assert preview.is_file() and len(list((tmp_path / "preview").glob("*.obj"))) == 6
    pack = actions.build_pack(tmp_path / "pack.zip", segments=12)
    with zipfile.ZipFile(pack) as archive:
        assert len([p for p in archive.namelist() if p.endswith(".glb")]) == 6
        assert not any(p.endswith(".obj") for p in archive.namelist())
        assert json.loads(archive.read("manifest.json"))["assets"]
    previous = pack.read_bytes()
    with pytest.raises(ValueError):
        actions.build_pack(pack, segments=0)
    assert pack.read_bytes() == previous


def test_harlan_peter_mesh_optics_weather_and_bounded_render(host):
    scene = host.inject(SceneActions)
    model = container_shapes()[2].model()
    meshes = scene.mesh(model, 12)
    assert meshes and all(m.vertices and m.triangles for m in meshes)
    assert [m.to_dict() for m in scene.mesh(model, 12)] == [m.to_dict() for m in meshes]
    with pytest.raises(ValueError):
        scene.mesh(model, 0)
    glass = DielectricMaterial(1.52, (850.0, 180.0, 1100.0))
    colour = scene.transmission(glass, 0.004)
    assert colour[1] > colour[0] > colour[2]
    weather = WeatherTimeline(
        (WeatherKey(0, (4, 0, 0), 0, 0.2), WeatherKey(3600, (4, 2, 0), 12, 1))
    )
    end = scene.weather(weather, 3600)
    scene.weather(weather, 0)
    assert scene.weather(weather, 3600) == end and end.accumulated_rain_mm == 6
    request = study_request(size=12)
    image = scene.render(request)
    assert image.backend == "python" and image.rgba == scene.render(request).rgba
    request.cancellation.set()
    with pytest.raises(RenderStopped):
        scene.render(request)
    with pytest.raises(ValueError):
        scene.render(replace(request, width=0))


def test_pete_recovers_real_frames_without_accepting_corruption(host, tmp_path):
    image = host.inject(SceneActions).render(study_request(size=12)).png_bytes()

    def decode(path):
        # Validate this actual deterministic image, not simulated completion bytes.
        if path.read_bytes() != image:
            raise ValueError("Image differs from reference")

    actions = host.inject(FrameActions)
    identity = {"scene": "owned-study", "samples": 1}
    run = actions.open(tmp_path / "frames", identity, decode)
    frame = run.write(0, image)
    run.write(1, image)
    before = frame.read_bytes()
    (frame.parent / "000001.png").write_bytes(b"truncated")
    resumed = actions.open(tmp_path / "frames", identity, decode, resume=True)
    assert resumed.reusable(0) and not resumed.reusable(1)
    with pytest.raises(ValueError):
        resumed.require(range(2))
    resumed.write(1, image)
    resumed.require(range(2))
    assert frame.read_bytes() == before
    with pytest.raises(ValueError, match="identity differs"):
        actions.open(tmp_path / "frames", {"scene": "changed"}, decode, resume=True)


def test_dace_gallery_and_enid_real_coverage_actions(host, tmp_path):
    actions = host.inject(OperatorActions)
    included = actions.gallery(tmp_path / "gallery")
    assert included and (tmp_path / "gallery/gallery.rst").is_file()
    assert (tmp_path / "gallery/materials.rst").is_file()
    assert actions.story_coverage()["valid"]
    # A broken copied index must fail through the same action, not a fake runner.
    import shutil

    root = host.inject(RepoRoot).path
    workspace = tmp_path / "checkout"
    shutil.copytree(root / "docs", workspace / "docs")
    shutil.copytree(root / "scripts", workspace / "scripts")
    (workspace / "docs/requirements/new.md").write_text(
        "- **NEW-01:** New requirement.\n"
    )
    from waxworks.repository_tasks import RepositoryTasks

    broken = OperatorActions(host.inject(RepositoryTasks), RepoRoot(workspace))
    assert not broken.story_coverage()["valid"]
