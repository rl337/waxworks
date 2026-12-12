"""One physical parameter schema shared by catalog and model constructors."""

from waxworks.assets.parameter_spec import ParameterSpec

CONTAINER_CONSTRAINTS = ("diameter_m - wall_m * 20", "height_m - wall_m * 20")


def dimension_specs(
    diameter_m: float, height_m: float, wall_m: float
) -> tuple[ParameterSpec, ...]:
    """Describe dimensions and supported bounds in metres."""
    return tuple(
        ParameterSpec(
            name,
            "number",
            name.replace("_", " "),
            value,
            minimum=low,
            maximum=high,
            unit="m",
        )
        for name, value, low, high in [
            ("diameter_m", diameter_m, 0.02, 0.2),
            ("height_m", height_m, 0.03, 0.6),
            ("wall_m", wall_m, 0.00005, 0.005),
        ]
    )
