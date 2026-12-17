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
