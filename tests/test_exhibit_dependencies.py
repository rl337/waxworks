"""PACK-18 and GAL-13. Check real bindings and the model authoring contract."""

import importlib
import inspect
import json
import pkgutil
import pydoc
from dataclasses import dataclass, is_dataclass, replace
from typing import Annotated, get_args, get_origin, get_type_hints

import pytest

from waxworks.actions import OperatorActions
from waxworks.assets.meta_object import Camera, Light, SceneLook, Shader, Texture, World
from waxworks.di import build_injector
from waxworks.models.base import MeshObject
from waxworks.models.decals import Decal, label_bindings
from waxworks.models.detail import AdaptableDetailObject, FullDetailObject
from waxworks.models.exhibition import (
    Dependency,
    Exhibit,
    dependencies,
    dependency_fields,
)


@dataclass
class Assembly:
    children: Annotated[tuple, Dependency("Ordered members")]


def test_walk_actual_bindings_and_invalid_graphs():
    bottle, atlas = label_bindings()
    sheet = bottle.label
    root = Assembly((bottle, sheet, atlas))
    assert dependencies(root, recursive=False) == (bottle, sheet, atlas)
    assert dependencies(root) == (bottle, sheet, atlas, *atlas.sheets)
    assert dependencies(replace(bottle, label=None)) == ()
    with pytest.raises(ValueError, match="configured"):
        dependencies(Assembly(("unresolved",)))


def test_cycles_skip_only_the_repeated_instance():
    root = Assembly(())
    branch = Assembly(())
    first, second = Assembly(()), Assembly(())
    root.children = (root, branch, second)
    branch.children = (root, branch, first, first)
    expected = [branch, first, second]
    assert list(map(id, dependencies(root))) == list(map(id, expected))
    assert list(map(id, dependencies(root, recursive=False))) == [
        id(branch),
        id(second),
    ]


def test_long_cycle_and_self_referencing_sequence():
    root = Assembly(())
    node = root
    for _ in range(2000):
        node = Assembly((node,))
    items = [node]
    items.extend([items, Assembly(())])
    root.children = (items,)
    assert len(dependencies(root)) == 2001


def test_all_concrete_objects_are_declared():
    def object_hint(t):
        return (
            isinstance(getattr(t, "__exhibit__", None), Exhibit)
            or t is MeshObject
            or any(object_hint(arg) for arg in get_args(t))
        )

    roots = (
        MeshObject,
        AdaptableDetailObject,
        Decal,
        Texture,
        Shader,
        Camera,
        Light,
        World,
        SceneLook,
    )
    for package in ("waxworks.models", "waxworks.environment", "waxworks.assets"):
        for item in pkgutil.walk_packages(
            importlib.import_module(package).__path__, package + "."
        ):
            module = importlib.import_module(item.name)
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if cls.__module__ != item.name or cls in (
                    MeshObject,
                    AdaptableDetailObject,
                    FullDetailObject,
                ):
                    continue
                if (
                    not issubclass(cls, roots)
                    and not hasattr(cls, "__exhibit__")
                    and not (
                        package == "waxworks.assets"
                        and is_dataclass(cls)
                        and not cls.__name__.startswith("_")
                    )
                ):
                    continue
                assert isinstance(getattr(cls, "__exhibit__", None), Exhibit), cls
                owned = dependency_fields(cls)
                for name, t in get_type_hints(cls).items():
                    if object_hint(t) and get_origin(t) is not type:
                        assert name in owned, (cls, name)
                for name in owned:
                    assert name in pydoc.render_doc(cls, renderer=pydoc.plaintext)


@pytest.mark.acceptance
def test_pack_filters_include_only_bound_decal_artwork(tmp_path):
    action = build_injector().inject(OperatorActions)
    bottle, atlas = label_bindings()
    for parent in (bottle, atlas):
        (pack,) = parent.__exhibit__.packs
        folder = tmp_path / pack
        ids = action.gallery(folder, build="pack:" + pack)
        assert {i for i in ids if i.startswith("decal.")} == {
            "decal." + d.key for d in dependencies(parent)
        }
        assert "decal.concern" not in ids
        for decal in dependencies(parent):
            record = json.loads((folder / "decals" / (decal.key + ".json")).read_text())
            assert record["used_by"] == [type(parent).__name__]
            assert record["included_in_packs"] == [pack]
            assert (folder / "decals" / record["artwork"]).is_file()
    assert len(dependencies(atlas)) == 7
    assert "Requires (when bound): label" in pydoc.getdoc(type(bottle))


def test_incomplete_notes_are_advisory():
    clean = Exhibit(packs=("sample",))
    note = "Fixed scatter plane. Revisit for vertical surfaces."

    @replace(clean, incomplete=note)
    class Sample:
        pass

    exhibit = Sample.__exhibit__
    assert note in pydoc.plain(pydoc.render_doc(Sample))
    assert clean.builds() == exhibit.builds()
    assert clean.presentation() == exhibit.presentation()
    assert not clean.incomplete
    with pytest.raises(ValueError):
        Exhibit(incomplete="   ")
