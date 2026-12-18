"""Generate static plant inspectors and cache the bounded native render batch."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from html import escape
from importlib.metadata import version
from pathlib import Path

from waxworks.environment.plant_exhibit import meadow
from waxworks.models.exhibition import controls
from waxworks.production.project import ProductionWorkspace


def _portraits(root, plants):
    selection = sorted(plant.species for plant in plants)
    folder = ProductionWorkspace(root).output_path("reed-bed") / "gallery"
    expected = {"spans.json"} | {
        f"{plant.species}-{day}-{view.key}.jpg"
        for plant in plants
        for day in controls(plant.__exhibit__.study)[0]["samples"]
        for view in plant.cameras(day)
    }

    return cached_batch(root, folder, "render_plant_gallery.py", selection, expected)


def cached_batch(root, folder, script, selection, expected, project=None):
    """Check every generated file before reusing an isolated studio batch."""
    folder.mkdir(parents=True, exist_ok=True)
    worker = root / "scripts" / script
    digest = hashlib.sha256(json.dumps(selection).encode())
    for directory in (
        root / "scripts",
        root / "src/waxworks/environment",
        root / "src/waxworks/models",
    ):
        for path in sorted(directory.glob("*")):
            if path.suffix in (".py", ".c", ".h"):
                digest.update(path.name.encode())
                digest.update(path.read_bytes())
    if project:
        for directory in (
            project,
            project / "aging",
            root / "src/waxworks/assets",
            root / "src/waxworks/models/containers",
            root / "src/waxworks/mesh_preview",
        ):
            for path in sorted(directory.glob("*.py")):
                digest.update(path.name.encode())
                digest.update(path.read_bytes())
        if "riverbed-resonance" in selection:
            digest.update((project / "handoff-v4/waxworks-scene.json").read_bytes())
    digest.update(
        str(
            (
                platform.machine(),
                sys.platform,
                sys.version,
                version("numpy"),
                version("opencv-python-headless"),
                version("pillow"),
            )
        ).encode()
    )
    cache = folder / digest.hexdigest()

    def valid():
        try:
            files = json.loads((cache / "checksums.json").read_text())
            return (
                isinstance(files, dict)
                and expected <= set(files)
                and all(Path(name).name == name for name in files)
                and all(
                    hashlib.sha256((cache / name).read_bytes()).hexdigest() == checksum
                    for name, checksum in files.items()
                )
            )
        except (OSError, ValueError):
            return False

    if not valid():
        with tempfile.TemporaryDirectory(dir=folder) as work:
            env = dict(
                os.environ,
                PYTHONPATH=os.pathsep.join(
                    map(str, (root / "src", root, *((project,) if project else ())))
                ),
            )
            subprocess.run(
                [sys.executable, str(worker), work, *selection],
                env=env,
                check=True,
                timeout=180,
            )
            if not expected <= {path.name for path in Path(work).iterdir()}:
                raise ValueError("Studio worker returned an incomplete gallery")
            cache.mkdir(exist_ok=True)
            hashes = {}
            for path in Path(work).iterdir():
                hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
                path.replace(cache / path.name)
            marker = Path(work) / "checksums.json"
            marker.write_text(json.dumps(hashes, sort_keys=True))
            marker.replace(cache / marker.name)
    return cache


def plant_cards(target, root, plants=None, standalone=False):
    plants = meadow() if plants is None else plants
    folder = target.parent / "plants"
    folder.mkdir(exist_ok=True)
    if not plants:
        return ""
    cache = _portraits(root, plants)
    spans = json.loads((cache / "spans.json").read_text())
    template = Path(__file__).with_name("plant_inspection.html").read_text()
    cards = []
    for plant in plants:
        (axis,) = controls(plant.__exhibit__.study)
        key = plant.species
        stages = []
        for day in axis["samples"]:
            stage = {"day": day}
            for camera in plant.cameras(day):
                view = camera.key
                stem = f"{key}-{day}-{view}"
                filename = stem + ".jpg"
                shutil.copyfile(cache / filename, folder / filename)
                stage[view] = {"image": filename, "span_mm": spans[stem]}
            stages.append(stage)
        declaration = plant.__exhibit__
        views = [
            v
            for v in declaration.presentation()["views"]
            if any(v["key"] in stage for stage in stages)
        ]
        primary = views[0]["key"]
        data = dict(
            views=views,
            builds=declaration.builds(),
            production=declaration.productions[0],
            species=key,
            latin=plant.latin,
            seed=plant.seed,
            control=axis,
            stages=stages,
            renderer="Reed Bed native inspection",
            license="CC-BY-4.0",
            creator="Richard Lee",
        )
        (folder / f"{key}.json").write_text(json.dumps(data, indent=2) + "\n")
        start = axis["samples"].index(axis["default"])
        first = stages[start][primary]
        thumbs = "".join(
            f'<a href="{s[primary]["image"]}" data-step="{i}"><img src="{s[primary]["image"]}" alt="Day {s["day"]}"><span>{s["day"]}</span></a>'
            for i, s in enumerate(stages)
        )
        nav = "".join(
            f'<a href="{p.species}.html">{p.title}</a>' for p in plants if p != plant
        )
        values = dict(
            name=plant.title,
            latin=plant.latin,
            key=key,
            initial=first["image"],
            span=first["span_mm"],
            day=axis["default"],
            seed=plant.seed,
            steps=thumbs,
            start=start,
            end=len(stages) - 1,
            other=nav,
            data=json.dumps(data),
            buttons="".join(
                f'<button data-view="{v["key"]}">{escape(v["label"])}</button>'
                for v in views
            ),
            production=""
            if standalone
            else '<a href="../productions/002-reed-bed.html">Reed Bed</a>',
            credit=""
            if standalone
            else '<a href="../asset-packs.html">Attribution</a>',
        )
        page = template
        for token, value in values.items():
            page = page.replace("@" + token + "@", str(value))
        (folder / f"{key}.html").write_text(page)
        cover = next((s for s in stages if s["day"] == plant.cover_day), stages[start])
        photo = next(
            cover[v["key"]]["image"]
            for v in sorted(views, key=lambda v: not v["organ"])
            if v["key"] in cover
        )
        cards.append(
            f'<article data-builds="{escape(" ".join(declaration.builds()))}"><a href="plants/{key}.html"><img src="plants/{photo}" alt="{plant.title}"><h3>{plant.title}</h3></a><i>{plant.latin}</i><p><a href="plants/{key}.html">Explore {len(stages)} ages →</a></p></article>'
        )
    return "".join(cards)
