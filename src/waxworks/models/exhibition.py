"""Structured declarations shared by pydoc, public galleries and source packs."""

import inspect
import math
import re
from dataclasses import asdict, dataclass, fields, is_dataclass
from typing import Annotated, get_args, get_origin, get_type_hints


@dataclass(frozen=True)
class Dependency:
    """Mark an owned field on a dataclass using typing.Annotated.

    The optional description explains the relationship in pydoc. Mark the
    field itself, including optional values or ordered sequences. Actual
    values decide the graph. A compatible alternative is not a dependency.
    """

    description: str = ""


def dependency_fields(model):
    """Return field names and markers in declaration order, including inherited fields.

    Only trusted model annotations are evaluated. Multiple markers on one
    field are ambiguous and raise ValueError. No instance is constructed.
    """
    if not is_dataclass(model):
        return {}
    hints = get_type_hints(model, include_extras=True)
    result = {}
    for field in fields(model):
        hint = hints.get(field.name)
        if get_origin(hint) is Annotated:
            for extra in get_args(hint)[1:]:
                if isinstance(extra, Dependency):
                    if field.name in result:
                        raise ValueError(f"Duplicate dependency marker on {field.name}")
                    result[field.name] = extra
    return result


def dependencies(root, *, recursive=True):
    """Return the configured objects required by root, excluding root itself.

    Walk marked fields in order, expanding tuples and lists and skipping None.
    Shared instances appear once. Use recursive=False for direct edges only.
    Repeated identities end only their branch, including references to root.
    Scalar placeholders and malformed declarations raise ValueError.
    No filesystem access, object creation or publication is performed.

    >>> from dataclasses import dataclass
    >>> from typing import Annotated
    >>> from waxworks.models.exhibition import Dependency, dependencies
    >>> @dataclass
    ... class Part:
    ...     name: str
    ...     children: Annotated[tuple, Dependency("Fitted parts")] = ()
    >>> label = Part("Issues")
    >>> bottle = Part("Bottle", (label,))
    >>> [x.name for x in dependencies(Part("Desk", (bottle, label)))]
    ['Bottle', 'Issues']
    >>> bottle.children = (bottle, label)
    >>> dependencies(bottle) == (label,)
    True
    """
    seen = {id(root)}
    result = []

    def children(obj):
        return (getattr(obj, name) for name in dependency_fields(type(obj)))

    # Keep a stack of iterators so even long cycles need no Python recursion.
    stack = [children(root)]
    while stack:
        try:
            value = next(stack[-1])
        except StopIteration:
            stack.pop()
            continue
        if value is None or id(value) in seen:
            continue
        seen.add(id(value))
        if isinstance(value, (list, tuple)):
            stack.append(iter(value))
        elif isinstance(value, type) or not is_dataclass(value):
            raise ValueError("Dependency requires a configured dataclass object")
        else:
            result.append(value)
            if recursive:
                stack.append(children(value))
    return tuple(result)


@dataclass(frozen=True)
class Control:
    """Expose an Annotated study field as an inspection control.

    Label names the widget. Samples must be unique, match the scalar type
    and contain the field default. Unit supplies display units. Temporal
    axes scrub in sample order. Controls never change production defaults.
    """

    label: str
    samples: tuple
    unit: str = ""
    temporal: bool = False


def controls(study):
    """Describe annotated scalar dataclass fields. Reject ambiguous defaults."""
    hints = get_type_hints(study, include_extras=True)
    result = []
    for field in fields(study):
        hint = hints[field.name]
        if get_origin(hint) is not Annotated:
            continue
        kind, *extras = get_args(hint)
        axes = [a for a in extras if isinstance(a, Control)]
        if not axes:
            continue
        (axis,) = axes
        if (
            kind not in (int, float, str)
            or field.default not in axis.samples
            or len(set(axis.samples)) != len(axis.samples)
            or any(type(x) is not kind for x in (*axis.samples, field.default))
        ):
            raise ValueError(f"Invalid preview samples for {field.name}")
        result.append(
            {
                **asdict(axis),
                "samples": list(axis.samples),
                "name": field.name,
                "default": field.default,
                "type": kind.__name__,
            }
        )
    return result


@dataclass(frozen=True)
class NativeView:
    """Native studio camera. Angles are degrees and colours are linear RGB.

    Organ framing requires a specimen focus. The first view must fit the
    whole plant at all ages. Padding scales the bounds diagonal.
    """

    key: str
    label: str
    elevation: float = 30
    azimuth: float = 0
    padding: float = 1.08
    organ: bool = False
    minimum_day: int = 0
    detail: bool = True
    background: tuple[float, float, float] = (0.019, 0.039, 0.031)
    sun: tuple[float, float, float] = (-0.58, -0.61, 0.65)

    def __post_init__(self):
        if (
            not all(
                math.isfinite(x)
                for x in (
                    self.elevation,
                    self.azimuth,
                    self.padding,
                    *self.sun,
                    *self.background,
                )
            )
            or not -90 <= self.elevation <= 90
            or self.padding <= 0
            or len(self.background) != 3
            or len(self.sun) != 3
            or not any(self.sun)
            or any(not 0 <= x <= 1 for x in self.background)
        ):
            raise ValueError("Invalid studio camera or illumination")


@dataclass(frozen=True)
class SvgView:
    """Front projection. Width uses profile units, vertical bounds use body fractions."""

    key: str
    label: str
    width: float
    top: float
    bottom: float
    detail: str = "full"

    def __post_init__(self):
        if (
            self.detail not in ("full", "macro")
            or not all(math.isfinite(x) for x in (self.width, self.top, self.bottom))
            or self.width <= 0
            or self.top >= self.bottom
        ):
            raise ValueError("Invalid projection bounds or detail")


@dataclass(frozen=True)
class Exhibit:
    """Declare public presentation and distribution intent on a class.

    Use packs for explicit distribution roots. A named pack also supplies a
    gallery filter. Required children inherit pack inclusion during traversal.
    Productions describe provenance and collections group across productions.
    Set gallery=False on internal parts. This never grants publication rights.

    Applies_to lists compatible model classes, including subclasses. It
    does not select resources. Mark actual owned fields with Dependency.
    Study supplies Control axes. Views declare ordered camera or SVG crops.
    Decorate outside dataclass so field metadata is available to pydoc.
    Use incomplete for a known limitation and a concrete reason to revisit it.
    It is advisory and never changes rendering, eligibility or validation.
    An empty note means no recorded gap, not a certification.
    Finish roles name interchangeable surfaces in the local scene look.
    The mesh supplies the original role. Alternatives affect inspection only.

    >>> from waxworks.models.exhibition import Exhibit
    >>> Exhibit(finish_roles=("amber", "green")).finish_roles
    ('amber', 'green')

    Inherit unchanged declarations or use dataclasses.replace to specialise.
    """

    packs: tuple[str, ...] = ()
    study: type | None = None
    gallery: bool = True
    applies_to: tuple[type, ...] = ()

    productions: tuple[str, ...] = ()
    collections: tuple[str, ...] = ()
    views: tuple[NativeView | SvgView, ...] = ()
    finish_roles: tuple[str, ...] = ()
    incomplete: str = ""

    def __post_init__(self):
        if not isinstance(self.incomplete, str) or (
            self.incomplete and not self.incomplete.strip()
        ):
            raise ValueError("Expected an actionable incomplete object note")
        if self.finish_roles and (
            len(set(self.finish_roles)) != len(self.finish_roles)
            or len(self.finish_roles) < 2
            or any(
                not re.fullmatch(r"[a-z][a-z0-9_]*", role) for role in self.finish_roles
            )
        ):
            raise ValueError("Finish roles must be distinct local material names")
        for name in (*self.packs, *self.collections, *self.productions):
            if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", name):
                raise ValueError("Invalid gallery membership name")
        keys = [v.key for v in self.views]
        if len(set(keys)) != len(keys) or any(
            not re.fullmatch(r"[a-z][a-z0-9_-]*", key) or key == "day" for key in keys
        ):
            raise ValueError("Invalid or duplicate view key")
        if self.views:
            first = self.views[0]
            if not isinstance(first, (NativeView, SvgView)) or any(
                type(v) is not type(first) for v in self.views
            ):
                raise ValueError("Choose one renderer per family")
            if isinstance(first, NativeView) and (first.minimum_day or first.organ):
                raise ValueError("First view must be available throughout")

    def builds(self, owner=None):
        """Return named gallery builds, optionally including an individual source owner."""
        if not self.gallery:
            return ()
        productions = (*self.productions, *((owner,) if owner else ()))
        return tuple(
            dict.fromkeys(
                [f"production:{p}" for p in productions]
                + [f"collection:{c}" for c in self.collections]
                + [f"pack:{p}" for p in self.packs]
            )
        )

    def presentation(self):
        """Return JSON-compatible renderer settings in authored order."""
        renderer = (
            ("native" if isinstance(self.views[0], NativeView) else "svg")
            if self.views
            else "static"
        )
        return dict(
            renderer=renderer,
            views=[asdict(v) for v in self.views],
            builds=list(self.builds()),
        )

    def matches(self, model: type) -> bool:
        """Return whether this public texture or decal targets the given model class.

        Empty targets opt out. Subclasses inherit eligibility. No instances are built.
        """
        return self.gallery and issubclass(model, self.applies_to)

    def __call__(self, model):
        """Attach metadata and extend the class documentation for stock pydoc."""
        model.__exhibit__ = self
        lines = [
            f"Gallery: {'yes' if self.gallery else 'no'}. Source packs: {', '.join(self.packs) or 'none'}."
        ]
        if self.incomplete:
            lines.append(f"Incomplete — {self.incomplete}")
        if self.finish_roles:
            lines.append("Preview finishes: " + ", ".join(self.finish_roles))
        if self.builds():
            lines.append("Gallery builds: " + ", ".join(self.builds()))
        for view in self.views:
            lines.append(f"{view.label} ({self.presentation()['renderer']}) — {view}")
        for name, marker in dependency_fields(model).items():
            lines.append(f"Requires (when bound): {name}. {marker.description}")
        if self.applies_to:
            lines.append(
                "Applies to: " + ", ".join(t.__name__ for t in self.applies_to)
            )
        if self.study:
            for axis in controls(self.study):
                unit = " " + axis["unit"] if axis["unit"] else ""
                values = ", ".join(map(str, axis["samples"]))
                category = "temporal" if axis["temporal"] else "inspection"
                lines.append(
                    f"{axis['name']} ({category}) — {axis['label']}. Default {axis['default']}{unit}. Samples: {values}."
                )
        model.__doc__ = (
            inspect.cleandoc(model.__doc__ or "") + "\n\n" + "\n\n".join(lines)
        )
        return model

    def describe(self, shape):
        """Build fresh portable metadata from a public preset and its model class."""
        cls = shape.model_class
        return dict(
            schema="waxworks.exhibit/1",
            asset=shape.asset_id,
            model=f"{cls.__module__}.{cls.__qualname__}",
            gallery=self.gallery,
            dependency_fields=list(dependency_fields(cls)),
            **self.presentation(),
            packs=list(self.packs),
            dimensions=[p.to_dict() for p in shape.definition().parameters],
            study=f"{self.study.__module__}.{self.study.__qualname__}"
            if self.study
            else None,
            controls=controls(self.study) if self.study else [],
        )
