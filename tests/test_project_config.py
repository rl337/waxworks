"""Production identity, package isolation and CLI-scoped import paths."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pyiv.config import Config

from waxworks.cli import main
from waxworks.di import ProjectConfig, ProjectConfigs, WaxworksConfig, build_injector
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from waxworks.rendering.metal_renderer import MetalRenderer
from waxworks.rendering.render_contract import Renderer, RenderService


def test_collection_packages_and_scoped_bindings(tmp_path):
    host = build_injector(WaxworksConfig(workspace=tmp_path))
    manager = host.inject(ProductionManager)
    configs = host.inject(ProjectConfigs)
    for visibility in ("public", "private"):
        ident = visibility + "-film"
        manager.create(ident, ident, "Ada", visibility)
        root = manager.source(ident)
        assert not (root / "__init__.py").exists()
        assert (root.parent / "__init__.py").is_file()
        root.rename(root.parent / "same-folder")
    private = manager.source("private-film")
    (private.parent / "__init__.py").write_text("MARKER = 42")
    (private / "project_config.py").write_text("""
from . import MARKER
from waxworks.di import ProjectConfig as Base
from waxworks.rendering.metal_renderer import MetalRenderer
class Custom(MetalRenderer):
    marker = MARKER
class ProjectConfig(Base):
    def get_renderer_class(self):
        return Custom
""")
    assert configs.discover() == ["private-film", "public-film"]
    cfg = configs.load("private-film")
    assert isinstance(cfg, ProjectConfig) and isinstance(cfg, Config)
    graph = build_injector(cfg)
    assert graph.inject(ProjectConfig) is cfg
    assert graph.inject(RenderService).renderer.marker == 42
    assert type(configs.injector("public-film").inject(Renderer)) is MetalRenderer
    assert type(host.inject(Renderer)) is MetalRenderer
    assert not list(private.rglob("*.pyc"))


def test_extra_roots_cli_and_child_imports(tmp_path, capsys, monkeypatch):
    original = sys.path[:]
    monkeypatch.setenv("PYTHONPATH", "previous")
    monkeypatch.delenv("WAXWORKS_PROJECT_DIRS", raising=False)
    host = WaxworksConfig(workspace=tmp_path / "main")
    args = []
    for name in ("alpha", "beta"):
        manager = ProductionManager(ProductionWorkspace(tmp_path / name))
        manager.create(name, name, "Ada", "public")
        path = manager.source(name)
        (path / "project_config.py").write_text("raise RuntimeError('not metadata')")
        (path.parent / f"{name}_helper.py").write_text("value=1")
        args.extend(["--project-dir", str(path.parent)])

    discover = ProductionManager.discover

    def probe(self):
        assert all(str(Path(p).resolve()) in sys.path for p in args[1::2])
        subprocess.run(
            [sys.executable, "-B", "-c", "import alpha_helper,beta_helper"],
            check=True,
        )
        return discover(self)

    monkeypatch.setattr(ProductionManager, "discover", probe)
    assert main([*args, "projects", "list"], config=host) == 0
    assert [row["id"] for row in json.loads(capsys.readouterr().out)] == [
        "alpha",
        "beta",
    ]
    assert sys.path == original
    assert os.environ["PYTHONPATH"] == "previous"
    assert "WAXWORKS_PROJECT_DIRS" not in os.environ


def test_bad_project_exports_fail_on_selection(tmp_path):
    host = build_injector(WaxworksConfig(workspace=tmp_path))
    manager = host.inject(ProductionManager)
    manager.create("test-film", "Test", "Ada")
    manager.source("test-film", "project_config.py").write_text(
        "ProjectConfig = object"
    )
    with pytest.raises(TypeError, match="concrete ProjectConfig"):
        host.inject(ProjectConfigs).load("test-film")


def test_status_checks_the_binding_and_isolates_failed_configs(tmp_path, capsys):
    config = WaxworksConfig(workspace=tmp_path)
    manager = build_injector(config).inject(ProductionManager)
    for ident in ("broken", "good", "missing", "invalid"):
        manager.create(ident, ident, "Ada")
    with manager.source("broken", "project_config.py").open("a") as stream:
        stream.write(
            "\n    def configure(self):\n        raise RuntimeError('binding failed')\n"
        )
    manager.source("missing", "project_config.py").unlink()
    manager.source("invalid", "project_config.py").write_text("not python !")
    assert main(["projects", "status"], config=config) == 1
    rows = {r["id"]: r for r in json.loads(capsys.readouterr().out)}
    assert rows["good"]["injectable"] is True
    assert "binding failed" in rows["broken"]["injection_error"]
    assert all(not rows[k]["injectable"] for k in ("broken", "invalid", "missing"))
    assert main(["projects", "status", "good"], config=config) == 0
    assert json.loads(capsys.readouterr().out)["renderer"] == "MetalRenderer"


def test_default_project_dirs_are_workspace_relative_and_additive(
    tmp_path, monkeypatch
):
    monkeypatch.delenv("WAXWORKS_PROJECT_DIRS", raising=False)
    host = WaxworksConfig(workspace=tmp_path)
    public = tmp_path / "productions"
    private = tmp_path / "local-assets/productions"
    extra = tmp_path / "extra"
    seen = []

    def capture_paths(self):
        seen.append(
            [p for p in sys.path if p in {str(public), str(private), str(extra)}]
        )
        return []

    monkeypatch.setattr(ProductionManager, "discover", capture_paths)
    public.mkdir()
    assert main(["projects", "list"], config=host) == 0
    assert not private.exists()
    private.mkdir(parents=True)
    extra.mkdir()
    assert main(["projects", "list"], config=host) == 0
    assert (
        main(
            [
                "--project-dir",
                str(extra),
                "--project-dir",
                str(public),
                "projects",
                "list",
            ],
            config=host,
        )
        == 0
    )
    assert seen == [
        [str(public)],
        [str(public), str(private)],
        [str(public), str(private), str(extra)],
    ]


def test_public_clock_and_preview_capabilities(monkeypatch):
    from waxworks.di import TimelineRenderer

    monkeypatch.delenv("WAXWORKS_SPARK_HOST", raising=False)
    configs = build_injector().inject(ProjectConfigs)
    for ident, count, preview in (("first-light", 1, False), ("riverbed-resonance", 5184, False),
                                  ("reed-bed", 5472, True)):
        assert configs.status(ident)["preview_capable"] is preview
        timeline = configs.injector(ident).inject(TimelineRenderer)
        assert timeline.frame_count == count
        if preview:
            assert timeline.spark_host is None
            with pytest.raises(ValueError, match="WAXWORKS_SPARK_HOST"):
                timeline.idle_preview()
