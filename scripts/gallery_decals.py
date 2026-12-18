"""Publish original artwork and its inverse model links from one compatibility check."""

import json
from html import escape
from shutil import copyfile

from waxworks.models.decals import Decal, label_bindings, production_decals
from waxworks.models.exhibition import dependencies


def decal_usage(manager):
    """Resolve production bindings before any public artwork is copied."""
    usage = {}
    for root in label_bindings():
        declaration = root.__exhibit__
        if manager.get(declaration.productions[0])["visibility"] != "public":
            continue
        for obj in dependencies(root):
            if not isinstance(obj, Decal):
                continue
            if manager.get(obj.production)["visibility"] != "public":
                raise ValueError("Public binding requires a private decal")
            manager.source(obj.production, obj.source)
            usage.setdefault(obj, []).append(root)
    return usage


def decal_builds(decal, parents):
    return tuple(
        dict.fromkeys(
            (
                *decal.__exhibit__.builds(decal.production),
                *(
                    f"pack:{pack}"
                    for parent in parents
                    for pack in parent.__exhibit__.packs
                ),
            )
        )
    )


def write_decals(directory, shapes, manager, decals=None):
    directory.mkdir(parents=True, exist_ok=True)
    choices = {shape.key: [] for shape in shapes}
    cards = []
    usage = decal_usage(manager)
    for decal in production_decals() if decals is None else decals:
        declaration = type(decal).__exhibit__
        project = manager.get(decal.production)
        if not declaration.gallery or project["visibility"] != "public":
            continue
        source = manager.source(decal.production, decal.source)
        key = decal.key
        copyfile(source, directory / f"{key}.svg")
        links = []
        targets = []
        for shape in shapes:
            if declaration.matches(shape.model_class):
                choices[shape.key].append(decal)
                targets.append(shape.asset_id)
                links.append(
                    f'<a href="../objects/{shape.key}.html?decal={key}">{escape(shape.label)}</a>'
                )
        parents = usage.get(decal, [])
        builds = decal_builds(decal, parents)
        owners = [type(parent).__name__ for parent in parents]
        packs = [g.removeprefix("pack:") for g in builds if g.startswith("pack:")]
        record = dict(
            asset_id=f"decal.{key}",
            title=decal.title,
            production=decal.production,
            artwork=f"{key}.svg",
            usage=decal.usage,
            builds=builds,
            used_by=owners,
            included_in_packs=packs,
            requires=[f"{key}.svg"],
            applies_to=targets,
            creator="Richard Lee",
            license="CC-BY-4.0",
        )
        (directory / f"{key}.json").write_text(json.dumps(record, indent=2) + "\n")
        cards.append(f"""<article id="{key}"><a href="{key}.svg"><img src="{key}.svg" alt="{escape(decal.title)} artwork"></a>
        <small>{escape(project["title"])} · {escape(decal.usage)}</small><h2>{escape(decal.title)}</h2>
        <a href="{key}.svg">Original SVG</a> · <a href="{key}.json">Object details</a>
        <p>Used by {escape(", ".join(owners)) if owners else "no configured object"}<br>Included in packs · {escape(", ".join(packs)) or "None"}</p>
        <nav>{"Try on " if links else ""}{" / ".join(links)}</nav></article>""")
    (directory / "index.html").write_text(
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Labels and decals · Waxworks</title><style>
body{background:#faf8f2;color:#203c36;margin:auto;max-width:1160px;padding:4vw;font:16px/1.55 system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:22px}
article{padding:18px;background:#fffdf8;border:1px solid #d8dbd1;border-radius:16px}
article:target{outline:2px solid #986138}img{width:100%;height:290px;object-fit:contain;display:block;margin-bottom:20px}
a{color:#865122;text-underline-offset:4px}h1,h2{font:normal 2.8em Georgia;margin:.5em 0}h2{font-size:1.65em}
small{color:#56665d}nav{margin-top:15px;padding-top:12px;border-top:1px solid #dde1d7;font-size:.9em}
</style><a href="../gallery.html">← Object gallery</a><h1>Labels and decals</h1>
<p>Select a sheet to inspect the full artwork, or try it on a compatible object. Original art by Richard Lee · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></p><main>"""
        + "".join(cards)
        + "</main></html>"
    )
    return choices
