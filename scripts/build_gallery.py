"""Generate a public catalog gallery with deterministic source-geometry thumbnails."""

import html
import json
import math
from pathlib import Path

from waxworks.assets import builtin_catalog
from waxworks.assets.compile_foundry_request import compile_foundry_request
from waxworks.mesh_preview.container_preview import write_container_preview


def thumbnail(meshes, *, checkerboard=False):
    """Project triangles onto a studio card; this is a geometry illustration, not PBR."""

    def project(v):
        x, y, z = v
        return (
            x * 0.92 - y * 0.39,
            -z * 0.94 + (x * 0.39 + y * 0.92) * 0.34,
            x * 0.39 + y * 0.92 + z * 0.2,
        )

    points = [project(v) for m in meshes for v in m["vertices"]]
    low = [min(p[i] for p in points) for i in range(2)]
    high = [max(p[i] for p in points) for i in range(2)]
    scale = min(240 / max(high[0] - low[0], 0.001), 230 / max(high[1] - low[1], 0.001))
    polygons = []
    for mesh in meshes:
        vertices = mesh["vertices"]
        for indices in mesh["triangles"]:
            a, b, c = [vertices[i] for i in indices]
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = [
                u[1] * v[2] - u[2] * v[1],
                u[2] * v[0] - u[0] * v[2],
                u[0] * v[1] - u[1] * v[0],
            ]
            shade = 0.4 + 0.6 * abs(
                sum(n[i] * [-0.3, -0.5, 0.8][i] for i in range(3))
                / (math.hypot(*n) or 1)
            )
            colour = mesh.get("colour", [0.55, 0.65, 0.7])
            fill = "#" + "".join(
                f"{min(255, int(255 * c * shade)):02x}" for c in colour
            )
            ps = [project(vertices[i]) for i in indices]
            coords = " ".join(
                f"{160 + (p[0] - (low[0] + high[0]) / 2) * scale:.2f},{145 + (p[1] - (low[1] + high[1]) / 2) * scale:.2f}"
                for p in ps
            )
            polygons.append(
                (sum(p[2] for p in ps), f'<polygon points="{coords}" fill="{fill}"/>')
            )
    background = (
        '<defs><pattern id="checkerboard" width="40" height="40" patternUnits="userSpaceOnUse">'
        '<rect width="40" height="40" fill="#d6d6d6"/>'
        '<path d="M0 0h20v20H0zM20 20h20v20H20z" fill="#eeeeee"/>'
        '</pattern></defs><rect width="320" height="300" fill="url(#checkerboard)"/>'
        if checkerboard else '<rect width="320" height="300" rx="16" fill="#17252c"/>'
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 300">' + background + '<ellipse cx="160" cy="270" rx="100" ry="12" fill="#0c151b"/>'
        + "".join(p for _, p in sorted(polygons, reverse=True))
        + "</svg>"
    )


def build_gallery(source: Path):
    """Represent every public catalog definition, explicitly labelling blockouts."""
    from scripts.gallery_builds import members
    from scripts.gallery_decals import write_decals
    from scripts.gallery_inspection import write_inspection
    from scripts.gallery_plants import plant_cards
    from waxworks.actions import AssetActions
    from waxworks.assets.container_catalog import container_shapes
    from waxworks.di import build_injector
    from waxworks.production.manager import ProductionManager

    catalog = builtin_catalog()
    target = source / "gallery-static" / "gallery-media"
    target.mkdir(parents=True)
    host = build_injector()
    entries=list(members(host.inject(ProductionManager)))
    from scripts.gallery_library import write_library

    manager=host.inject(ProductionManager)
    projects={g.split(":")[1] for _,groups,_ in entries for g in groups if g.startswith("production:")}
    manifests={name:manager.get(name)["manifest"] for name in projects}
    releases=[(m["gallery_release_order"],"production:"+name) for name,m in manifests.items() if "gallery_release_order" in m and m["status"]=="complete" and m["publication"]["reviewed"]]
    default=max(releases,default=(0,""))[1]
    statuses={"production:"+name:"status:"+m["status"] for name,m in manifests.items()}
    def status(groups):
        return next((statuses[g] for g in groups if g in statuses),"status:study")
    entries=[(key,(*groups,status(groups)),obj) for key,groups,obj in entries]
    memberships={key:html.escape(" ".join(groups)) for key,groups,_ in entries}
    options="".join(f'<option value="{html.escape(name)}">{html.escape(name.replace(":", " · "))}</option>' for name in sorted({g for _,groups,_ in entries for g in groups}|{"status:blockout","collection:stills"}))
    filters=Path(__file__).with_name("gallery_filter.html").read_text().replace("@default@",default).replace("@options@",options).replace("\n","\n   ").rstrip()
    bee = host.inject(AssetActions).export_bee(target / "bumblebee.glb", {})
    page = write_container_preview(catalog, target / "containers")
    data = json.loads((page.parent / "container_meshes.json").read_text())
    build_material_gallery(source, data["look"])
    detailed = {a["id"]: a for a in data["assets"]}
    colours = {
        s["material_name"]: [s["parameters"][f"base_{c}"] ** (1 / 2.2) for c in "rgb"]
        for s in data["look"]["shaders"]
    }
    exhibited = {shape.asset_id:shape for shape in container_shapes()
                 if getattr(shape.model_class, "__exhibit__", None) and shape.model_class.__exhibit__.gallery}
    choices = write_decals(target.parent / "decals", exhibited.values(), host.inject(ProductionManager))
    cards = []
    for asset in catalog.assets:
        key = asset.asset_id.split(".")[-1]
        manifest = compile_foundry_request(catalog, {"asset_id": asset.asset_id})
        (target / f"{key}.json").write_text(json.dumps(manifest, indent=2))
        if asset.asset_id in detailed:
            meshes = detailed[asset.asset_id]["meshes"]
            for m in meshes:
                m["colour"] = colours[m["role"]]
            status = "Detailed procedural mesh"
            viewer = page.read_text().replace("selected='all'", f"selected='{key}'")
            (target / f"{key}.html").write_text(viewer)
            link = (
                f'<a href="gallery-media/{key}.html">Interactive material preview →</a>'
            )
        else:
            meshes = []
            for part in manifest["parts"]:
                size = part["size_m"]
                center = part["center_m"]
                vertices = [
                    [center[i] + signs[i] * size[i] / 2 for i in range(3)]
                    for signs in [
                        (-1, -1, -1),
                        (1, -1, -1),
                        (1, 1, -1),
                        (-1, 1, -1),
                        (-1, -1, 1),
                        (1, -1, 1),
                        (1, 1, 1),
                        (-1, 1, 1),
                    ]
                ]
                meshes.append(
                    {
                        "vertices": vertices,
                        "triangles": [
                            (0, 2, 1),
                            (0, 3, 2),
                            (4, 5, 6),
                            (4, 6, 7),
                            (0, 1, 5),
                            (0, 5, 4),
                            (1, 2, 6),
                            (1, 6, 5),
                            (2, 3, 7),
                            (2, 7, 6),
                            (3, 0, 4),
                            (3, 4, 7),
                        ],
                    }
                )
            status = "Part-bounds blockout · detailed mesh pending"
            link = ""
        if asset.asset_id in exhibited:
            shape = exhibited[asset.asset_id]
            write_inspection(shape, target, choices[shape.key])
            link += f'<p><a href="objects/{key}.html">Parameters and studies →</a></p>'
        (target / f"{key}.svg").write_text(thumbnail(meshes))
        cards.append(
            f'<article data-builds="{memberships.get(asset.asset_id,"status:blockout")}"><img src="gallery-media/{key}.svg" alt="{html.escape(asset.label)} — {status}" loading="lazy"/><h3>{html.escape(asset.label)}</h3><p class="status">{status}</p><p>{html.escape(asset.summary)}</p>{link}<p><a href="gallery-media/{key}.json">Construction definition</a></p></article>'
        )
    style = "<style>.ww-gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:20px}.ww-gallery article{padding:14px;border:1px solid #cbd5dc;border-radius:16px;background:#f5f8fa}.ww-gallery img{width:100%;border-radius:12px}.ww-gallery h3{margin:12px 0 6px}.ww-gallery .status{font-size:12px;color:#526472}</style>"
    rst = "Object gallery\n==============\n\nBrowse the `Label and decal gallery <decals/index.html>`_ to inspect original artwork and try it on compatible objects.\n\nThe construction catalog follows the film studies. Catalog thumbnails are geometry illustrations,\nnot physically based renders. Detailed containers include interactive material\npreviews; other objects show labelled part-bounds blockouts. Private assets are\nexcluded. Original assets are CC BY 4.0; see the asset pack for attribution.\n\nRig demonstrations start on a still. Step through poses or play a loop.\n\n.. raw:: html\n\n"
    studies = [
        ("001200", "Seed coat", "Wet soil and individual grains"),
        ("002856", "Spring draba", "White petals opening amid grasses"),
        ("003480", "Bumblebee", "A worker in a California poppy"),
        ("004824", "Scarlet pimpernel", "The flower after pollination"),
        ("005088", "Seed capsule", "The lid opening above the seeds"),
    ]
    import shutil

    stills = Path("_static/productions/002-reed-bed")
    originals = Path(__file__).resolve().parents[1] / "docs/sphinx" / stills
    (source / stills).mkdir(exist_ok=True, parents=True)
    panels = []
    for frame, label, detail in studies:
        image = originals / f"{frame}.jpg"
        copy = source / stills / image.name
        if not copy.exists():
            shutil.copyfile(image, copy)
        link = ""
        if label == "Bumblebee":
            link = f'<a href="gallery-media/{bee.name}" download>Static bee GLB · {bee.stat().st_size / 2**20:.1f} MiB</a>'
        panels.append(
            f'<article data-builds="{"production:reed-bed collection:stills "+statuses["production:reed-bed"]}"><img src="_static/productions/002-reed-bed/{frame}.jpg" alt="{detail}" loading="lazy">'
            f'<h3>{label}</h3><p>{detail}</p>{link}</article>'
        )
    plants = plant_cards(target, Path(__file__).resolve().parents[1], [obj for key,_,obj in entries if key.startswith("plant.")])
    sheets="".join(f'<article data-builds="{memberships[key]}"><a href="decals/index.html#{obj.key}"><img src="decals/{obj.key}.svg" alt="{html.escape(obj.title)}"><h3>{html.escape(obj.title)}</h3></a></article>' for key,_,obj in entries if key.startswith("decal."))
    library_cards=write_library(target.parent,{k:v for k,_,v in entries})
    for name,value in statuses.items():
        prefix=f'data-builds="{name} '
        for_self=prefix+value+" "
        library_cards=library_cards.replace(prefix,for_self)
        plants=plants.replace(prefix,for_self)
    library_cards=library_cards.replace('data-builds="collection:', 'data-builds="status:study collection:')
    rst = rst.replace(".. raw:: html", """.. raw:: html

   """ + filters + """

Production objects and surfaces
-------------------------------

.. raw:: html

   """ + style + '<div class="ww-gallery">' + library_cards + "</div>" + """

Reed Bed · Plant life cycles
----------------------------

Follow a single specimen through the season. Each view uses the production
plant geometry and the native inspection renderer under fixed studio lighting.

.. raw:: html

   """ + style + '<div class="ww-gallery">' + plants + "</div>" + """

Reed Bed · Field studies
------------------------

These draft frames show the subjects in context. The static GLB is a
separate export of the default bee model. These field studies are film stills.
See :doc:`productions/002-reed-bed` for the full sequence.

.. raw:: html

   """ + style + '<div class="ww-gallery">' + "".join(panels) + "</div>" + """

Labels and decals
-----------------

.. raw:: html

   """ + style + '<div class="ww-gallery">' + sheets + "</div>" + """

Construction catalog
--------------------

.. raw:: html""")
    (source / "gallery.rst").write_text(
        rst + "   " + style + '<div class="ww-gallery">' + "".join(cards) + "</div>\n"
    )
    return {a.asset_id for a in catalog.assets}


def build_material_gallery(source: Path, look: dict):
    """Build public material cards from the same PBR data and baker as exports."""
    from importlib.resources import files

    from waxworks.asset_pack.glb_export import encode_glb
    from waxworks.asset_pack.material_bake import png_bytes, triangle_uvs
    from waxworks.mesh_preview.container_mesh import lathe

    target = source / 'gallery-static' / 'material-media'
    target.mkdir(parents=True, exist_ok=True)
    texture_by_id = {t['texture_id']: t['parameters'] for t in look['textures']}
    cards, assets = [], []
    profile = [(0, 0)] + [(.05 * math.sin(math.pi * i / 24), .05 * (1 - math.cos(math.pi * i / 24))) for i in range(1, 24)] + [(0, .1)]
    credit = {'copyright': 'Copyright (c) 2026 Richard Lee', 'creator': 'Richard Lee / Waxworks',
              'license': 'CC-BY-4.0', 'license_url': 'https://creativecommons.org/licenses/by/4.0/',
              'source': 'https://github.com/rl337/waxworks', 'changes': 'Original material demonstration sphere and baked texture.'}
    for shader in look['shaders']:
        role, parameters = shader['material_name'], shader['parameters']
        mesh = lathe(role, role, profile, 48)
        document = mesh.to_dict()
        document['uvs'] = triangle_uvs(mesh.vertices, mesh.triangles, texture_by_id[shader['texture_id']]['scale'])
        document['colour'] = [parameters[f'base_{c}'] ** (1 / 2.2) for c in 'rgb']
        assets.append({'meshes': [document]})
        (target / f'{role}.svg').write_text(thumbnail([document], checkerboard=True))
        (target / f'{role}.png').write_bytes(png_bytes(bytes(shader['baked_roughness']['pixels'])))
        (target / f'{role}.glb').write_bytes(encode_glb([mesh], [shader], credit, textures=look['textures']))
        (target / f'{role}.json').write_text(json.dumps({'shader': shader, 'texture': texture_by_id[shader['texture_id']], 'attribution': credit}, indent=2))
        cards.append(f'''<article><h3>{html.escape(role.title())}</h3><canvas width="320" height="300" aria-label="{role} material sphere" data-material="{role}"></canvas><img class="fallback" src="material-media/{role}.svg" alt="{role} geometry illustration; PBR unavailable"/><p class="render-status">Geometry illustration · enable JavaScript and WebGL for material shading</p><p>Metalness {parameters['metallic']:g} · Roughness {parameters['roughness']:g}<br>IOR {parameters['ior']:g} · Transmission {parameters['transmission']:.0%}</p><p><a href="material-media/{role}.glb">GLB sphere</a> · <a href="material-media/{role}.png">Roughness map</a> · <a href="material-media/{role}.json">Definition &amp; credit</a></p></article>''')
    payload = json.dumps({'look': look, 'assets': assets}).replace('<', '\\u003c')
    renderer = files('waxworks.mesh_preview').joinpath('material_renderer.js').read_text()
    script = '''
const swatches=JSON.parse(document.getElementById('material-data').textContent);
const renderer=createMaterialRenderer(swatches);
if(renderer){document.querySelectorAll('[data-material]').forEach((canvas,i)=>{
  const ctx=canvas.getContext('2d');
  for(let y=0;y<canvas.height;y+=20)for(let x=0;x<canvas.width;x+=20){
    ctx.fillStyle=((x/20+y/20)%2)?'#d6d6d6':'#eeeeee';ctx.fillRect(x,y,20,20);
  }
  renderer.draw(ctx,[{x:0,asset:swatches.assets[i]}],320,300,1,2200,255,-.2,.25,false,true,1,-.6);
  canvas.style.display='block';canvas.nextElementSibling.style.display='none';
  canvas.parentElement.querySelector('.render-status').textContent='WebGL material preview · baked export roughness';
});}
'''
    markup = ('<style>.ww-materials{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:20px}.ww-materials article{border:1px solid #ccd5da;border-radius:16px;padding:16px;background:#f5f8fa}.ww-materials canvas{display:none}.ww-materials canvas,.ww-materials img{width:100%;border-radius:12px}.render-status{font-size:12px;color:#526472}</style>'
              + '<div class="ww-materials">' + ''.join(cards) + '</div>'
              + '<script id="material-data" type="application/json">' + payload + '</script><script>' + renderer + script + '</script>')
    introduction = '''Materials gallery
=================

Eight reusable surfaces, shown on identical 100 mm mesh spheres under the same
preview lighting. The GLB downloads contain the same PBR values, box UVs and
embedded linear roughness maps used here. Base colour is linear RGB; roughness
uses the green texture channel, metalness uses blue. Original materials, maps
and demonstration spheres: Richard Lee / Waxworks, CC BY 4.0.

These are lightweight WebGL previews, not reference glTF renders: lighting and
tone mapping may differ in other viewers. No custom shader code is needed by
the exported materials. Glass and amber transmit light. The preview approximates this with
Fresnel-weighted, depth-sorted surface transparency; refraction, volume absorption
and intersecting transparent geometry are not simulated accurately. GLBs carry the authored
transmission using KHR_materials_transmission; unsupported viewers show opaque surfaces.
Surface detail changes roughness only; normal maps, displacement and decals are
not implemented. Box projection can show chart seams. With JavaScript or WebGL
unavailable, labelled geometry illustrations remain visible.

See :doc:`gallery` for objects and :doc:`asset-packs` for delivery and attribution.

.. raw:: html

'''
    (source / 'materials.rst').write_text(introduction + '\n'.join('   ' + line for line in markup.splitlines()) + '\n')
