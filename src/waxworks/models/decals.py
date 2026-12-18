"""Original surface artwork. Paths are relative to registered production roots."""

from dataclasses import dataclass
from typing import Annotated

from .containers.container import Bottle, OpenTin
from .exhibition import Dependency, Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Decal:
    """One editable SVG with a stable key, owning production and usage note.

    The source is a project-relative path. Constructing a decal performs no I/O.
    Compatibility belongs to the surface family and includes model subclasses.

    >>> from waxworks.models.decals import BottleLabel, TinWrap
    >>> from waxworks.models.containers.container import Bottle, SwingTopBottle
    >>> BottleLabel.__exhibit__.matches(SwingTopBottle)
    True
    >>> TinWrap.__exhibit__.matches(Bottle)
    False
    """

    key: str
    title: str
    production: str
    source: str
    usage: str


@Exhibit(collections=("decals",), applies_to=(Bottle,))
class BottleLabel(Decal):
    """Paper artwork for the body of a glass bottle."""


@Exhibit(collections=("decals",), applies_to=(OpenTin,))
class TinWrap(Decal):
    """Printed wrap with its front panel at the left of the sheet."""


def production_decals() -> tuple[Decal, ...]:
    """Return authored label sources in gallery order without reading the workspace."""
    first = "first-light"
    river = "riverbed-resonance"
    return (
        BottleLabel(
            "issues",
            "Issues",
            first,
            "assets/apothecary-labels/issues.svg",
            "Scene label",
        ),
        BottleLabel(
            "concern",
            "Concern",
            first,
            "assets/apothecary-labels/concern.svg",
            "Alternate draft",
        ),
        *(
            BottleLabel(key, title, river, key + ".svg", "Bottle atlas")
            for key, title in (
                ("subtidal-amber-ale", "Subtidal Amber Ale"),
                ("tidemark-pilsner", "Tidemark Pilsner"),
                ("lantern-lager", "Low Lantern Lager"),
            )
        ),
        *(
            TinWrap(key, title, river, f"tins/{key}.svg", "Tin design")
            for key, title in (
                ("towpath", "Towpath"),
                ("lowbank", "Lowbank"),
                ("nightshift", "Night Shift"),
                ("shallows", "Shallows"),
            )
        ),
    )


@Exhibit(productions=("first-light",), packs=("first-light",))
@dataclass(frozen=True)
class BottleDressing:
    """First Light's authored bottle dressing. None leaves the bottle bare.

    The scene consumes this binding. Compatible alternatives remain available
    in the gallery without becoming pack requirements.
    """

    label: Annotated[BottleLabel | None, Dependency("Selected front sheet")]


@Exhibit(productions=("riverbed-resonance",), packs=("riverbed-resonance",))
@dataclass(frozen=True)
class LabelAtlas:
    """Riverbed Resonance's sampler inputs, in production slot order.

    The builder reads these seven sheets. The older checked-in three-slot
    atlas is not a source of pack membership.
    """

    sheets: Annotated[tuple[Decal, ...], Dependency("Ordered sampler artwork")]


def label_bindings():
    """Return the configured bottle dressing and atlas without resolving paths.

    >>> from waxworks.models.decals import label_bindings
    >>> from waxworks.models.exhibition import dependencies
    >>> bottle, atlas = label_bindings()
    >>> [d.key for d in dependencies(bottle)]
    ['issues']
    >>> len(dependencies(atlas))
    7
    """
    decals = production_decals()
    by_key = {d.key: d for d in decals}
    if len(by_key) != len(decals):
        raise ValueError("Ambiguous decal key")
    order = (
        "subtidal-amber-ale",
        "tidemark-pilsner",
        "lantern-lager",
        "towpath",
        "lowbank",
        "nightshift",
        "shallows",
    )
    return BottleDressing(by_key["issues"]), LabelAtlas(
        tuple(by_key[name] for name in order)
    )
