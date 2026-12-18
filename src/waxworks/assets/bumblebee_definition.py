"""Foundry blockout and detailed Bombus mesh share the same parameters."""

from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.parameter_spec import ParameterSpec
from waxworks.assets.part_spec import PartSpec

SPECIES = ("terrestris", "lapidarius", "hypnorum", "hortorum", "pratorum", "pascuorum")


def bumblebee_definition():
    """Female social bumblebee. Length excludes appendages and pile."""
    return AssetDefinition(
        "waxworks.bumblebee",
        "Bumblebee",
        "Jointed female Bombus with a seeded coat.",
        (
            ParameterSpec(
                "species",
                "choice",
                "Colour pattern and facial proportions.",
                "terrestris",
                choices=SPECIES,
            ),
            ParameterSpec(
                "caste",
                "choice",
                "Female caste. Set measured length separately.",
                "worker",
                choices=("worker", "queen"),
            ),
            ParameterSpec(
                "length_m",
                "number",
                "Body length without hairs.",
                0.016,
                0.009,
                0.026,
                "m",
            ),
            ParameterSpec(
                "girth", "number", "Body breadth relative to length.", 1.0, 0.83, 1.17
            ),
            ParameterSpec(
                "face", "number", "Relative facial elongation.", 1.0, 0.9, 1.16
            ),
            ParameterSpec(
                "wing_scale", "number", "Wing span multiplier.", 1.0, 0.8, 1.2
            ),
            ParameterSpec("vein_radius", "number", "Wing vein radius multiplier.", 1.0, 0.6, 1.4),
            *(ParameterSpec(region + "_pile", "number", region.title() + " hair length ratio.", 1.0, 0.6, 1.4)
              for region in ("head", "thorax", "abdomen", "leg")),
            ParameterSpec("pollen_balance", "number", "Signed allocation between baskets.", 0.0, -1.0, 1.0),
            ParameterSpec("pollen_moisture", "number", "Relative wetting of packed pollen.", 0.45, 0.0, 1.0),
            ParameterSpec("pollen_packing", "number", "Relative compression of the load.", 0.55, 0.0, 1.0),
            ParameterSpec("pile", "number", "Hair length multiplier.", 1.0, 0.35, 1.5),
            ParameterSpec(
                "density",
                "number",
                "Strand count multiplier. Zero exposes the cuticle.",
                1.0,
                0.0,
                2.0,
            ),
            ParameterSpec(
                "pollen",
                "number",
                "Fill of paired hind tibial baskets.",
                0.35,
                0.0,
                1.0,
            ),
            ParameterSpec(
                "pollen_scale",
                "number",
                "Linear size of the pollen loads.",
                1.0,
                0.0,
                1.5,
            ),
            ParameterSpec(
                "seed", "integer", "Stable individual variation.", 37, 0, 2147483647
            ),
        ),
        tuple(
            PartSpec(
                name,
                "uv_sphere",
                f"length_m*{length}/16",
                f"length_m*girth*{breadth}/16",
                f"length_m*{height}/16",
                "length_m*" + str(z) + "/16",
                "cuticle",
                center_x=f"length_m*({x})/16",
            )
            for name, length, breadth, height, x, z in (
                ("head", 3.35, 4.14, 4.1, 3.9, 4.6),
                ("thorax", 6.35, 6.2, 6.25, 0, 5.25),
                ("abdomen", 9.0, 6.36, 6.05, -5.85, 4.97),
            )
        ),
    )
