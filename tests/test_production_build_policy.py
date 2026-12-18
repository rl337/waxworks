"""Mina preserves source inputs while sharing disposable outputs across moves."""

import hashlib
import json
import shutil

import pytest

from waxworks.actions import ProjectActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.production.project import ProductionManifest

pytestmark = pytest.mark.acceptance


def test_shared_build_path_survives_move_and_empty_build_validates(tmp_path):
    actions = build_injector(
        WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    ).inject(ProjectActions)
    actions.init("film", "Film", "Artist")
    source = actions.source("film")
    payload = b"original imported score"
    (source / "scores/input.dat").write_bytes(payload)
    manifest = source / "production.json"
    data = json.loads(manifest.read_text())
    data["inputs"] = [
        dict(
            path="scores/input.dat",
            role="imported-score",
            sha256=hashlib.sha256(payload).hexdigest(),
        )
    ]
    manifest.write_text(json.dumps(data))
    output = actions.build_path("film", "preview/output.dat")
    assert output == tmp_path / "build/productions/film/preview/output.dat"
    assert not output.exists()
    output.parent.mkdir(parents=True)
    output.write_bytes(b"disposable")
    plan = actions.move("film", "public")
    assert plan["can_move"]
    actions.move("film", "public", apply=True, expected_digest=plan["digest"])
    assert actions.build_path("film", "preview/output.dat") == output
    assert output.read_bytes() == b"disposable"
    shutil.rmtree(tmp_path / "build")
    assert actions.validate("film", strict=True)["valid"]
    assert not (tmp_path / "build").exists(), "Validation must not build anything"
    score = actions.source("film", "scores/input.dat")
    cached = actions.build_path("film", "scores/input.dat")
    cached.parent.mkdir(parents=True)
    cached.write_bytes(payload)
    score.write_bytes(b"changed")
    assert not actions.validate("film")["valid"]
    score.unlink()
    assert not actions.validate("film")["valid"]


def test_build_dependency_and_unsafe_paths_are_rejected(tmp_path):
    actions = build_injector(
        WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    ).inject(ProjectActions)
    actions.init("film", "Film", "Artist")
    data = actions.show("film")["manifest"]
    data["dependencies"] = [
        dict(scope="build", target="old/master.wav", purpose="Must not be source")
    ]
    with pytest.raises(ValueError, match="disposable"):
        ProductionManifest.parse(data)
    for path in ["../escape", "/absolute"]:
        with pytest.raises(ValueError):
            actions.build_path("film", path)
    outside = tmp_path / "other"
    outside.mkdir()
    shutil.rmtree(tmp_path / "build")
    (tmp_path / "build").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="Symlink"):
        actions.build_path("film", "preview")


@pytest.mark.parametrize("scope", ["workspace", "private", "inputs", "source"])
def test_existing_disposable_files_cannot_be_declared(tmp_path, scope):
    actions = build_injector(
        WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    ).inject(ProjectActions)
    actions.init("film", "Film", "Artist")
    source = actions.source("film")
    manifest = source / "production.json"
    data = json.loads(manifest.read_text())
    root = {"workspace": tmp_path, "private": tmp_path / "local-assets"}.get(
        scope, source
    )
    target = "assets/Cache/output.dat"
    (root / target).parent.mkdir(parents=True, exist_ok=True)
    (root / target).write_bytes(b"cached")
    if scope == "inputs":
        data["inputs"] = [
            dict(
                path=target, role="score", sha256=hashlib.sha256(b"cached").hexdigest()
            )
        ]
    elif scope == "source":
        data["paths"]["source"] = "assets/Cache"
    else:
        data["dependencies"] = [dict(scope=scope, target=target, purpose="score")]
    manifest.write_text(json.dumps(data))
    assert not actions.validate()["valid"]


@pytest.mark.parametrize("folder", ["build", ".cache", "caches", ".ruff_cache"])
def test_stray_generated_directories_block_relocation(tmp_path, folder):
    actions = build_injector(
        WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    ).inject(ProjectActions)
    actions.init("film", "Film", "Artist")
    (actions.source("film") / "assets" / folder).mkdir()
    assert not actions.validate("film", strict=True)["valid"]
    assert not actions.move("film", "public")["can_move"]


@pytest.mark.parametrize("name", ["master.wav", "listen.FLAC"])
def test_rendered_sound_stays_out_of_public_sources(tmp_path, name):
    actions = build_injector(
        WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    ).inject(ProjectActions)
    actions.init("film", "Film", "Artist", visibility="public")
    assert actions.validate("film", strict=True)["valid"]
    (actions.source("film") / "scores" / name).write_bytes(b"rendered")
    assert not actions.validate("film")["valid"]


def test_scoped_production_paths(tmp_path):
    actions = build_injector(WaxworksConfig(workspace=tmp_path)).inject(ProjectActions)
    actions.init("film", "Film", "Artist")
    root = actions.source("film")
    doc = root / "production.json"
    data = json.loads(doc.read_text())
    data["paths"]["notes"] = "$project/notes"
    doc.write_text(json.dumps(data))
    assert actions.validate("film")["valid"]
    output = actions.build_path("film", "$build/stills/a.jpg")
    assert output == tmp_path / "build/productions/film/stills/a.jpg"
    actions.move("film", "public", apply=True)
    assert actions.source("film", "$project/notes") == tmp_path / "productions/film/notes"
    assert actions.build_path("film", "$build/stills/a.jpg") == output
    for bad in ("$project/a", "$HOME/a", "$build/../a", "$build//a", "~/a", "C:/a", "/a", "$build/$project/a"):
        with pytest.raises(ValueError):
            actions.build_path("film", bad)
    with pytest.raises(ValueError):
        actions.source("film", "$build/notes")
    output.parent.parent.mkdir(parents=True)
    output.parent.symlink_to(tmp_path)
    with pytest.raises(ValueError):
        actions.build_path("film", "$build/stills/a.jpg")
