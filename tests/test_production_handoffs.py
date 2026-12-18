"""Mina's real action walk; no sibling checkout or producer code required."""

import hashlib
import json
import shutil
from dataclasses import replace

import pytest

from waxworks.actions import ProjectActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.production.handoff_model import (
    Artifact,
    ArtifactClock,
    ArtifactKey,
    CoordinateFrame,
    Handoff,
)


def incoming(
    tmp_path,
    *,
    parent_nodes=(),
    parent_keys=(),
    edition="score-v1",
    name="score",
    payload=b"original score",
    frames=48000,
):
    root = tmp_path / edition
    root.mkdir()
    path = root / "payload"
    path.write_bytes(payload)
    artifact = Artifact(
        ArtifactKey(
            "submediant", "music", edition, name, hashlib.sha256(payload).hexdigest()
        ),
        "payload",
        name,
        "test/1",
        parent_keys,
        ArtifactClock("film", (48000, 1), 0, frames),
    )
    graph = Handoff((artifact.key,), (*parent_nodes, artifact))
    descriptor = root / "handoff.json"
    descriptor.write_text(json.dumps(graph.to_dict()))
    return root, descriptor, artifact


@pytest.fixture
def actions(tmp_path):
    config = WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    actions = build_injector(config).inject(ProjectActions)
    actions.init("film", "Original film", "Test author")
    return actions


@pytest.mark.acceptance
def test_mina_score_camera_mix_roundtrip_offline_and_corruption(actions, tmp_path):
    root, descriptor, score = incoming(tmp_path)
    review = actions.handoff_verify(descriptor, root)
    with pytest.raises(ValueError, match="changed since review"):
        actions.handoff_consume("film", descriptor, root, "0" * 64)
    actions.handoff_consume("film", descriptor, root, review["sha256"])
    camera = actions.source("film") / "source/camera.json"
    camera.write_text('{"camera": [0, 1, 2]}')
    recorded = actions.artifact_record(
        "film",
        "source/camera.json",
        "film-v1",
        "camera",
        "camera",
        "test/1",
        parents=[score.key.to_dict()],
        clock=ArtifactClock("film", (24, 1), 1, 24).to_dict(),
        space=CoordinateFrame(
            "metres",
            "right-handed-z-up",
            (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1),
        ).to_dict(),
    )
    first = actions.handoff_export("film", ["film-v1/camera"], tmp_path / "build/first")
    second = actions.handoff_export(
        "film", ["film-v1/camera"], tmp_path / "build/second"
    )
    assert first["sha256"] == second["sha256"]
    graph = Handoff.from_dict(
        json.loads((tmp_path / "build/first/handoff.json").read_text())
    )
    camera_node = next(n for n in graph.artifacts if n.key.producer == "waxworks")
    mix_root, mix_descriptor, mix = incoming(
        tmp_path,
        parent_nodes=graph.artifacts,
        parent_keys=(score.key, camera_node.key),
        edition="mix-v1",
        name="spatial-mix",
        payload=b"original mixed samples",
    )
    review = actions.handoff_verify(mix_descriptor, mix_root)
    assert review["ancestry_only_records"] == 2
    receipt = actions.handoff_consume(
        "film", mix_descriptor, mix_root, review["sha256"]
    )
    shutil.rmtree(root)
    shutil.rmtree(mix_root)
    camera.unlink()
    assert actions.validate("film")["valid"]
    assert actions.handoff_inspect("film")["verified_payloads"] == 3
    # A newer incoming edition does not invalidate the older score/mix.
    new_root, new_descriptor, _ = incoming(
        tmp_path, edition="mix-v2", name="spatial-mix", payload=b"new mix"
    )
    actions.handoff_verify(new_descriptor, new_root)
    assert actions.validate("film")["valid"]
    (actions.source("film") / receipt["receipt"] / "payload-0").write_bytes(
        b"corrupted"
    )
    assert not actions.validate("film")["valid"]
    assert recorded["artifact"]["key"]["producer"] == "waxworks"


@pytest.mark.acceptance
def test_mina_rejects_unsafe_and_conflicting_inputs_without_receipts(actions, tmp_path):
    root, descriptor, score = incoming(tmp_path)
    review = actions.handoff_verify(descriptor, root)
    actions.handoff_consume("film", descriptor, root, review["sha256"])
    count = len(actions.handoff_inspect("film")["receipts"])
    raw = json.loads(descriptor.read_text())
    raw["artifacts"][0]["role"] = "changed-role"
    descriptor.write_text(json.dumps(raw))
    review = actions.handoff_verify(descriptor, root)
    with pytest.raises(ValueError, match="Conflicting"):
        actions.handoff_consume("film", descriptor, root, review["sha256"])
    assert len(actions.handoff_inspect("film")["receipts"]) == count
    (root / "payload").unlink()
    (root / "payload").symlink_to(descriptor)
    with pytest.raises(ValueError, match="Symlink"):
        actions.handoff_verify(descriptor, root)
    for path in ("../escape", "/absolute", "a/../escape", ".env/key"):
        raw["artifacts"][0]["path"] = path
        descriptor.write_text(json.dumps(raw))
        with pytest.raises(ValueError):
            actions.handoff_verify(descriptor, root)


@pytest.mark.acceptance
def test_mina_record_rejects_identity_reuse_and_incomplete_source(actions, tmp_path):
    source = actions.source("film") / "source/layout.json"
    source.write_text("{}")
    actions.artifact_record(
        "film", "source/layout.json", "scene-v1", "layout", "layout", "test/1"
    )
    source.write_text('{"changed":true}')
    with pytest.raises(ValueError, match="already exists"):
        actions.artifact_record(
            "film", "source/layout.json", "scene-v1", "layout", "layout", "test/1"
        )
    with pytest.raises(ValueError):
        actions.artifact_record(
            "film", "source/missing", "scene-v2", "layout", "layout", "test/1"
        )
    assert len(actions.handoff_inspect("film")["receipts"]) == 1


def test_clock_space_graph_boundaries(tmp_path):
    _, _, score = incoming(tmp_path)
    camera = Artifact(
        ArtifactKey("waxworks", "film", "scene-v1", "camera", "0" * 64),
        "camera.json",
        "camera",
        "test/1",
        (score.key,),
        ArtifactClock("film", (24, 1), 1, 24),
    )
    assert Handoff((camera.key,), (score, camera)).validate()[0]["coverage"] == "full"
    for clock in (
        ArtifactClock("other", (24, 1), 0, 24),
        ArtifactClock("film", (24, 1), 0, 25),
        ArtifactClock("film", (24, 1), 0, 24, (2, 1)),
    ):
        with pytest.raises(ValueError):
            Handoff((camera.key,), (score, replace(camera, clock=clock))).validate()
    partial = replace(
        camera, clock=ArtifactClock("film", (24, 1), 0, 25), coverage_policy="overlap"
    )
    assert (
        Handoff((camera.key,), (score, partial)).validate()[0]["coverage"] == "partial"
    )
    with pytest.raises(ValueError, match="Missing parent"):
        Handoff((camera.key,), (camera,)).validate()
    with pytest.raises(ValueError, match="cycle"):
        Handoff(
            (camera.key,), (replace(score, parents=(camera.key,)), camera)
        ).validate()
    transform = CoordinateFrame(
        "centimetres",
        "right-handed-z-up",
        (0.01, 0, 0, 2, 0, 0.01, 0, 3, 0, 0, 0.01, 4, 0, 0, 0, 1),
    )
    assert transform.canonical_point((100, 0, 0)) == (3, 3, 4)
    assert transform.canonical_direction((100, 0, 0)) == (1, 0, 0)
    with pytest.raises(ValueError):
        CoordinateFrame("metres", "z-up", (0,) * 16)


@pytest.mark.cli_adapter
def test_cli_handoff_uses_shared_actions(tmp_path, capsys):
    config = WaxworksConfig(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    assert (
        main(
            ["projects", "init", "film", "--title", "Film", "--author", "Test"],
            config=config,
        )
        == 0
    )
    capsys.readouterr()
    root, descriptor, _ = incoming(tmp_path)
    assert (
        main(
            [
                "projects",
                "handoff",
                "verify",
                "--handoff",
                str(descriptor),
                "--producer-root",
                str(root),
            ],
            config=config,
        )
        == 0
    )
    digest = json.loads(capsys.readouterr().out)["sha256"]
    assert (
        main(
            [
                "projects",
                "handoff",
                "consume",
                "film",
                "--handoff",
                str(descriptor),
                "--producer-root",
                str(root),
                "--expect-digest",
                digest,
            ],
            config=config,
        )
        == 0
    )
    capsys.readouterr()
    assert main(["projects", "handoff", "inspect", "film"], config=config) == 0
    assert json.loads(capsys.readouterr().out)["verified_payloads"] == 1


def test_failed_commit_never_exposes_a_receipt(actions, tmp_path, monkeypatch):
    import waxworks.production.handoffs as module

    root, descriptor, _ = incoming(tmp_path)
    review = actions.handoff_verify(descriptor, root)

    def fail_rename(*args):
        raise OSError("simulated interrupted commit")

    with monkeypatch.context() as patch:
        patch.setattr(module.os, "rename", fail_rename)
        with pytest.raises(OSError, match="interrupted"):
            actions.handoff_consume("film", descriptor, root, review["sha256"])
    assert actions.handoff_inspect("film")["receipts"] == []
    assert not list(actions.source("film").glob(".handoff-*"))
    actions.handoff_consume("film", descriptor, root, review["sha256"])
    assert actions.handoff_inspect("film")["verified_payloads"] == 1


@pytest.mark.acceptance
def test_no_local_paths_in_authored_json(actions):
    source = actions.build_path("film", "$build/cues.json")
    source.parent.mkdir(parents=True, exist_ok=True)
    def record():
        actions.artifact_record("film", "$build/cues.json", "score-v1", "cues",
                                "cues", "application/json", storage="build")
    for bad in ("/Users/editor/clip", "C:/local/clip", "../outside", "$HOME/path", "$build/../secret"):
        source.write_text(json.dumps({"sources": [{bad: "digest"}]}))
        with pytest.raises(ValueError):
            record()
    source.write_text(json.dumps({"sources": {"$project/notes/a": "digest"}}))
    record()
    assert actions.handoff_inspect("film")["valid"]
