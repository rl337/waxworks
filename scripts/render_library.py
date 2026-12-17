"""Isolated gallery worker. Only curated production modules enter its import path."""

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image
from render_plant_gallery import Study, portrait

from waxworks.assets.container_catalog import container_shapes
from waxworks.assets.container_look import container_look
from waxworks.models.decals import label_bindings
from waxworks.models.exhibition import Exhibit, NativeView

VIEWS = (
    NativeView("studio", "Three-quarter", 22, 25),
    NativeView("above", "Overhead", 78),
)


class Library:
    def __init__(self, folder, production):
        self.folder = folder
        self.production = production
        self.records = {}
        self.studio = Study()

    def add(self, key, title, collection, *, declaration=None, requires=(), **data):
        if key in self.records:
            raise ValueError(key)
        declaration = declaration or Exhibit(
            productions=(self.production,) if self.production else (),
            packs=(self.production,)
            if self.production in ("first-light", "riverbed-resonance")
            else (),
        )
        if not declaration.gallery:
            raise ValueError(key)
        self.records[key] = dict(
            title=title,
            builds=list(
                dict.fromkeys([*declaration.builds(), "collection:" + collection])
            ),
            requires=list(requires),
            **data,
        )

    def model(
        self, key, title, collection, frames, *, motion="", alternatives=None, **data
    ):
        """Render each optional finish at the same poses and declared cameras."""
        views = getattr(data.get("declaration"), "views", ()) or VIEWS
        names = self._portraits(key, frames, views)
        finishes = {
            name: self._portraits(key + "-" + name, series, views)
            for name, series in (alternatives or {}).items()
        }
        self.add(
            key,
            title,
            collection,
            frames=names,
            motion=motion,
            finishes=finishes,
            **data,
        )

    def _portraits(self, key, frames, views):
        # Keep the camera fixed across the full motion envelope.
        focus = np.concatenate(
            [np.stack([xyz.min((0, 1)), xyz.max((0, 1))]) for xyz, _ in frames]
        ).reshape(1, -1, 3)
        names = {}
        for view in views:
            paths = []
            for i, (xyz, rgb) in enumerate(frames):
                name = f"{key}-{view.key}-{i}.jpg"
                portrait(
                    self.studio,
                    (xyz * 1000).astype("f"),
                    rgb.astype("f"),
                    focus * 1000,
                    self.folder / name,
                    view,
                )
                paths.append(name)
            names[view.label] = paths
            if len(paths) > 1:
                images = [Image.open(self.folder / p).resize((420, 420)) for p in paths]
                cycle = images + images[-2:0:-1]
                cycle[0].save(
                    self.folder / (paths[0] + ".gif"),
                    save_all=True,
                    append_images=cycle[1:],
                    duration=240,
                    loop=0,
                )
        return names

    def surfaces(self, look, prefix):
        def declare(obj):
            return replace(
                obj.__exhibit__,
                productions=(self.production,) if self.production else (),
                packs=(self.production,) if self.production else (),
            )

        for t in look.textures:
            self.add(
                prefix + t.texture_id,
                t.label,
                "textures",
                texture=t.bind(),
                declaration=declare(t),
                targets=[
                    prefix + s.material_name
                    for s in look.shaders
                    if t.__exhibit__.matches(type(s))
                ],
            )
        for s in look.shaders:
            self.add(
                prefix + s.material_name,
                s.material_name.replace("_", " ").title(),
                "materials",
                material=s.bind(),
                declaration=declare(s),
                requires=[prefix + s.texture_id],
            )

    def first(self):
        import tasklight_scene as scene

        look = scene.scene_look()
        self.surfaces(look, "first.")
        colours = {
            s.material_name: [s.bind()["base_" + c] for c in "rgb"]
            for s in look.shaders
        }
        samples = [
            scene.scene_meshes(
                drawers=(t, 0, 0, 0, 0),
                pose=scene.LampPose(shoulder_deg=-20 + 30 * t),
                cap_on_desk=False,
                cap_opening=t,
            )
            for t in np.linspace(0, 1, 5)
        ]
        for key, cls, title, motion in [
            (
                "desk",
                scene.IndustrialDesk,
                "Industrial desk",
                "Left drawer travel · 0–100%",
            ),
            ("lamp", scene.Type75Lamp, "Type 75 lamp", "Shoulder · −20° to 10°"),
            (
                "bottle",
                scene.LabelledBottle,
                "Issues · amber bottle",
                "Screw cap opening · 0–100%",
            ),
        ]:
            groups = [s[key] + (s["cord"] if key == "lamp" else []) for s in samples]
            needed = sorted({"first." + m.role for m in groups[0]})
            if key == "bottle":
                needed.append("decal." + label_bindings()[0].label.key)
            alternatives = {}
            roles = cls.__exhibit__.finish_roles
            if roles:
                slot, *replacements = roles
                for finish in replacements:
                    alternatives["first." + finish] = [
                        mesh_frame(
                            ms, lambda m: colours[finish if m.role == slot else m.role]
                        )
                        for ms in groups
                    ]
            self.model(
                "first." + key,
                title,
                "props",
                [mesh_frame(ms, lambda m: colours[m.role]) for ms in groups],
                motion=motion,
                alternatives=alternatives,
                requires=needed,
                declaration=cls.__exhibit__,
                source="tasklight_scene." + cls.__name__,
            )

    def river(self, root):
        from appearance import SceneSurfaces
        from scaffold_assembly import Scaffold, ScaffoldSpec
        from support_props import ConcreteBlock, WoodenPlank

        surfaces = SceneSurfaces()

        def prop(key, title, meshes, **data):
            for m in meshes:
                role = "river.surface." + m.role
                if role not in self.records:
                    s = surfaces.resolve(m)
                    self.add(
                        role,
                        "Riverbed · " + m.role,
                        "materials",
                        material=dict(
                            zip(("base_r", "base_g", "base_b"), s.colour),
                            metallic=s.metallic,
                            roughness=s.roughness,
                            bump=0,
                        ),
                    )
            alternatives = {}
            for slot in surfaces.__exhibit__.finish_roles:
                if not any(m.role == slot for m in meshes):
                    continue
                for finish in surfaces.__exhibit__.finish_roles:
                    if finish == slot:
                        continue
                    alternatives["river.surface." + finish] = [
                        mesh_frame(
                            meshes,
                            lambda m: (
                                surfaces.resolve(
                                    replace(m, role=finish) if m.role == slot else m
                                ).colour
                            ),
                        )
                    ]
            self.model(
                "river." + key,
                title,
                "instruments" if "parameters" in data else "supports",
                [mesh_frame(meshes, lambda m: surfaces.resolve(m).colour)],
                alternatives=alternatives,
                requires=sorted({"river.surface." + m.role for m in meshes})
                + data.pop("labels", []),
                **data,
            )

        prop(
            "block",
            "Concrete block",
            [ConcreteBlock(seed=1997).mesh("bench_block_0", (0, 0, 0), "upright")],
            source="support_props.ConcreteBlock",
        )
        prop(
            "plank",
            "Bench plank",
            [WoodenPlank().mesh("bench_plank", (0, 0, 0))],
            source="support_props.WoodenPlank",
        )
        prop(
            "scaffold",
            "Scaffold",
            Scaffold(ScaffoldSpec()).build()[0],
            source="scaffold_assembly.Scaffold",
        )
        shapes = {s.asset_id: s for s in container_shapes()}
        atlas = label_bindings()[1]
        for i, p in enumerate(
            json.loads((root / "handoff-v4/waxworks-scene.json").read_text())[
                "placements"
            ]
        ):
            key = p["placement_id"]
            shape = shapes[p["asset_id"]]
            meshes = shape.model(p["parameters"]).mesh(32)
            glass = "bottle" in shape.key
            slot = (
                i % 3
                if glass
                else {"tin_back": 3, "tin_low": 4, "tin_tick": 5, "tin_answer": 6}[key]
            )
            for m in meshes:
                if glass and m.role in ("amber", "green", "glass"):
                    m.role = ("amber", "green", "clear")[slot]
            prop(
                key,
                shape.label + " · " + key,
                meshes,
                parameters=p["parameters"],
                source=shape.asset_id,
                labels=["decal." + atlas.sheets[slot].key],
            )

    def reed(self):
        from waxworks.assets import builtin_catalog
        from waxworks.assets.asset_instance import resolve_instance
        from waxworks.environment.bumblebee import BeePose, Bumblebee
        from waxworks.environment.dry_soil import dust
        from waxworks.environment.grassland import Grassland

        bee = Bumblebee(
            resolve_instance(builtin_catalog().asset("waxworks.bumblebee"), {})
        )
        frames = []
        for t in np.linspace(0, 1, 5):
            parts = list(
                bee.mesh(BeePose(spread=0.22 + 0.76 * t, stroke=t * 0.65, gather=t))
            )
            frames.append(
                (
                    np.concatenate([p.triangles for p in parts]),
                    np.concatenate([p.colors for p in parts]),
                )
            )
        self.model(
            "bumblebee",
            "Bumblebee",
            "rigs",
            frames,
            motion="Wing spread and leg gathering · rest to flight",
            source="bumblebee.BeePose",
            declaration=bee.__exhibit__,
        )
        land = Grassland()
        stone, coat = land.landmarks()
        for key, title, xyz, colour in [
            ("stone", "Worn river stone", stone, [0.42, 0.39, 0.33]),
            ("coat", "Pimpernel seed coat", coat, [0.16, 0.064, 0.023]),
        ]:
            self.model(
                "reed." + key,
                title,
                "terrain",
                [(xyz, np.tile(colour, (len(xyz), 1)))],
                source="Grassland.landmarks",
                seed=land.seed,
            )
        self.ground(land)
        v, f = land.mesh(0, 0, 128)
        self.model(
            "reed.foothill",
            "Foothill terrain",
            "terrain",
            [(v[f], dust(*v[f].mean(1)[:, :2].T, 1 / 128).albedo)],
            source="Grassland.mesh",
            requires=["reed.dust"],
            seed=land.seed,
        )
        v[:, :2] *= 0.024
        soil = dust(*v[:, :2].T, 0.024 / 128)
        frames = []
        for w in np.linspace(0, 1, 5):
            s = soil.with_clay(w)
            v[:, 2] = s.height
            frames.append((v[f], s.albedo[f].mean(1)))
        self.model(
            "reed.soil",
            "Mineral soil",
            "terrain",
            frames,
            motion="Clay blend · loose dust to packed clay",
            source="dry_soil.dust",
            requires=["reed.dust"],
            seed=land.seed,
        )

    def ground(self, land):
        """Use the same support point and aggregate scatter as the seed macro shot."""
        from waxworks.environment.dry_soil import dust
        from waxworks.environment.seed_bed import GrainBed, grain_finish

        patch = land.crevice()
        _, seed = land.landmarks(patch)
        x, y, z = seed.reshape(-1, 3).T
        k = np.argmin(z - patch.sample(x, y)[0])
        bed = GrainBed.scatter(patch, land.seed, anchor=(x[k], y[k]))
        xyz = bed.vertices[:, bed.faces].reshape(-1, 3, 3)
        samples = np.linspace(0, 1, 5)
        frames = [
            (
                xyz,
                np.repeat(
                    grain_finish(bed.albedo, bed.damp, t), len(bed.faces), axis=0
                ),
            )
            for t in samples
        ]
        self.model(
            "reed.grains",
            "Seed bed · mineral grains",
            "terrain",
            frames,
            declaration=bed.__exhibit__,
            source="GrainBed.scatter",
            seed=land.seed,
            motion="Surface moisture · dry to damp",
            requires=["reed.aggregate"],
            parameters={"grains": len(bed.centers)},
        )
        # Compare the same pigments independently of mesh silhouette.
        palette = {}
        for i, (dry, damp) in enumerate(zip(bed.albedo, bed.damp)):
            palette.setdefault(tuple(dry), damp)
        strips = []
        for i, t in enumerate(samples):
            colours = grain_finish(
                np.array(list(palette)), np.array(list(palette.values())), t
            )
            pixels = (np.clip(colours, 0, 1) ** (1 / 2.2) * 255).astype("uint8")
            strips.append(
                Image.fromarray(pixels[None, :, :]).resize(
                    (540, 540), Image.Resampling.NEAREST
                )
            )
        paths = [f"aggregate-{i}.png" for i in range(len(strips))]
        for path, im in zip(paths, strips):
            im.save(self.folder / path)
        cycle = strips + strips[-2:0:-1]
        cycle[0].save(
            self.folder / (paths[0] + ".gif"),
            save_all=True,
            append_images=cycle[1:],
            duration=240,
            loop=0,
        )
        self.add(
            "reed.aggregate",
            "Mineral pigments",
            "materials",
            frames={"Palette": paths},
            source="seed_bed.grain_finish",
            motion="Surface moisture · dry to damp",
            note="Linear dry and damp aggregate colours displayed with gamma correction.",
        )
        pitch = 0.018 / 512
        x, y = np.meshgrid(
            (np.arange(512) - 256) * pitch, (256 - np.arange(512)) * pitch
        )
        soil = dust(x, y, pitch, land.seed)
        channels = {}
        for label, field in [
            ("Albedo", soil.albedo ** (1 / 2.2)),
            ("Height", soil.height),
            ("Roughness", soil.roughness),
        ]:
            if label == "Height":
                field = (field - field.min()) / max(float(np.ptp(field)), 1e-12)
            name = "dust-" + label + ".png"
            Image.fromarray((np.clip(field, 0, 1) * 255).astype("uint8")).save(
                self.folder / name
            )
            channels[label] = [name]
        self.add(
            "reed.dust",
            "Mineral dust · 18 mm",
            "textures",
            frames=channels,
            declaration=soil.__exhibit__,
            source="dry_soil.dust",
            seed=land.seed,
            parameters={
                "min_height_m": float(soil.height.min()),
                "max_height_m": float(soil.height.max()),
            },
            note="18 mm square. Height spans black (minimum) to white (maximum). Roughness is linear from zero to one.",
        )


def mesh_frame(meshes, colour):
    return (
        np.concatenate([np.asarray(m.vertices)[m.triangles] for m in meshes]),
        np.concatenate([np.tile(colour(m), (len(m.triangles), 1)) for m in meshes]),
    )


if __name__ == "__main__":
    folder, project, root = sys.argv[1:]
    lib = Library(Path(folder), project)
    if project == "first-light":
        lib.first()
    elif project == "riverbed-resonance":
        lib.river(Path(root))
    elif project == "reed-bed":
        lib.reed()
    else:
        lib.surfaces(container_look(), "catalog.")
    (lib.folder / "records.json").write_text(json.dumps(lib.records))
