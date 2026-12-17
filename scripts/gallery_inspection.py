"""Build static inspection pages from explicitly exhibited catalog models."""

import base64
import html
import itertools
import json
import math
import pydoc
from pathlib import Path


def _paper(snapshot):
    """Project the same retained paper cells as the mesh into a front elevation."""
    cells = set(snapshot.label.cells())
    runs = []
    for y in range(36):
        x = 0
        while x < 48:
            if (x, y) not in cells:
                x += 1
                continue
            start = x
            while (x, y) in cells:
                x += 1
            left = round(100 * math.sin((start / 48 - 0.5) * 2.34), 2)
            right = round(100 * math.sin((x / 48 - 0.5) * 2.34), 2)
            runs.append(f"M{left} {35 - y}H{right}v1H{left}Z")
    return "".join(runs), len(cells)


def _states(shape, declaration, metadata):
    """Evaluate the finite sample grid in Python. No model code executes in the browser."""
    axes = metadata["controls"]
    if not axes:
        return [], 0
    if math.prod(len(axis["samples"]) for axis in axes) > 128:
        raise ValueError("Gallery sample set exceeds 128 states")
    states = []
    bottle = shape.model()
    initial = 0
    for values in itertools.product(*(a["samples"] for a in axes)):
        params = dict(zip((a["name"] for a in axes), values))
        if all(params[a["name"]] == a["default"] for a in axes):
            initial = len(states)
        snapshot = declaration.study(**params).evaluate(bottle)
        paper, count = _paper(snapshot)
        pits = [
            [round(100 * math.cos(angle), 2), round(1 - z, 5), round(depth * 1e6, 2)]
            for angle, z, depth in snapshot.pits()
            if math.sin(angle) < 0
        ]
        states.append(
            dict(
                paper=paper,
                coverage=round(count / 1728 * 100, 1),
                roughness=round(snapshot.roughness, 3),
                pits=pits,
                macro=params["detail"] == "macro",
            )
        )
    return states, initial


def write_inspection(shape, target, decals=(), standalone=False):
    """Write the portable source metadata and a static-first page for one public shape."""
    declaration = shape.model_class.__exhibit__
    meta = declaration.describe(shape)
    states, initial = _states(shape, declaration, meta)
    directory = target.parent / "objects"
    directory.mkdir(exist_ok=True)
    (directory / f"{shape.key}.json").write_text(json.dumps(meta, indent=2) + "\n")
    dimensions = "".join(
        f"<tr><th>{html.escape(p['description'].capitalize())}</th><td>{p['default'] * 1000:g} mm</td><td>{p['minimum'] * 1000:g}–{p['maximum'] * 1000:g} mm</td></tr>"
        for p in meta["dimensions"]
    )
    fields = []
    views = meta["views"]
    if views:
        fields.append(
            '<label><span>View</span><select id="camera">'
            + "".join(
                f'<option value="{i}">{html.escape(v["label"])}</option>'
                for i, v in enumerate(views)
            )
            + "</select></label>"
        )
    for axis in meta["controls"]:
        samples = axis["samples"]
        name = html.escape(axis["name"])
        index = samples.index(axis["default"])
        label = html.escape(axis["label"])
        if axis["temporal"]:
            widget = f'<input type="range" min="0" max="{len(samples) - 1}" value="{index}" step="1">'
        else:
            options = "".join(
                f'<option value="{i}" {"selected" if i == index else ""}>{html.escape(str(v)).capitalize()}</option>'
                for i, v in enumerate(samples)
            )
            widget = f"<select>{options}</select>"
        fields.append(
            f'<label {"hidden" if views and name == "detail" else ""} data-name="{name}"><span>{label}</span>{widget}<output></output></label>'
        )
    height = round(200 * shape.height_m / shape.diameter_m, 3)
    side = [(100 * r, round(height * (1 - z), 3)) for z, r in shape.profile]
    profile = (
        "M"
        + " L".join(f"{x} {y}" for x, y in side + [(-x, y) for x, y in reversed(side)])
        + "Z"
    )
    artwork = f'<img src="../gallery-media/{shape.key}.svg" alt="Catalog mesh">'
    picker = ""
    # Keep the picker usable after a local preview server exits.
    prints = {
        d.key: "data:image/svg+xml;base64,"
        + base64.b64encode(
            (target.parent / "decals" / f"{d.key}.svg").read_bytes()
        ).decode("ascii")
        for d in decals
    }
    if decals:
        options = "".join(
            f'<option value="{d.key}">{html.escape(d.title)}</option>' for d in decals
        )
        picker = f"""<label><span>Label</span><select id="decal">{options}<option value="">No label</option></select></label>
        <a id="sheet-link" href="../decals/index.html#{decals[0].key}">View label in gallery</a>"""
    if decals and not states:
        artwork = f"""<svg viewBox="-130 -30 260 {height + 60}" role="img" aria-label="Tin front panel study">
        <defs><linearGradient id="metal"><stop stop-color="#596565"/><stop offset=".2" stop-color="#f1f1e9"/>
        <stop offset=".72" stop-color="#a5aeac"/><stop offset="1" stop-color="#505a59"/></linearGradient></defs>
        <rect x="-100" width="200" height="{height}" rx="5" fill="url(#metal)"/>
        <ellipse rx="100" ry="10" fill="#52615d" stroke="#bfc8c4" stroke-width="4"/>
        <svg x="-99" y="14" width="198" height="{height - 28}" overflow="hidden">
        <image id="print" width="300%" height="100%" preserveAspectRatio="none" href="{prints[decals[0].key]}"/></svg></svg>"""
        picker += "<p>Front panel fitted to this tin. The original sheet includes the full wrap.</p>"
    if states:
        first = views[0]
        box = f"{-first['width'] / 2} {first['top'] * height} {first['width']} {(first['bottom'] - first['top']) * height}"
        paper = (
            f'<image id="print" x="-92" width="184" height="36" preserveAspectRatio="none" href="{prints[decals[0].key]}"/>'
            if decals
            else ""
        )
        artwork = f"""<svg viewBox="{box}" role="img" aria-label="Glass and paper surface study">
        <defs><linearGradient id="glass"><stop stop-color="#251e18"/><stop offset=".13" stop-color="#b89150"/>
        <stop offset=".27" stop-color="#534023"/><stop offset=".7" stop-color="#7c5824"/><stop offset=".94" stop-color="#d4aa60"/><stop offset="1" stop-color="#211b17"/></linearGradient>
        <clipPath id="sheet"><path id="mask" d="{states[initial]["paper"]}"/></clipPath></defs>
        <ellipse cx="0" cy="{height + 7}" rx="124" ry="13" fill="#101c19" opacity=".2"/>
        <path d="{profile}" fill="url(#glass)" stroke="#28261b" stroke-width="3"/>
        <path id="frost" d="{profile}" fill="#b8b3a0" opacity=".08"/>
        <g id="pits"></g>
        <g transform="translate(0 {height * 0.56}) scale(1 {height * 0.325 / 36})" clip-path="url(#sheet)">
        <rect x="-100" width="200" height="36" fill="#f4e3b6"/>
        {paper}</g></svg>"""
        if shape.role == "green":
            artwork = artwork.replace(
                'fill="url(#glass)"',
                'fill="url(#glass)" style="filter:hue-rotate(62deg)"',
            )
        elif shape.role == "glass":
            artwork = artwork.replace(
                'fill="url(#glass)"',
                'fill="url(#glass)" style="filter:grayscale(.9) brightness(1.7)"',
            )
    values = dict(
        title=html.escape(shape.label),
        key=shape.key,
        dimensions=dimensions,
        art=artwork,
        picker=picker,
        description=html.escape(pydoc.getdoc(shape.model_class).split("\n\n")[0]),
        controls="".join(fields),
        model=html.escape(meta["model"]),
        hidden="" if states else "hidden",
        pack=html.escape(", ".join(meta["packs"]) or "None"),
        data=json.dumps(
            dict(
                prints=prints,
                axes=meta["controls"],
                states=states,
                views=views,
                initial=initial,
                height=height,
            ),
            separators=(",", ":"),
        ).replace("<", "\\u003c"),
    )
    page = Path(__file__).with_name("gallery_inspection.html").read_text()
    for key, value in values.items():
        page = page.replace("@" + key + "@", value)
    if standalone:
        import re

        page = re.sub(
            r'<a href="../(?:api|asset-packs)\.html[^"]*">[^<]*</a>|<a href="../gallery-media/[^"]+\.html">[^<]*</a>',
            "",
            page,
        )
    (directory / f"{shape.key}.html").write_text(page)
