"""The injectable selects only measured, feature-compatible Metal variants."""

import pydoc

import pytest

from waxworks.di import WaxworksConfig, build_injector
from waxworks.rendering.metal_optimization import MetalOptimizationPolicy, MetalPlan
from waxworks.rendering.render_contract import RenderService


class ReferencePolicy(MetalOptimizationPolicy):
    def inspection(self):
        return MetalPlan(threads=16)

    def snowdrift(self, device, **settings):
        return MetalPlan()


class ReferenceConfig(WaxworksConfig):
    def get_metal_optimization_class(self):
        return ReferencePolicy


def select(policy, device="Apple M5 Max", **changes):
    settings = dict(width=1280, height=720, samples=64, plants=False)
    return policy.snowdrift(device, **(settings | changes))


def test_injected_policy_substitution_is_lazy_and_local():
    custom = build_injector(ReferenceConfig()).inject(RenderService).renderer
    normal = build_injector(WaxworksConfig()).inject(RenderService).renderer
    assert custom.optimizations.inspection().threads == 16
    assert normal.optimizations.inspection() == MetalPlan()
    assert select(custom.optimizations) == MetalPlan()
    assert select(normal.optimizations).snow_only


def test_direct_shader_inputs_and_compiled_limits():
    plan = select(MetalOptimizationPolicy())
    assert plan.pose_once
    assert plan.group_size(32, 1024) == 1024
    assert plan.group_size(32, 512) == 512
    assert plan.group_size(32, 63) == 32
    assert plan.snowdrift_defines().splitlines() == [
        "#define LANES 32",
        "#define INSTANCED 0",
        "#define TILE 1",
        "#define EARLY_AO 1",
        "#define SNOW_ONLY 1",
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"plants": True},
        {"plants": None},
        {"device": "Apple M5"},
        {"width": 640},
        {"height": 1080},
        {"samples": 32},
    ],
)
def test_unknown_or_different_features_use_general_shader(change):
    plan = select(MetalOptimizationPolicy(), **change)
    assert plan == MetalPlan()
    assert "#define SNOW_ONLY 0" in plan.snowdrift_defines()


def test_invalid_layout_fails_before_gpu_submission():
    with pytest.raises(ValueError):
        select(MetalOptimizationPolicy(), samples=0)
    for width, limit in [(16, 1024), (32, 16), (32, 0)]:
        with pytest.raises(ValueError):
            select(MetalOptimizationPolicy()).group_size(width, limit)
    with pytest.raises(ValueError):
        MetalPlan(lanes=3).snowdrift_defines()


def test_policy_record_available_offline():
    doc = pydoc.render_doc(MetalOptimizationPolicy, renderer=pydoc.plaintext)
    assert "Snowdrift v1" in doc and "live occupancy remain unmeasured" in doc
