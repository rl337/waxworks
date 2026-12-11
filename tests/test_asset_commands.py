"""CLI coverage for ``waxworks assets``."""

from __future__ import annotations

import json

import pytest

from waxworks.cli import main


def test_assets_list_includes_catalog(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["assets", "list"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert "waxworks.desk_lamp" in payload["assets"]
    assert "waxworks.crate" in payload["assets"]
    assert "waxworks.lamp_pair" in payload["scenes"]
    assert "waxworks.minimalist_office" in payload["scenes"]


def test_assets_instantiate_lamp(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        [
            "assets",
            "instantiate",
            "--asset-id",
            "waxworks.desk_lamp",
            "--param",
            "lit=true",
            "--param",
            "height_m=0.5",
        ]
    )
    assert code == 0
    manifest = json.loads(capsys.readouterr().out)
    assert manifest["schema"] == "waxworks.game_asset/1"
    assert manifest["parameters"]["lit"] is True
    assert manifest["parameters"]["height_m"] == 0.5
    assert manifest["export"]["bytes"] is None
    assert manifest["export"]["source_up_axis"] == "z"


def test_assets_instantiate_rejects_unknown_parameter(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        [
            "assets",
            "instantiate",
            "--asset-id",
            "waxworks.desk_lamp",
            "--param",
            "color=red",
        ]
    )
    assert code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("unknown_parameter:")


def test_container_preview_command(tmp_path, capsys):
    assert (
        main(
            [
                "assets",
                "preview-containers",
                "--output",
                str(tmp_path),
                "--segments",
                "12",
            ]
        )
        == 0
    )
    assert str(tmp_path / "index.html") in capsys.readouterr().out
    payload = json.loads((tmp_path / "container_meshes.json").read_text())
    assert len(payload["assets"]) == 6
    assert payload["look"]["shaders"][0]["parameters"]["metallic"] == 1
    assert "createMaterialRenderer" in (tmp_path / "index.html").read_text()
