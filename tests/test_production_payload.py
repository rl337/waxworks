"""Structural production pack evidence using disposable authored fixtures."""

import hashlib
import json
import zipfile

import pytest

from waxworks.asset_pack.production_payload import (
    compare_payloads,
    inspect_payload,
    stage_archive,
)


def payload(root, texture=b"amber"):
    root.mkdir()
    files = {}
    for name, data, refs in [("label", texture, []), ("bottle", b"glass", ["label"])]:
        (root / name).write_bytes(data)
        files[name] = dict(
            bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), dependencies=refs
        )
    doc = dict(
        schema="waxworks.production_pack/1", production_id="first-light", files=files
    )
    (root / "manifest.json").write_text(json.dumps(doc))
    return doc


def test_actual_comparison_and_archive(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    approved = payload(old)
    payload(new)
    assert not compare_payloads(old, new, approved)["changed"]
    a, b = tmp_path / "a.zip", tmp_path / "b.zip"
    assert stage_archive(old, a) == stage_archive(new, b)
    assert a.read_bytes() == b.read_bytes()
    with zipfile.ZipFile(a) as archive:
        assert archive.read("label") == b"amber"
        assert json.loads(archive.read("manifest.json")) == approved
    with pytest.raises(ValueError):
        stage_archive(new, a, max_bytes=1)
    assert a.read_bytes() == b.read_bytes()
    changed = tmp_path / "changed"
    payload(changed, b"worn")
    assert compare_payloads(old, changed, approved)["modified"] == ["label"]
    with pytest.raises(ValueError, match="accepted"):
        compare_payloads(old, new, {})


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "corrupt",
        "extra",
        "duplicate",
        "unresolved",
        "malformed",
        "symlink",
        "private",
        "traversal",
    ],
)
def test_reject_invalid_exports(tmp_path, case):
    root = tmp_path / "pack"
    doc = payload(root)
    manifest = root / "manifest.json"
    if case == "missing":
        manifest.unlink()
    elif case == "corrupt":
        (root / "label").write_bytes(b"bad")
    elif case == "extra":
        (root / "extra").touch()
    elif case == "duplicate":
        manifest.write_text('{"files":{},' + manifest.read_text()[1:])
    elif case == "symlink":
        (root / "link").symlink_to(root / "label")
    elif case == "private":
        (root / ".env").write_text("private")
    else:
        if case == "malformed":
            doc["files"]["label"] = None
        else:
            doc["files"]["bottle"]["dependencies"] = [
                "../label" if case == "traversal" else "absent"
            ]
        manifest.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        inspect_payload(root)


def test_release_only_changes_one_pack(tmp_path):
    from scripts.production_release import PACKS, latest, plan, verify_zip

    stage = tmp_path / "stage"
    stage.mkdir()
    for ident in PACKS:
        old = tmp_path / (ident + "-before")
        new = tmp_path / (ident + "-after")
        for folder in (old, new):
            content = b"green" if folder == new and ident == "first-light" else b"amber"
            data = payload(folder, content)
            data["production_id"] = ident
            (folder / "manifest.json").write_text(json.dumps(data))
        initial = plan(ident, old, tmp_path, "a" * 40, 0, None)
        archive = tmp_path / (ident + ".zip")
        assert initial["status"] == "new"
        assert latest([initial["tag"]], ident) == (1, initial["tag"])
        accepted = inspect_payload(old)
        row = plan(
            ident, new, stage, "b" * 40, 1, (old, accepted, archive.stat().st_size)
        )
        if ident == "first-light":
            assert row["status"] == "changed" and row["modified"] == ["label"]
            assert latest([row["tag"], initial["tag"]], ident) == (2, row["tag"])
            verify_zip(stage / (ident + ".zip"), inspect_payload(new))
            with pytest.raises(ValueError):
                verify_zip(stage / (ident + ".zip"), accepted)
        else:
            assert row["status"] == "unchanged"
            assert not (stage / (ident + ".zip")).exists()
    with pytest.raises(ValueError):
        latest(["pack-first-light-v2-bad"], "first-light")


def test_bad_archive_or_unapproved_batch_cannot_publish(tmp_path):
    from scripts.production_release import publish, sha, verify_zip

    doc = payload(tmp_path / "payload")
    archive = tmp_path / "damaged.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../escape", b"no")
    with pytest.raises(ValueError, match="inventory"):
        verify_zip(archive, doc)
    for offline in (True, False):
        data = json.dumps(dict(offline=offline)).encode()
        (tmp_path / "report.json").write_bytes(data)
        with pytest.raises(ValueError, match="Review"):
            publish(tmp_path, sha(data) if offline else "invalid")


def test_lossless_motion_track():
    import numpy as np

    from scripts.pack_scene import delta

    for word in ("u1", "<u4"):
        raw = np.random.default_rng(4).bytes(4096)
        stream = delta(raw, 16, word)
        assert len(stream) == len(raw)
        decoded = np.frombuffer(stream, "u1").reshape(-1, 16).T.copy().view(word)
        for _ in range(2):
            decoded = np.cumsum(decoded, axis=0, dtype=word)
        assert decoded.tobytes() == raw


def test_reviewed_batch_checks_every_archive_before_publishing(tmp_path, monkeypatch):
    from scripts import production_release as release

    revision = "a" * 40
    monkeypatch.setenv("GITHUB_SHA", revision)
    monkeypatch.setattr(release, "command", lambda *args: revision)
    monkeypatch.setattr(release, "history", lambda: [])
    rows = {}
    for ident in release.PACKS:
        source = tmp_path / ident
        doc = payload(source)
        doc["production_id"] = ident
        (source / "manifest.json").write_text(json.dumps(doc))
        rows[ident] = release.plan(ident, source, tmp_path, revision, 0, None)
    data = release.canonical_json(dict(offline=False, revision=revision, packs=rows))
    (tmp_path / "report.json").write_bytes(data)
    calls = []
    monkeypatch.setattr(
        release.subprocess, "run", lambda args, check: calls.append(args)
    )
    last = tmp_path / "riverbed-resonance.zip"
    original = last.read_bytes()
    last.write_bytes(b"damaged")
    with pytest.raises(ValueError, match="integrity"):
        release.publish(tmp_path, release.sha(data))
    assert not calls
    last.write_bytes(original)
    release.publish(tmp_path, release.sha(data))
    assert [args[2] for args in calls] == ["create", "create", "edit", "edit"]
    assert all("--draft" in args for args in calls[:2])
    assert all("--draft=false" in args for args in calls[2:])
    calls.clear()
    tags = [row["tag"] for row in rows.values()]
    monkeypatch.setattr(release, "history", lambda: tags)
    with pytest.raises(ValueError, match="history"):
        release.publish(tmp_path, release.sha(data))
    assert not calls
