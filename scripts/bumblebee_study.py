"""Disposable Metal plates and contact studies for the Reed Bed pollinator."""

from math import cos, sin
from types import SimpleNamespace

import imageio_ffmpeg as ff
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from waxworks.actions.assets import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.environment.bumblebee import BeePose, Part
from waxworks.paths import repo_root
from waxworks.production.checkpoints import atomic_json
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from waxworks.rendering.metal_motion import MetalMotionProbe


def yaw(angle):
    c, s = cos(angle), sin(angle)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def move(parts, rotation, translation):
    for p in parts:
        yield p._replace(
            triangles=p.triangles @ rotation + translation,
            normals=np.rint(p.normals @ rotation).clip(-127, 127).astype("i1"),
        )


def floor():
    a = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]])
    return Part(
        "ground",
        a[[[0, 1, 2], [0, 2, 3]]],
        np.tile([0.082, 0.14, 0.132], (2, 1)),
        np.tile([0, 0, 127], (2, 3, 1)),
        "ground",
    )


def render(gpu, parts, size, span, tilt, target, samples=24, aperture=0.00009):
    tags = {"wing": 2, "eye": 3, "pile": 4}
    bumps = {"cuticle": 0.04, "pollen": 0.29, "ground": 0.02}
    xyz = np.concatenate([p.triangles for p in parts]).astype("<f4").tobytes()
    rgb = np.concatenate([p.colors for p in parts]).astype("<f4").tobytes()
    normals = np.concatenate([p.normals for p in parts]).astype("i1").tobytes()
    records = np.repeat(
        np.array(
            [[0, 0, tags.get(p.material, 0), bumps.get(p.material, 0)] for p in parts],
            dtype="<f4",
        ),
        [len(p.triangles) for p in parts],
        axis=0,
    )
    n = len(records)
    scene = SimpleNamespace(
        vertices=xyz, order=range(n), topology=("bee", n), rest_positions=xyz
    )
    data = gpu.render_macro(
        scene,
        rgb,
        *size,
        samples=samples,
        rebuild=True,
        target_x=target[0],
        target_z=target[1],
        tilt=tilt,
        distance=span * 2.15,
        span=span,
        aperture=aperture,
        surfaces=records.tobytes(),
        normals=normals,
    )
    return Image.frombytes("RGBA", size, data).convert("RGB")


def proof(out, gpu, assets):
    """One lens across the female forms so size comparisons survive."""
    examples = (
        ("terrestris", "Buff-tailed", 16, 0.68),
        ("hypnorum", "Tree", 14, 0.24),
        ("lapidarius", "Red-tailed", 15, 0.05),
        ("hortorum", "Garden", 17, 0.42),
        ("pascuorum", "Common carder", 14, 0.64),
        ("pratorum", "Early", 12, 0.0),
        ("terrestris", "Buff-tailed", 21, 0.0),
    )
    atlas = Image.new("RGB", (1800, 1020), "#eff2e9")
    draw = ImageDraw.Draw(atlas)
    title = ImageFont.load_default(size=25)
    small = ImageFont.load_default(size=19)
    records = []
    for i, (species, label, length, load) in enumerate(examples):
        queen = i == 6
        key = "queen" if queen else species
        bee = assets.bumblebee(
            species=species,
            length_m=length * 0.001,
            seed=41 + i,
            pollen=load,
            caste="queen" if queen else "worker",
        )
        pose = BeePose(spread=0.21)
        mesh = list(bee.mesh(pose))

        def view(angle, tilt, span, size, samples=24):
            parts = list(move(mesh, yaw(angle), np.array([0.0017, 0, 0])))
            return render(
                gpu, parts + [floor()], size, span, tilt, (0, length * 0.00031), samples
            )

        if not i:
            view(-0.71, 0.53, 0.025, (1440, 960), 56).save(out / "worker.png")
            view(-1.4, 0.28, 0.022, (850, 630)).save(out / "front.png")
            view(0.24, 0.18, 0.026, (980, 600)).save(out / "profile.png")
            path = out / "turntable.partial.mp4"
            writer = ff.write_frames(str(path), (960, 640), fps=24, quality=9)
            writer.send(None)
            try:
                for angle in np.linspace(-0.71, 2 * np.pi - 0.71, 144, endpoint=False):
                    parts = list(
                        move(mesh, yaw(angle), np.array([0.0016, 0, 0]) @ yaw(angle))
                    )
                    frame = render(
                        gpu, parts + [floor()], (960, 640), 0.028, 0.39, (0, 0.005), 20
                    )
                    writer.send(frame.tobytes())
            finally:
                writer.close()
            if ff.count_frames_and_secs(str(path))[0] != 144:
                raise RuntimeError("Incomplete bee turntable")
            path.replace(out / "turntable.mp4")
        image = view(-0.18, 1.40, 0.030 if not queen else 0.037, (900, 630), 32)
        image.save(out / (key + ".png"))
        if not queen:
            x, y = i % 3 * 600, i // 3 * 510
            atlas.paste(
                image.resize((588, 412), Image.Resampling.LANCZOS), (x + 6, y + 6)
            )
            draw.text((x + 18, y + 427), label, fill="#203b36", font=title)
            draw.text(
                (x + 18, y + 462),
                f"Bombus {species}   /   {length} mm",
                fill="#44675d",
                font=small,
            )
        records.append(
            dict(
                id=key,
                parameters=bee.instance.parameters,
                pose=vars(pose),
                triangles=sum(len(p.triangles) for p in mesh),
            )
        )
        assets.export_bee(out / (key + ".glb"), bee.instance.parameters, pose=pose)
    atlas.save(out / "workers.jpg", quality=95)
    atomic_json(out / "bees.json", records)


def run(job, mode):
    out = ProductionManager(ProductionWorkspace(repo_root())).build_path(
        "reed-bed", "bumblebee-study/" + job
    )
    out.mkdir(parents=True, exist_ok=True)
    assets = build_injector(WaxworksConfig()).inject(AssetActions)
    gpu = MetalMotionProbe()
    if mode == "proof":
        proof(out, gpu, assets)
    else:
        from bee_landing import landing

        landing(out, gpu, assets, proof=mode == "contact")
