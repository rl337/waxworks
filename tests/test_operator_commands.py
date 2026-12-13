"""CLI dispatch contracts for developer tools and private production delegation."""
from pathlib import Path

import pytest

from waxworks.cli import main
from waxworks.di import WaxworksConfig
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from waxworks.repository_tasks import RepositoryTasks


class RecordingTasks(RepositoryTasks):
    calls = []

    def documentation(self, root, source_only=False):
        self.calls.append(("documentation", root, source_only))
        return 0

    def distribution(self, root):
        self.calls.append(("distribution", root))
        return 0

    def production(self, root, arguments):
        self.calls.append(("production", root, arguments))
        return 7


class TestConfig(WaxworksConfig):
    __test__ = False

    def get_repository_tasks_class(self):
        return RecordingTasks


def test_checkout_tasks_use_injected_runner():
    RecordingTasks.calls = []
    assert main(["check", "documentation", "--source-only"], config=TestConfig()) == 0
    assert RecordingTasks.calls[-1][0] == "documentation"
    assert RecordingTasks.calls[-1][2] is True
    assert main(["check", "distribution"], config=TestConfig()) == 0
    assert RecordingTasks.calls[-1][0] == "distribution"


def test_production_preserves_separator_and_exit_status():
    assert main(["production", "render-frames", "--", "--frames", "1"], config=TestConfig()) == 7
    assert RecordingTasks.calls[-1][2] == ["render-frames", "--", "--frames", "1"]


def test_missing_local_production_fails_explicitly(tmp_path: Path):
    with pytest.raises(RuntimeError, match="no local production"):
        RepositoryTasks(ProductionManager(ProductionWorkspace(tmp_path))).production(tmp_path, ["help"])


@pytest.mark.parametrize("arguments", [
    ["check", "--help"], ["check", "documentation", "--help"],
    ["check", "distribution", "--help"], ["render-study", "--help"],
    ["production", "--help"],
])
def test_operator_help_does_not_execute_jobs(arguments):
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 0
