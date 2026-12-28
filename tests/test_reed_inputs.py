"""Only reachable render inputs should retire the Reed Bed EXR cache."""

from pathlib import Path

from scripts.reed_inputs import dependencies, render_sources


def test_lazy_relative_imports_and_unrelated_model_exports(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    models = tmp_path / "src/waxworks/models"
    models.mkdir(parents=True)
    worker = scripts / "worker.py"
    worker.write_text("def frame():\n    from waxworks.models.bee import draw\n")
    bee = models / "bee.py"
    bee.write_text("from .wing import beat")
    wing = models / "wing.py"
    wing.write_text("from .bee import draw")
    init = models / "__init__.py"
    init.write_text('from .rod_shell import Rod\n__all__ = ["Rod"]')
    rod = models / "rod_shell.py"
    rod.write_text("class Rod: pass")
    assert dependencies(tmp_path, ["worker"]) == {worker, bee, wing}
    worker.write_text("from waxworks.models import Rod")
    assert dependencies(tmp_path, ["worker"]) == {worker, init, rod}
    worker.write_text("import waxworks.models.bee")
    init.write_text("configure_renderer()")
    assert init in dependencies(tmp_path, ["worker"])


def test_reed_render_dependencies():
    root = Path(__file__).resolve().parents[1]
    paths = {p.relative_to(root).as_posix() for p in render_sources(root)}
    assert {
        "scripts/bench_bee_sequence.py",
        "scripts/reed_worker.py",
        "scripts/bench_camera.c",
        "scripts/storm_cuda.cu",
        "scripts/storm_air.cuh",
        "src/waxworks/environment/bumblebee.py",
    } <= paths
    assert "src/waxworks/models/rod_shell.py" not in paths
    assert "src/waxworks/models/__init__.py" not in paths
    assert "scripts/reed_master.py" not in paths
