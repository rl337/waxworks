"""Fresh native control-mesh loop study; no actor or lesson meshes are imported.

Run to write polygon JSON, delivered GLBs, matched CPU renders and an original
control-edge SVG under build/examples/loop-cut. This demonstrates a supported
closed quad strip, not an anatomical reconstruction or finished head.
"""

import json
import math
from dataclasses import replace
from pathlib import Path

from waxworks.actions import AssetActions
from waxworks.asset_pack.glb_export import encode_glb
from waxworks.assets.meta_object import Shader, camera_parameters, shader_parameters
from waxworks.di import build_injector
from waxworks.mesh import LoopCutBudget, VertexBox, VertexSet
from waxworks.models import Cylinder
from waxworks.rendering.material_study import ReferenceConfig, study_request
from waxworks.rendering.render_contract import RenderRequest, RenderService


def build_study(actions):
    """Return fresh original/cut/shaped polygon meshes and a reproducible seed."""
    source = Cylinder(0.075, 0.18).control_mesh(12)
    source = source.with_vertex_set("original").with_vertex_set(
        "bottom", VertexBox((-0.1, -0.1, -0.09), (0.1, 0.1, -0.09))
    )
    lower = next(
        i
        for i, p in enumerate(source.vertices)
        if p[0] > 0 and p[1] == 0 and p[2] == -0.09
    )
    upper = next(
        i
        for i, p in enumerate(source.vertices)
        if p[:2] == source.vertices[lower][:2] and p[2] == 0.09
    )
    inserted = actions.loop_cut_mesh(
        source,
        (lower, upper),
        vertex_set_name="jaw_loop",
        budget=LoopCutBudget(max_seconds=5),
    )
    shaped = inserted.scaled((0.8, 0.8, 1), vertices=VertexSet("jaw_loop")).scaled(
        (0.55, 0.55, 1), vertices=VertexSet("bottom")
    )
    return source, inserted, shaped, (lower, upper)


def control_diagram(states):
    """Project authoritative polygon cycles; delivery diagonals are never drawn."""
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="430" viewBox="0 0 1080 430">',
        '<rect width="1080" height="430" fill="#f6f8fa"/>',
        '<text x="30" y="32" font-family="sans-serif" font-size="19">Original control faces · orange marks the explicitly named new loop</text>',
    ]
    angle, elev = math.radians(30), math.radians(18)
    for column, (label, mesh) in enumerate(states):

        def project(p):
            x, y, z = p
            u = math.cos(angle) * x + math.sin(angle) * y
            depth = -math.sin(angle) * x + math.cos(angle) * y
            return (
                180 + column * 360 + 1100 * u,
                220 - 1100 * (z * math.cos(elev) - depth * math.sin(elev)),
            )

        svg.append(
            f'<text x="{column * 360 + 55}" y="65" font-family="sans-serif" font-size="17">{label}</text>'
        )
        edges = sorted(
            {
                tuple(sorted((a, b)))
                for f in mesh.faces
                for a, b in zip(f, f[1:] + f[:1], strict=True)
            }
        )
        ring = (
            set(mesh.vertex_set("jaw_loop").indices)
            if "jaw_loop" in mesh.vertex_set_names()
            else set()
        )
        for a, b in edges:
            p, q = project(mesh.vertices[a]), project(mesh.vertices[b])
            color, width = (
                ("#d66a00", 2.6) if a in ring and b in ring else ("#65717b", 0.8)
            )
            svg.append(
                f'<line x1="{p[0]:.3f}" y1="{p[1]:.3f}" x2="{q[0]:.3f}" y2="{q[1]:.3f}" stroke="{color}" stroke-width="{width}"/>'
            )
        for i in ring:
            x, y = project(mesh.vertices[i])
            svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="2.5" fill="#d66a00"/>')
        svg.append(
            f'<text x="{column * 360 + 55}" y="373" font-family="sans-serif" font-size="14">{len(mesh.vertices)} vertices · {len(mesh.faces)} polygon faces</text>'
        )
    svg.append(
        '<text x="30" y="412" font-family="sans-serif" font-size="13">Fresh 12-sided cylinder. Existing sets retain old IDs; new points join only the requested loop set. Original Waxworks diagram.</text></svg>'
    )
    return "\n".join(svg) + "\n"


def main(output=Path("build/examples/loop-cut")):
    host = build_injector(ReferenceConfig())
    source, inserted, shaped, seed = build_study(host.inject(AssetActions))
    states = [("before", source), ("inserted", inserted), ("shaped", shaped)]
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    shader = Shader(
        "waxworks.shader.primitive",
        "primitive",
        "Primitive clay",
        "Original loop study.",
        parameters=shader_parameters(color=(0.25, 0.39, 0.42), roughness=0.7),
    )
    look = replace(study_request().look, shaders=(shader,))
    views = []
    for version, mesh in states:
        (out / f"{version}.json").write_text(
            json.dumps(mesh.to_dict(), indent=2) + "\n"
        )
        delivered = mesh.triangulated()
        (out / f"{version}.glb").write_bytes(
            encode_glb(
                [delivered],
                [shader.to_dict()],
                dict(
                    copyright="Original geometry Richard Lee, CC BY4.0",
                    scope="Closed quad-strip native loop-cut study",
                ),
            )
        )
        for label, degrees in [("front", 0), ("oblique", 35), ("side", 90)]:
            angle = math.radians(degrees)
            camera = replace(
                look.camera,
                parameters=camera_parameters(
                    lens_mm=50,
                    location=(0.6 * math.sin(angle), -0.6 * math.cos(angle), 0.045),
                    target=(0, 0, 0),
                ),
            )
            result = host.inject(RenderService).render(
                RenderRequest(
                    (delivered,), replace(look, camera=camera), 512, 512, max_seconds=30
                )
            )
            (out / f"{version}-{label}.png").write_bytes(result.png_bytes())
            views.append(
                dict(
                    state=version,
                    view=label,
                    backend=result.backend,
                    timings=result.timings,
                )
            )
    (out / "control-edges.svg").write_text(control_diagram(states))
    assert inserted.vertices[: len(source.vertices)] == source.vertices
    assert inserted.vertex_set("original") == source.vertex_set("original")
    (out / "review.json").write_text(
        json.dumps(
            dict(
                scope="Original closed-strip study; no anatomy/production acceptance",
                reference="WRREF0039",
                seed_edge=seed,
                source_vertices=len(source.vertices),
                new_loop_vertices=inserted.vertex_set("jaw_loop").indices,
                old_ids_preserved=True,
                old_sets_preserved=True,
                automatic_inheritance=False,
                views=views,
                visual_accepted=False,
            ),
            indent=2,
        )
        + "\n"
    )
    print(out.resolve())
    return out


if __name__ == "__main__":
    main()
