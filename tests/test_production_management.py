"""Manage source packages through the real CLI; never mutate Git or outputs."""

import json
from pathlib import Path

import pytest

from waxworks.cli import main
from waxworks.di import WaxworksConfig
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionManifest, ProductionWorkspace


@pytest.fixture
def workspace(tmp_path):
    return ProductionWorkspace(tmp_path)


@pytest.fixture
def manager(workspace):
    return ProductionManager(workspace)


def change(manager, ident, edit):
    path = Path(manager.get(ident)["path"]) / "production.json"
    data = json.loads(path.read_text())
    edit(data)
    path.write_text(json.dumps(data))
    return path


def test_cli_round_trip_keeps_bytes_ids_card_and_git_untouched(workspace, capsys):
    class LocalConfig(WaxworksConfig):
        def get_production_workspace(self):
            return workspace

    config = LocalConfig()
    git = workspace.root / ".git"
    git.mkdir()
    (git / "HEAD").write_text("manual history marker")
    build = workspace.root / "build/productions/study"
    build.mkdir(parents=True)
    (build / "render.png").write_bytes(b"unchanged output")
    assert (
        main(
            ["projects", "init", "study", "--title", "Study", "--author", "Artist"],
            config=config,
        )
        == 0
    )
    created = json.loads(capsys.readouterr().out)
    original = Path(created["path"])
    (original / "source/scene.py").write_text('print("not executed")\n')
    data = json.loads((original / "production.json").read_text())
    data["card"] = "productions/001-study.html"
    (original / "production.json").write_text(json.dumps(data))
    before = {
        str(p.relative_to(original)): p.read_bytes()
        for p in original.rglob("*")
        if p.is_file()
    }
    assert main(["projects", "validate", "study", "--strict"], config=config) == 0
    capsys.readouterr()
    assert main(["projects", "move", "study", "--to", "public"], config=config) == 0
    plan = json.loads(capsys.readouterr().out)
    assert not plan["applied"] and original.exists()
    assert (
        main(
            [
                "projects",
                "move",
                "study",
                "--to",
                "public",
                "--apply",
                "--expect-digest",
                plan["digest"],
            ],
            config=config,
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out)["applied"]
    public = workspace.root / "productions/study"
    assert not original.exists()
    assert {
        str(p.relative_to(public)): p.read_bytes()
        for p in public.rglob("*")
        if p.is_file()
    } == before
    assert (
        main(["projects", "move", "study", "--to", "private", "--apply"], config=config)
        == 0
    )
    capsys.readouterr()
    assert original.exists() and not public.exists()
    assert (git / "HEAD").read_text() == "manual history marker"
    assert sorted(p.name for p in git.iterdir()) == ["HEAD"]
    assert (build / "render.png").read_bytes() == b"unchanged output"
    assert main(["projects", "show", "study"], config=config) == 0
    assert (
        json.loads(capsys.readouterr().out)["manifest"]["card"]
        == "productions/001-study.html"
    )


def test_manager_binding_is_used_by_cli(workspace, capsys):
    class BoundManager(ProductionManager):
        def discover(self):
            return [{"id": "bound-service"}]

    class LocalConfig(WaxworksConfig):
        def get_production_workspace(self):
            return workspace

        def get_production_manager_class(self):
            return BoundManager

    assert main(["projects", "list"], config=LocalConfig()) == 0
    assert json.loads(capsys.readouterr().out) == [{"id": "bound-service"}]


def test_changed_plan_and_collision_never_remove_sources(manager, workspace):
    row = manager.create("study", "Study", "Artist")
    source = Path(row["path"])
    plan = manager.move("study", "public")
    (source / "notes/new.txt").write_text("new work")
    with pytest.raises(ValueError, match="changed since"):
        manager.move("study", "public", apply=True, expected_digest=plan["digest"])
    target = workspace.directory("public") / "study"
    target.mkdir(parents=True)
    (target / "keep.txt").write_text("unregistered work")
    with pytest.raises(ValueError, match="Destination already"):
        manager.move("study", "public", apply=True)
    assert (source / "notes/new.txt").exists() and (
        target / "keep.txt"
    ).read_text() == "unregistered work"


@pytest.mark.parametrize(
    "field,flag", [("relocation", "ready"), ("publication", "reviewed")]
)
def test_legacy_and_rights_blockers(manager, field, flag):
    manager.create("study", "Study", "Artist")
    change(manager, "study", lambda d: d[field].update({flag: False}))
    assert manager.validate("study")["valid"]
    assert manager.validate("study")["warnings"]
    assert not manager.move("study", "public")["can_move"]
    with pytest.raises(ValueError):
        manager.move("study", "public", apply=True)


@pytest.mark.parametrize(
    "relative",
    [
        ".git/config",
        ".env",
        "source/token.pem",
        "build/output.png",
        "__pycache__/source.pyc",
    ],
)
def test_sensitive_runtime_or_git_content_blocks_move(manager, relative):
    source = Path(manager.create("study", "Study", "Artist")["path"])
    path = source / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("retained locally")
    assert not manager.move("study", "public")["can_move"]
    with pytest.raises(ValueError):
        manager.move("study", "public", apply=True)
    assert path.read_text() == "retained locally"


def test_symlinks_and_root_escape_are_rejected(manager, workspace):
    source = Path(manager.create("study", "Study", "Artist")["path"])
    outside = workspace.root / "outside.txt"
    outside.write_text("never copy")
    (source / "assets/link").symlink_to(outside)
    assert not manager.move("study", "public")["can_move"]
    change(manager, "study", lambda d: d["paths"].update(source="../outside.txt"))
    assert manager.discover()[0]["state"] == "invalid"
    with pytest.raises(ValueError):
        manager.create("../escape", "Bad", "Artist")
    (workspace.root / "productions").symlink_to(workspace.root / "local-assets")
    with pytest.raises(ValueError, match="Symlinks"):
        manager.discover()


def test_dependency_order_cycles_and_missing_inputs(manager, workspace):
    manager.create("props", "Props", "Artist")
    manager.create("film", "Film", "Artist")
    change(
        manager,
        "film",
        lambda d: d["dependencies"].append(
            {"scope": "production", "target": "props", "purpose": "Props"}
        ),
    )
    assert manager.validate("film")["valid"]
    assert not manager.move("film", "public")["can_move"]
    manager.move("props", "public", apply=True)
    manager.move("film", "public", apply=True)
    assert not manager.move("props", "private")["can_move"]
    manager.move("film", "private", apply=True)
    manager.move("props", "private", apply=True)
    change(
        manager,
        "props",
        lambda d: d["dependencies"].append(
            {"scope": "production", "target": "film", "purpose": "Cycle"}
        ),
    )
    assert "Dependency cycle" in str(manager.validate("film")["errors"])
    change(
        manager,
        "props",
        lambda d: d.update(
            dependencies=[
                {
                    "scope": "workspace",
                    "target": "assets/missing.obj",
                    "purpose": "Missing",
                }
            ]
        ),
    )
    assert not manager.validate("film")["valid"]
    change(
        manager,
        "props",
        lambda d: d.update(
            dependencies=[
                {"scope": "build", "target": "missing.png", "purpose": "Rebuildable"}
            ]
        ),
    )
    with pytest.raises(ValueError):
        manager.validate("props")


def test_private_external_dependencies_prevent_promotion(manager, workspace):
    source = workspace.root / "local-assets/decals/label.svg"
    source.parent.mkdir(parents=True)
    source.write_text("<svg/>")
    manager.create("study", "Study", "Artist")
    change(
        manager,
        "study",
        lambda d: d["dependencies"].append(
            {"scope": "private", "target": "decals/label.svg", "purpose": "Label"}
        ),
    )
    assert manager.validate("study")["valid"]
    assert not manager.move("study", "public")["can_move"]


def test_unregistered_invalid_duplicate_and_lock_reporting(manager, workspace):
    manager.create("study", "Study", "Artist")
    unregistered = workspace.directory("public") / "old-scene"
    unregistered.mkdir(parents=True)
    assert any(r["state"] == "unregistered" for r in manager.discover())
    (unregistered / "production.json").write_text("{broken json")
    assert any(r["state"] == "invalid" for r in manager.discover())
    (unregistered / "production.json").write_text(
        json.dumps(manager.get("study")["manifest"])
    )
    with pytest.raises(ValueError, match="found 2"):
        manager.get("study")
    lock = workspace.root / "build/production-management.lock"
    lock.write_text("12345")
    with pytest.raises(ValueError, match="lock exists"):
        manager.create("other", "Other", "Artist")
    assert lock.read_text() == "12345"


@pytest.mark.parametrize(
    "patch",
    [
        {"schema": "future"},
        {"id": "../../secret"},
        {"extra": True},
        {"frame_rate": float("nan")},
        {"paths": {"source": "/tmp"}},
        {"relocation": {"ready": "yes", "notes": "No"}},
        {
            "dependencies": [
                {"scope": "workspace", "target": "local-assets/secret", "purpose": "No"}
            ]
        },
        {
            "dependencies": [
                {
                    "scope": "private",
                    "target": "productions/props",
                    "purpose": "Use an ID",
                }
            ]
        },
    ],
)
def test_manifest_rejections(manager, patch):
    data = manager.create("study", "Study", "Artist")["manifest"]
    with pytest.raises(ValueError):
        ProductionManifest.parse({**data, **patch})


def test_workspace_alias_is_canonical_but_internal_links_stay_forbidden(tmp_path):
    real = tmp_path / "checkout"
    real.mkdir()
    alias = tmp_path / "checkout-alias"
    alias.symlink_to(real, target_is_directory=True)
    manager = ProductionManager(ProductionWorkspace(alias))
    source = Path(manager.create("study", "Study", "Artist")["path"])
    assert source.is_relative_to(real)
    assert manager.validate("study")["valid"]


def test_unknown_rights_can_be_withdrawn_to_private(manager):
    manager.create("study", "Study", "Artist", "public")
    change(manager, "study", lambda d: d["publication"].update(reviewed=False))
    assert not manager.validate("study")["valid"]
    assert manager.move("study", "private", apply=True)["applied"]
    assert manager.validate("study")["valid"]


def test_missing_dependency_and_empty_directory_changes_are_reported(manager):
    source = Path(manager.create("study", "Study", "Artist")["path"])
    plan = manager.move("study", "public")
    (source / "assets/new-empty-directory").mkdir()
    with pytest.raises(ValueError, match="changed since"):
        manager.move("study", "public", apply=True, expected_digest=plan["digest"])
    change(
        manager,
        "study",
        lambda d: d["dependencies"].append(
            {"scope": "production", "target": "missing", "purpose": "Missing"}
        ),
    )
    plan = manager.move("study", "public")
    assert not plan["can_move"]
    assert "found 0" in str(plan["errors"])


def test_dependency_source_integrity_is_checked_transitively(manager):
    props = Path(manager.create("props", "Props", "Artist", "public")["path"])
    manager.create("film", "Film", "Artist")
    change(
        manager,
        "film",
        lambda d: d["dependencies"].append(
            {"scope": "production", "target": "props", "purpose": "Props"}
        ),
    )
    (props / "README.md").unlink()
    assert "props: Missing declared path" in str(manager.validate("film")["errors"])
    assert not manager.move("film", "public")["can_move"]
    (props / "README.md").write_text("Restored")
    change(manager, "props", lambda d: d["licenses"].update(artwork="unknown"))
    assert "unknown licence" in str(manager.validate("film")["errors"])


def test_standard_config_workspace_override_is_respected(tmp_path, capsys):
    assert (
        main(
            ["projects", "init", "study", "--title", "Study", "--author", "Artist"],
            config=WaxworksConfig(workspace=tmp_path),
        )
        == 0
    )
    assert Path(json.loads(capsys.readouterr().out)["path"]).is_relative_to(tmp_path)


def test_source_and_declared_dependency_follow_renamed_and_moved_projects(manager, workspace):
    manager.create('props', 'Props', 'Artist')
    manager.create('film', 'Film', 'Artist')
    change(manager, 'film', lambda d: d['dependencies'].append(
        {'scope': 'production', 'target': 'props', 'purpose': 'Shared original mesh'}))
    mesh = manager.source('props') / 'assets/mesh.txt'
    mesh.write_text('original mesh')
    renamed = workspace.directory('private') / 'different-directory'
    manager.source('props').rename(renamed)
    assert manager.dependency('film', 'production', 'props', 'assets/mesh.txt').read_text() == 'original mesh'
    manager.move('props', 'public', apply=True)
    assert manager.dependency('film', 'production', 'props', 'assets/mesh.txt') == workspace.directory('public') / 'different-directory/assets/mesh.txt'
    with pytest.raises(ValueError, match='Undeclared'):
        manager.dependency('film', 'private', 'unlisted')
    with pytest.raises(ValueError, match='Unsafe'):
        manager.source('props', '../film')
    (manager.source('props') / 'linked').symlink_to(mesh)
    with pytest.raises(ValueError, match='Symlinks'):
        manager.source('props', 'linked')


def test_references_remain_metadata_with_optional_build_cache(manager, workspace):
    manager.create('study', 'Study', 'Artist')
    reference = {'id': 'bottle', 'permalink': 'https://example.com/bottle',
                 'purpose': 'Neck proportions', 'cache_path': 'references/study/bottle.jpg'}
    change(manager, 'study', lambda d: d['references'].append(reference))
    assert manager.validate('study')['valid']  # Download is optional; no network access.
    cache = workspace.root / 'build/references/study/bottle.jpg'
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b'cached reference')
    manager.move('study', 'public', apply=True)
    assert cache.read_bytes() == b'cached reference'
    assert not (manager.source('study') / 'assets/bottle.jpg').exists()
    (manager.source('study') / 'assets/bottle.jpg').write_bytes(cache.read_bytes())
    assert not manager.validate('study')['valid']
    assert not manager.move('study', 'private')['can_move']


@pytest.mark.parametrize('field,value', [
    ('cache_path', '../reference.jpg'), ('cache_path', 'assets/reference.jpg'),
    ('cache_path', 'references/another-production/reference.jpg'),
    ('permalink', 'file:///tmp/reference.jpg'), ('permalink', 'https://user:secret@example.com'),
    ('purpose', ''),
])
def test_invalid_reference_metadata_is_rejected(manager, field, value):
    manager.create('study', 'Study', 'Artist')
    data = manager.get('study')['manifest']
    data['references'] = [{'id': 'ref', 'permalink': 'https://example.com/ref',
                           'purpose': 'Shape study', field: value}]
    with pytest.raises(ValueError):
        ProductionManifest.parse(data)


def test_active_selection(workspace, manager, capsys):
    class LocalConfig(WaxworksConfig):
        def get_production_workspace(self):
            return workspace

    def projects(*args):
        assert main(["projects", *args], config=LocalConfig()) == 0
        return json.loads(capsys.readouterr().out)

    for kind in ("film", "study", "still"):
        projects("init", kind, "--kind", kind, "--title", kind, "--author", "Artist")
    assert [r["id"] for r in projects("list", "--active")] == ["film"]
    projects("deactivate", "film")
    assert not projects("list", "--active")
    projects("activate", "study")
    assert [r["id"] for r in projects("list", "--active")] == ["study"]
    change(manager, "study", lambda d: d.update(status="complete"))
    assert not projects("list", "--active")
    with pytest.raises(ValueError):
        manager.set_active("study", True)
    change(manager, "still", lambda d: d.update(active="yes"))
    assert any(r["state"] == "invalid" for r in projects("list"))


def test_shot_subject_is_required_without_portrait_crop(manager):
    project = manager.create("subjects", "Subjects", "Artist", kind="film")
    path = Path(project["path"]) / "shot-framing.json"
    assert not manager.validate("subjects")["errors"]
    change(manager, "subjects", lambda d: d.update(duration_seconds=2, frame_rate=24))
    assert manager.validate("subjects")["errors"]
    for shot in ({}, {"subject": "   "}, {"subject": None}, {"subject": "TBD"}):
        path.write_text(json.dumps({"shots": [{"start_frame": 0, **shot}]}))
        assert "subject" in str(manager.validate("subjects")["errors"])
    path.write_text(
        json.dumps({"shots": [{"start_frame": 0, "subject": "Light through rain"}]})
    )
    assert not manager.validate("subjects")["errors"]
    (path.parent / "timing.json").write_text(
        '{"sections":[{"start_frame":0},{"start_frame":24}]}'
    )
    assert manager.validate("subjects")["errors"]
