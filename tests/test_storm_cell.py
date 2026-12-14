"""LIVE-08. Repeatable storm recipes and native control layout."""

import re
from dataclasses import fields, replace
from pathlib import Path

import pytest

from waxworks.environment.storm import StormCell, presets


def test_storm_controls_match_native_layout():
    source = (
        Path(__file__).resolve().parents[1] / "scripts/storm_volume.c"
    ).read_text()
    block = source.split("typedef struct {")[1].split("} Storm;")[0]
    names = re.findall(r"\w+", block.replace("float ", ""))
    assert names == [f.name for f in fields(StormCell) if f.name != "seed"]


def test_recipes_restore_independent_parameters():
    cells = presets()
    assert len(set(cells.values())) == 4
    for cell in cells.values():
        assert StormCell.from_json(cell.to_json()) == cell
    isolated = replace(cells["striated"], rain=0)
    assert isolated.bands == cells["striated"].bands
    assert cells["striated"].rain > 0


@pytest.mark.parametrize(
    "change",
    [
        {"seed": -1},
        {"radius_km": 0},
        {"rotation_rad_s": float("nan")},
        {"sun_z": -1},
        {"band_spacing_km": 0},
        {"rain": -1},
        {"opacity": True},
    ],
)
def test_invalid_storm_parameters(change):
    with pytest.raises(ValueError):
        StormCell(**change)
