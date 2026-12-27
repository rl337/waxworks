"""Thin CLI adapter contracts; story workflows live in test_action_acceptance."""

import ast
import json
from pathlib import Path

import pytest

from waxworks.actions import AssetActions, ProjectActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector

pytestmark = pytest.mark.cli_adapter


class SelectedProjects(ProjectActions):
    def list(self):
        return [{"id": "selected-action"}]


class SelectedAssets(AssetActions):
    def list(self):
        return {"assets": ["selected-action"], "scenes": []}


class Config(WaxworksConfig):
    def get_project_actions_class(self):
        return SelectedProjects

    def get_asset_actions_class(self):
        return SelectedAssets


def test_cli_and_programmatic_hosts_use_same_rebound_actions(tmp_path, capsys):
    config = Config(workspace=tmp_path, generator_store=tmp_path / "runs.json")
    host = build_injector(config)
    for command, action in [("projects", ProjectActions), ("assets", AssetActions)]:
        assert main([command, "list"], config=config) == 0
        assert json.loads(capsys.readouterr().out) == host.inject(action).list()


def test_cli_injects_only_application_actions_not_domain_services():
    directory = Path(__file__).resolve().parents[1] / "src/waxworks/commands"
    calls = []
    for file in directory.glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text())):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "inject"
            ):
                assert len(node.args) == 1 and isinstance(node.args[0], ast.Name)
                assert node.args[0].id.endswith("Actions"), (file, node.lineno)
                calls.append(node.args[0].id)
    assert {
        "AssetActions",
        "GeneratorActions",
        "ProjectActions",
        "OperatorActions",
        "InfoActions",
    } <= set(calls)
