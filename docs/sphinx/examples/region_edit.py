"""Original cylinder taper, using native explicit vertex-region transforms.

Run to write matched before/after CPU views, JSON and GLBs under
build/examples/region-edit. No character mesh, tutorial media or rig is read.
This demonstrates selection and surface inspection, not anatomical acceptance.
"""

import json
import math
from dataclasses import replace
from pathlib import Path

from waxworks.actions import AssetActions
from waxworks.asset_pack.glb_export import encode_glb
from waxworks.assets.meta_object import Shader, camera_parameters, shader_parameters
from waxworks.di import build_injector
from waxworks.mesh import VertexBox, VertexSet
from waxworks.models import Cylinder
from waxworks.rendering.material_study import ReferenceConfig, study_request
from waxworks.rendering.render_contract import RenderRequest, RenderService


def build_study(actions):
    """Return independent before/after meshes and immutable bottom-ring IDs."""
    (before,) = actions.mesh(Cylinder(0.075, 0.18), segments=24)
    bottom = before.selected_vertices(VertexBox((-0.1, -0.1, -0.09), (0.1, 0.1, -0.09)))
    before = before.with_vertex_set("bottom", bottom)
    after = before.scaled(
        (0.55, 0.7, 1),
        vertices=VertexSet("bottom"),
        pivot_m=(0, 0, -0.09),
        vertex_set_name="edited",
    )
    return before, after, bottom


def main(output=Path("build/examples/region-edit")):
    host = build_injector(ReferenceConfig())
    before, after, bottom = build_study(host.inject(AssetActions))
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    shader = Shader(
        "waxworks.shader.primitive",
        "primitive",
        "Primitive clay",
        "Original regional-edit demonstration.",
        parameters=shader_parameters(color=(0.25, 0.39, 0.42), roughness=0.7),
    )
    look = replace(study_request().look, shaders=(shader,))
    results = []
    for version, mesh in [("before", before), ("after", after)]:
        (out / f"{version}.json").write_text(
            json.dumps(mesh.to_dict(), indent=2) + "\n"
        )
        (out / f"{version}.glb").write_bytes(
            encode_glb(
                [mesh],
                [shader.to_dict()],
                dict(
                    copyright="Original geometry Richard Lee, CC BY 4.0",
                    scope="Cylinder taper, no anatomical or rigging acceptance",
                ),
            )
        )
        for label, angle in [("front", 0), ("oblique", 35), ("side", 90)]:
            angle = math.radians(angle)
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
                    (mesh,), replace(look, camera=camera), 512, 512, max_seconds=30
                )
            )
            (out / f"{version}-{label}.png").write_bytes(result.png_bytes())
            results.append(
                dict(
                    version=version,
                    view=label,
                    backend=result.backend,
                    timings=result.timings,
                )
            )
    unchanged = [i for i in range(len(before.vertices)) if i not in bottom.indices]
    assert all(before.vertices[i] == after.vertices[i] for i in unchanged)
    assert before.triangles == after.triangles
    (out / "review.json").write_text(
        json.dumps(
            dict(
                scope="Original cylinder taper; topology preserved; not a head or character",
                segments=24,
                selected_vertices=list(bottom.indices),
                unselected_exact=True,
                topology_unchanged=True,
                named_sets_preserved=after.vertex_set("bottom")
                == before.vertex_set("bottom"),
                captured_edit_matches=after.vertex_set("edited")
                == before.vertex_set("bottom"),
                visual_accepted=False,
                views=results,
            ),
            indent=2,
        )
        + "\n"
    )
    print(out.resolve())
    return out


if __name__ == "__main__":
    main()
