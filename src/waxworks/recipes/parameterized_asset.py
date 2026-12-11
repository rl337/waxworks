"""Create a parameterized asset instance or a scene of them.

Catalog id: ``waxworks.parameterized_asset``. The generator asks which
construction to use, then local work compiles a game manifest. Lengths are
meters in a Z-up frame. The manifest is a construct plan plus interactions;
it does not contain mesh bytes and it does not read the Untitled archive.
"""

from __future__ import annotations

from mechaharness.graph import ExecutionGraph, GraphNode
from mechaharness.graph_templates.base import (
    GraphTemplate,
    GraphTemplateParams,
    SoftPoint,
)
from mechaharness.isolation.isolation_contract import TemplateIOContract

from waxworks.parameterized_asset_local_work import RECIPE_ID


class ParameterizedAssetTemplate(GraphTemplate):
    """Bind a catalog asset, or a scene of assets, into a game manifest.

    Example::

        waxworks assets instantiate --asset-id waxworks.desk_lamp --param lit=true
        waxworks assets instantiate --scene-id waxworks.lamp_pair
    """

    name = RECIPE_ID
    version = "1"
    category = "agentic_recipe"
    summary = (
        "Parameterize an asset or scene, choose blockout or named parts, "
        "and emit an interactive game manifest."
    )
    description = (
        "Foundry recipe for parameterized assets. Inputs name a catalog "
        "asset_id or scene_id (or an inline definition/scene object). "
        "The external_guidance soft point chooses primitive_blockout or "
        "parametric_detail. Local work compiles bounds, a construct plan, "
        "collision, and interactions. Does not touch Untitled/N14E assets."
    )
    soft_points = (
        SoftPoint(
            name="external_guidance",
            kind="guidance",
            description=(
                "How should we construct this parameterized asset "
                "(measurable blockout, or named parts)?"
            ),
            required=True,
            default={
                "choices": [
                    {
                        "id": "primitive_blockout",
                        "label": "Primitive blockout — one bounds box",
                    },
                    {
                        "id": "parametric_detail",
                        "label": "Parametric detail — named parts and materials",
                    },
                ],
                "recommendation": "primitive_blockout",
                "requested_authority": "foundry_direction",
            },
        ),
        SoftPoint(
            name="acceptance",
            kind="policy",
            description="Acceptance frozen before export (bounds, manifest, no N14E)",
            required=False,
            default={
                "must_have_bounds_m": True,
                "must_export_game_manifest": True,
                "forbid_n14e_assets": True,
            },
        ),
    )
    io_contract = TemplateIOContract(
        inputs={
            "asset_id": "string",
            "scene_id": "string",
            "parameters": "object",
            "definition": "object",
            "scene": "object",
            "brief": "string",
            "construction": "string",
        },
        outputs={"manifest": "object"},
    )

    def build(self, params: GraphTemplateParams) -> ExecutionGraph:
        """Expand the local specify, instantiate, and export graph without executing work."""
        inputs = dict(params.inputs or {})
        target = (
            inputs.get("scene_id")
            or inputs.get("asset_id")
            or "waxworks.desk_lamp"
        )
        graph = ExecutionGraph(
            goal=params.goal or f"instantiate {target}",
            template_name=self.name,
            template_version=self.version,
        )
        graph.add_node(
            GraphNode(
                id="specify",
                kind="specify_asset",
                goal="Freeze the asset or scene request and acceptance",
                payload={
                    "asset_id": inputs.get("asset_id"),
                    "scene_id": inputs.get("scene_id"),
                    "brief": inputs.get("brief", ""),
                    "soft_points": ["acceptance", "external_guidance"],
                },
            )
        )
        graph.add_node(
            GraphNode(
                id="instantiate",
                kind="instantiate_parameters",
                goal="Bind parameters and scene placements",
                depends_on=["specify"],
                payload={"soft_points": ["external_guidance"]},
            )
        )
        graph.add_node(
            GraphNode(
                id="export_game_asset",
                kind="export_game_manifest",
                goal="Emit collision, interactions, and a construct plan",
                depends_on=["instantiate"],
                payload={"soft_points": ["acceptance"]},
            )
        )
        return graph
