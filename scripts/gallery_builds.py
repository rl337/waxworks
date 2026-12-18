"""Select public exhibits before generating a standalone site."""

import json
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.gallery_decals import decal_builds, decal_usage
from scripts.gallery_library import include_required, library, write_library
from waxworks.actions import AssetActions
from waxworks.assets import builtin_catalog
from waxworks.assets.compile_foundry_request import compile_foundry_request
from waxworks.assets.container_catalog import container_shapes
from waxworks.di import build_injector
from waxworks.environment.plant_exhibit import meadow
from waxworks.models.decals import production_decals
from waxworks.production.manager import ProductionManager


def members(manager):
    """Yield IDs, declarations and objects only from the curated public sources."""
    for shape in container_shapes():
        declaration = getattr(shape.model_class, "__exhibit__", None)
        if declaration and declaration.gallery:
            yield shape.asset_id, declaration.builds(), shape
    for plant in meadow():
        declaration = plant.__exhibit__
        if (
            declaration.gallery
            and manager.get(declaration.productions[0])["visibility"] == "public"
        ):
            yield "plant." + plant.species, declaration.builds(), plant
    usage = decal_usage(manager)
    for decal in production_decals():
        declaration = decal.__exhibit__
        if (
            declaration.gallery
            and manager.get(decal.production)["visibility"] == "public"
        ):
            yield "decal." + decal.key, decal_builds(decal, usage.get(decal, ())), decal
    yield from library(manager)


def build_selection(root, output, build):
    from scripts.build_gallery import thumbnail
    from scripts.gallery_decals import write_decals
    from scripts.gallery_inspection import write_inspection
    from scripts.gallery_plants import plant_cards

    host = build_injector()
    manager = host.inject(ProductionManager)
    public = list(members(manager))
    selected = {key: obj for key, groups, obj in public if build in groups}
    include_required(selected, {k: v for k, _, v in public})
    if not selected:
        options = sorted({name for _, groups, _ in public for name in groups})
        raise ValueError("Unknown or empty build. Choose from " + ", ".join(options))
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise FileExistsError("Choose a fresh gallery directory")
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        site = Path(temp) / "site"
        media = site / "gallery-media"
        media.mkdir(parents=True)
        plants = [v for k, v in selected.items() if k.startswith("plant.")]
        decals = [v for k, v in selected.items() if k.startswith("decal.")]
        shapes = [s for s in container_shapes() if s.asset_id in selected]
        cards = plant_cards(media, root, plants, standalone=True) if plants else ""
        if "bumblebee" in selected:
            host.inject(AssetActions).export_bee(media / "bumblebee.glb", {})
        choices = (
            write_decals(site / "decals", shapes, manager, decals) if decals else {}
        )
        for decal in decals:
            cards += f'<article><a href="decals/index.html#{decal.key}"><img src="decals/{decal.key}.svg" alt=""><h3>{escape(decal.title)}</h3></a></article>'
        for shape in shapes:
            key = shape.key
            definition = compile_foundry_request(
                builtin_catalog(), {"asset_id": shape.asset_id}
            )
            (media / f"{key}.json").write_text(json.dumps(definition))
            (media / f"{key}.svg").write_text(
                thumbnail([m.to_dict() for m in shape.model().mesh()])
            )
            write_inspection(shape, media, choices.get(key, ()), standalone=True)
            cards += f'<article><a href="objects/{key}.html"><img src="gallery-media/{key}.svg" alt=""><h3>{escape(shape.label)}</h3></a></article>'
        cards += write_library(site, selected)
        page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Waxworks · {escape(build)}</title><style>
body{{background:#faf8f2;color:#203c36;max-width:1140px;margin:auto;padding:4vw;font:16px/1.5 system-ui}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:24px}}a{{color:#865122}}
img{{width:100%;aspect-ratio:1;object-fit:contain;border-radius:16px}}h1,h3{{font:normal 2em Georgia}}h3{{font-size:1.4em;margin:10px 0}}
</style><h1>Waxworks · {escape(build)}</h1><main>{cards}</main><p>Richard Lee · CC BY 4.0 · <a href="manifest.json">Build manifest</a></p></html>"""
        for name in ("index.html", "gallery.html"):
            (site / name).write_text(page)
        (site / "manifest.json").write_text(
            json.dumps(dict(build=build, objects=sorted(selected)), indent=2)
        )
        site.rename(output)
    return set(selected)
