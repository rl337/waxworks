"""Manual production archive comparison and publication. See asset-packs.rst."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from waxworks.asset_pack.production_payload import (
    canonical_json,
    compare_payloads,
    inspect_payload,
    stage_archive,
)

ROOT = Path(__file__).resolve().parents[1]
PACKS = ("first-light", "riverbed-resonance")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def command(*args, **kwargs):
    return subprocess.check_output(args, text=True, **kwargs).strip()


def latest(tags, ident):
    versions = {}
    prefix = f"pack-{ident}-v"
    for tag in tags:
        if not tag.startswith(prefix):
            continue
        match = re.fullmatch(r"([1-9][0-9]*)-([a-f0-9]{64})", tag[len(prefix) :])
        if not match or int(match[1]) in versions:
            raise ValueError("Ambiguous release history: " + tag)
        versions[int(match[1])] = tag
    return max(versions.items(), default=(0, None))


def history():
    tags = command("git", "tag", "--list", "pack-*-v*").splitlines()
    published = command(
        "gh",
        "api",
        "--paginate",
        "repos/{owner}/{repo}/releases?per_page=100",
        "--jq",
        ".[] | select(.draft == false and .prerelease == false) | .tag_name",
    ).splitlines()
    if any(latest(tags, i) != latest(published, i) for i in PACKS):
        raise ValueError(
            "Incomplete release history. Fetch all tags and reconcile drafts before retrying."
        )
    return tags


def recipe(root, ident, out, python=sys.executable):
    out.mkdir()
    with TemporaryDirectory(dir=out.parent) as work:
        env = {
            k: os.environ[k]
            for k in ("PATH", "HOME", "TMPDIR", "SYSTEMROOT", "LANG")
            if k in os.environ
        }
        env.update(
            PYTHONPATH=str(root / "src"),
            MECHA_WORKSPACE=str(root),
            PYTHONHASHSEED="0",
            PYTHONDONTWRITEBYTECODE="1",
            OPENBLAS_NUM_THREADS="1",
        )
        subprocess.run(
            [python, root / "scripts/pack_scene.py", ident, out],
            check=True,
            env=env,
            cwd=work,
            timeout=900,
        )
    if inspect_payload(out)["production_id"] != ident:
        raise ValueError("Wrong production")


def verify_zip(path, manifest):
    # No extraction. Only read exact members of an independently regenerated payload.
    records = dict(manifest["files"])
    meta = canonical_json(manifest)
    records["manifest.json"] = dict(bytes=len(meta), sha256=sha(meta))
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(records):
            raise ValueError("Archive inventory mismatch")
        for item in archive.infolist():
            expected = records[item.filename]
            if (
                item.file_size != expected["bytes"]
                or (item.external_attr >> 16) & 0o170000 != 0o100000
                or sha(archive.read(item)) != expected["sha256"]
            ):
                raise ValueError("Archive integrity failure: " + item.filename)


def previous(tag, ident, work):
    """Rebuild a trusted ancestor using its own pinned dependencies and recipe."""
    rev = command("git", "rev-parse", "refs/tags/" + tag + "^{commit}")
    subprocess.run(["git", "merge-base", "--is-ancestor", rev, "HEAD"], check=True)
    root = work / "source"
    subprocess.run(["git", "worktree", "add", "--detach", root, rev], check=True)
    try:
        if (root / ".python-version").read_text() != (
            ROOT / ".python-version"
        ).read_text():
            raise ValueError("Previous Python toolchain required")
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("GH_TOKEN", "GITHUB_TOKEN", "PYTHONPATH")
        }
        python = work / "env/bin/python"
        subprocess.run(
            [sys.executable, "-m", "venv", work / "env"], check=True, env=env
        )
        subprocess.run(
            [
                python,
                "-m",
                "pip",
                "install",
                "-e",
                ".",
                "-r",
                "scripts/gallery-requirements.txt",
                "-r",
                "productions/001_tasklight/requirements.txt",
            ],
            cwd=root,
            check=True,
            env=env,
        )
        old = work / "previous"
        recipe(root, ident, old, python)
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", root], check=True)
    manifest = inspect_payload(old)
    if sha(canonical_json(manifest)) != tag.split("-")[-1]:
        raise ValueError("Cannot reproduce approved tag " + tag)
    subprocess.run(["gh", "release", "download", tag, "--dir", work], check=True)
    archive = work / (ident + ".zip")
    receipt = json.loads((work / (ident + ".json")).read_bytes())
    if (
        (work / (ident + ".manifest.json")).read_bytes() != canonical_json(manifest)
        or receipt["tag"] != tag
        or receipt["revision"] != rev
        or receipt["sha256"] != sha(archive.read_bytes())
    ):
        raise ValueError("Invalid release receipt")
    verify_zip(archive, manifest)
    return old, manifest, archive.stat().st_size


def plan(ident, candidate, stage, revision, version, prior):
    manifest = inspect_payload(candidate)
    if manifest["production_id"] != ident:
        raise ValueError("Wrong production")
    digest = sha(canonical_json(manifest))
    if prior:
        old, accepted, size = prior
        diff = compare_payloads(old, candidate, accepted)
        if not diff["changed"]:
            return dict(
                status="unchanged",
                candidate_sha256=digest,
                bytes=size,
                retained_tag=f"pack-{ident}-v{version}-{digest}",
                growth=0,
            )
    else:
        size = 0
        diff = dict(candidate_sha256=digest, added=sorted(manifest["files"]))
    dest = stage / (ident + ".zip")
    result = stage_archive(candidate, dest)
    verify_zip(dest, manifest)
    row = dict(
        **result,
        **diff,
        status="changed" if prior else "new",
        revision=revision,
        tag=f"pack-{ident}-v{version + 1}-{digest}",
        growth=result["bytes"] - size,
    )
    (stage / (ident + ".json")).write_bytes(canonical_json(row))
    (stage / (ident + ".manifest.json")).write_bytes(canonical_json(manifest))
    return row


def build(output, offline):
    if output.exists():
        raise FileExistsError(output)
    if not offline and command(
        "git", "status", "--porcelain", "--untracked-files=normal"
    ):
        raise ValueError("Use a clean checkout or --offline-preview")
    tags = [] if offline else history()
    revision = command("git", "rev-parse", "HEAD")
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "batch"
        stage.mkdir()
        report = {}
        for ident in PACKS:
            print("Evaluating", ident, flush=True)
            with TemporaryDirectory(dir=tmp) as w:
                work = Path(w)
                version, tag = latest(tags, ident)
                prior = previous(tag, ident, work) if tag else None
                recipe(ROOT, ident, work / "candidate")
                report[ident] = plan(
                    ident, work / "candidate", stage, revision, version, prior
                )
        batch = dict(offline=offline, revision=revision, packs=report)
        data = canonical_json(batch)
        (stage / "report.json").write_bytes(data)
        stage.rename(output)
        print(json.dumps(batch, indent=2))
        if not offline:
            print("Approval SHA-256", sha(data))


def publish(folder, approval):
    data = (folder / "report.json").read_bytes()
    batch = json.loads(data)
    if (
        batch["offline"]
        or not approval
        or approval != sha(data)
        or set(batch["packs"]) != set(PACKS)
        or batch["revision"] != command("git", "rev-parse", "HEAD")
        or batch["revision"] != os.environ["GITHUB_SHA"]
    ):
        raise ValueError("Review the exact candidate report before publishing")
    tags = history()
    uploads = []
    for ident, row in batch["packs"].items():
        version, old = latest(tags, ident)
        digest = row["candidate_sha256"]
        if row["status"] == "unchanged":
            if not old or old != row["retained_tag"] or not old.endswith("-" + digest):
                raise ValueError("Stale comparison")
            continue
        if (
            row.get("previous_sha256") != (old.split("-")[-1] if old else None)
            or row["tag"] != f"pack-{ident}-v{version + 1}-{digest}"
        ):
            raise ValueError("Release history changed")
        archive = folder / (ident + ".zip")
        receipt = folder / (ident + ".json")
        manifest = folder / (ident + ".manifest.json")
        if (
            sha(archive.read_bytes()) != row["sha256"]
            or sha(manifest.read_bytes()) != digest
            or receipt.read_bytes() != canonical_json(row)
        ):
            raise ValueError("Artifact integrity failure")
        verify_zip(archive, json.loads(manifest.read_bytes()))
        uploads.append((row["tag"], ident, version + 1, archive, receipt, manifest))
    # Complete every upload before making the first release public.
    for tag, ident, version, *files in uploads:
        subprocess.run(
            [
                "gh",
                "release",
                "create",
                tag,
                *files,
                "--draft",
                "--target",
                batch["revision"],
                "--title",
                f"Waxworks · {ident} v{version}",
                "--notes",
                f"Richard Lee · CC BY 4.0. Scene GLB, original artwork and companion data. SHA-256: {batch['packs'][ident]['sha256']}",
            ],
            check=True,
        )
    for tag, *_ in uploads:
        subprocess.run(
            ["gh", "release", "edit", tag, "--draft=false", "--latest=false"],
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline-preview", action="store_true")
    mode.add_argument("--publish-approved", metavar="SHA256")
    args = parser.parse_args()
    if args.publish_approved is not None:
        publish(args.output.resolve(), args.publish_approved)
    else:
        build(args.output.resolve(), args.offline_preview)
