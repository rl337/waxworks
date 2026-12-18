"""Build production inspectors and direct relationships from isolated studio records."""

import json
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from shutil import copyfile

from scripts.gallery_plants import cached_batch
from waxworks.asset_pack.material_bake import roughness_pixels
from waxworks.production.project import ProductionWorkspace


@dataclass
class Record:
    data: dict
    cache: Path


def library(manager):
    """Resolve only public reviewed sources. Never import a production in the host."""
    root = Path(__file__).resolve().parents[1]
    for production in ("first-light", "riverbed-resonance", "reed-bed", ""):
        project = None
        if production:
            info = manager.get(production)
            if (
                info["visibility"] != "public"
                or not info["manifest"]["publication"]["reviewed"]
            ):
                continue
            project = manager.source(production)
            if production == "riverbed-resonance":
                manager.source(production, "handoff-v4/waxworks-scene.json")
        folder = (
            ProductionWorkspace(root).output_path(production, "gallery-library")
            if production
            else root / "build/gallery-library"
        )
        cache = cached_batch(
            root,
            folder,
            "render_library.py",
            [production, str(project or "")],
            {"records.json"},
            project,
        )
        for key, data in json.loads((cache / "records.json").read_text()).items():
            if not re.fullmatch(r"[a-z0-9_.-]+", key):
                raise ValueError(key)
            yield key, tuple(data["builds"]), Record(data, cache)


def include_required(selected, public):
    """Include required records once. Optional compatible alternatives stay outside."""
    pending = list(selected)
    while pending:
        obj = selected[pending.pop()]
        if isinstance(obj, Record):
            for key in obj.data["requires"]:
                if key not in selected:
                    selected[key] = public[key]
                    pending.append(key)


def swatch(folder, key, material, texture):
    """A CPU sphere with baked roughness on a neutral background, no optical effects."""
    import numpy as np
    from PIL import Image

    y, x = np.mgrid[-1.12:1.12:256j, -1.12:1.12:256j]
    z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    base = np.array([material["base_" + c] for c in "rgb"])
    r = material["roughness"]
    if texture:
        tile = np.frombuffer(roughness_pixels(material, texture), dtype="u1").reshape(
            64, 64, 3
        )[:, :, 1]
        scale = texture["scale"] * 0.4
        r = r * tile[(y * scale).astype(int) % 64, (x * scale).astype(int) % 64] / 255
    light = np.maximum(0, 0.78 * z - 0.45 * x - 0.43 * y)
    shine = np.maximum(0, 0.94 * z - 0.25 * x - 0.23 * y) ** (4 + 90 * (1 - r))
    rgb = (0.15 + 0.75 * light[:, :, None]) * base + shine[:, :, None] * (
        0.45 + 0.35 * material["metallic"]
    )
    rgb[z == 0] = [0.02, 0.04, 0.033]
    name = key + ".png"
    Image.fromarray((255 * np.clip(rgb, 0, 1) ** (1 / 2.2)).astype("uint8")).save(
        folder / name
    )
    return name


def write_library(site, selected):
    folder = site / "library"
    folder.mkdir(exist_ok=True)
    records = {k: v.data for k, v in selected.items() if isinstance(v, Record)}
    users = {k: [] for k in selected}
    compatible = {k: [] for k in selected}
    for key, d in records.items():
        for child in d["requires"]:
            users[child].append(key)
        for child in (*d.get("targets", []), *d.get("finishes", {})):
            if child in selected:
                compatible[key].append(child)
                compatible[child].append(key)

    def links(keys):
        out = []
        for key in keys:
            if key in records:
                href = key + ".html"
                title = records[key]["title"]
            else:
                href = "../decals/index.html#" + selected[key].key
                title = selected[key].title
            out.append(f'<a href="{href}">{escape(title)}</a>')
        return " · ".join(out) or "None"

    cards = []
    template = Path(__file__).with_name("library_inspection.html").read_text()
    # Keep finished props ahead of their individual surface swatches.
    ordered = sorted(
        records.items(),
        key=lambda pair: any(
            tag in pair[1]["builds"]
            for tag in ("collection:materials", "collection:textures")
        ),
    )
    for key, d in ordered:
        title = escape(d["title"])
        frames = d.get("frames", {})
        finishes = {k: v for k, v in d.get("finishes", {}).items() if k in records}
        if frames:
            for paths in (
                paths
                for series in (frames, *finishes.values())
                for paths in series.values()
            ):
                for name in paths + ([paths[0] + ".gif"] if len(paths) > 1 else []):
                    copyfile(selected[key].cache / name, folder / name)
        else:
            neutral = dict(
                base_r=0.48,
                base_g=0.43,
                base_b=0.36,
                roughness=0.58,
                bump=0.9,
                metallic=0,
            )
            mat = d.get("material", neutral)
            textures = (
                list(
                    dict.fromkeys(
                        t
                        for t in d["requires"] + compatible[key]
                        if "texture" in records[t]
                    )
                )
                if "material" in d
                else [key]
            )
            frames = {
                records[t]["title"]: [
                    swatch(folder, key + "-" + t, mat, records[t]["texture"])
                ]
                for t in textures
            }
            frames["Smooth reference"] = [swatch(folder, key, mat, None)]
            if "texture" in d:
                for m in compatible[key]:
                    frames[records[m]["title"]] = [
                        swatch(
                            folder, m + "-" + key, records[m]["material"], d["texture"]
                        )
                    ]
        name = next(iter(frames.values()))[0]
        builds = escape(" ".join(d["builds"]))
        context = next(
            (
                b.split(":")[1].replace("-", " ").title()
                for b in d["builds"]
                if b.startswith("production:")
            ),
            "Container studies",
        )
        collection = next(
            tag.split(":")[1]
            for tag in reversed(d["builds"])
            if tag.startswith("collection:")
        )
        caption = escape(context + " · " + collection.title())
        cards.append(
            f'<article data-builds="{builds}"><a href="library/{key}.html"><img loading="lazy" src="library/{name}" alt="{title}"><h3>{title}</h3></a><small>{caption}</small></article>'
        )
        note = (
            "Studio geometry · approximate colour, without optical effects or printed artwork."
            if "frames" in d
            else "Shaded swatch · approximate colour and roughness. No transmission or refraction."
        )
        extra = ""
        source = d.get("source", "")
        if source in selected and source.startswith("waxworks."):
            shape = selected[source]
            label = next(
                (
                    i[6:]
                    for i in d["requires"]
                    if i.startswith("decal.")
                    and selected[i].__exhibit__.matches(shape.model_class)
                ),
                "",
            )
            extra += f'<p><a href="../objects/{shape.key}.html?decal={label}">Explore the base model</a></p>'
        if key == "bumblebee":
            extra += (
                '<p><a href="../gallery-media/bumblebee.glb">Static bee GLB</a></p>'
            )
        for dep in d["requires"]:
            if dep.startswith("decal."):
                extra += f'<a href="../decals/index.html#{dep[6:]}"><img class="sheet" src="../decals/{dep[6:]}.svg" alt="Bound artwork"></a>'
        meta = dict(
            d,
            finishes=finishes,
            asset_id=key,
            used_by=users[key],
            compatible=compatible[key],
            creator="Richard Lee",
            license="CC-BY-4.0",
        )
        (folder / (key + ".json")).write_text(json.dumps(meta, indent=2))
        details = d.get("parameters", d.get("material", d.get("texture", {})))
        props = " · ".join(
            f"{k.replace('_', ' ')} {v:g}"
            for k, v in details.items()
            if isinstance(v, (float, int))
        )
        values = dict(
            key=key,
            title=title,
            context=caption,
            photo=name,
            note=escape(d.get("note", note)),
            variants=json.dumps(finishes).replace("<", "\u003c"),
            choices="".join(
                f'<option value="{k}">{escape(records[k]["title"])}</option>'
                for k in finishes
            ),
            extra=extra,
            params=escape(props),
            motion=escape(d.get("motion", "")),
            options="".join(f"<option>{escape(v)}</option>" for v in frames),
            frames=json.dumps(frames).replace("<", "\\u003c"),
            requires=links(d["requires"]),
            users=links(users[key]),
            compatible=links(compatible[key]),
            axis="Channel"
            if key == "reed.dust"
            else "View"
            if "frames" in d
            else "Surface study",
        )
        page = template
        for field, value in values.items():
            page = page.replace("@" + field + "@", value)
        (folder / (key + ".html")).write_text(page)
    decals = site / "decals/index.html"
    if decals.exists():
        page = decals.read_text()
        for key, parents in users.items():
            if key.startswith("decal.") and parents:
                marker = f'<article id="{key[6:]}">'
                page = page.replace(
                    marker,
                    marker
                    + "<details><summary>Used by · "
                    + str(len(parents))
                    + "</summary>"
                    + links(parents).replace('href="', 'href="../library/')
                    + "</details>",
                )
        decals.write_text(page)
    return "".join(cards)
