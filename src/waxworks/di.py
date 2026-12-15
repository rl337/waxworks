"""Waxworks MechaHarness host Config — local execution + durable generator.

Only this module (and thin CLI entrypoints) should import pyiv /
mechaharness DI surfaces for production wiring. Domain types stay
injector-agnostic when practical.
"""

from __future__ import annotations

import os
from pathlib import Path

from mechaharness.config import Settings
from mechaharness.core.access import GraphEscalate, GraphExecute
from mechaharness.di import SettingsConfig, get_injector
from mechaharness.durable_graph_generator import (
    DurableGraphGenerator,
    FileGeneratorRunStore,
    GeneratorRunStore,
)
from mechaharness.harness.base import AbstractHarness
from mechaharness.harness.pass_through import PassThroughHarness
from pyiv import Stage
from pyiv.files import Filesystem, RealFilesystem
from pyiv.injector import Injector

from waxworks.actions import (
    AssetActions,
    FrameActions,
    GeneratorActions,
    InfoActions,
    OperatorActions,
    ProjectActions,
    RenderActions,
    SceneActions,
)
from waxworks.asset_pack.pack_builder import AssetPackBuilder
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.builtin_catalog import builtin_catalog
from waxworks.local_execution import LocalExecutionOnly
from waxworks.parameterized_asset_local_work import ParameterizedAssetLocalWork
from waxworks.paths import (
    RepoRoot,
    WorkspaceRoot,
    default_generator_store,
    default_workspace,
    repo_root,
)
from waxworks.production.handoffs import ProductionHandoffs
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from waxworks.recipes import WAXWORKS_GRAPH_TEMPLATES
from waxworks.rendering.devices import (
    Discovery,
    Execution,
    LocalExecution,
    NvidiaAdapter,
)
from waxworks.rendering.metal_optimization import MetalOptimizationPolicy
from waxworks.rendering.metal_renderer import MetalRenderer
from waxworks.rendering.nvidia import JobTransport, NvidiaExecution
from waxworks.rendering.optical_batch import OpticalExecution
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.ray_query import (
    ExactReplay,
    GeometryBuilder,
    MotionSampler,
    RayResolver,
    Traversal,
)
from waxworks.rendering.render_contract import Renderer, RenderService
from waxworks.repository_tasks import RepositoryTasks


class WaxworksConfig(SettingsConfig):
    """Bind local recipes, constructor-injected services, and operator commands.

    Subclass hooks to supply project-specific implementations. Default execution
    compiles manifests locally and never invokes an inference provider.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        workspace: Path | str | None = None,
        generator_store: Path | str | None = None,
        filesystem: Filesystem | None = None,
    ) -> None:
        self._workspace = Path(workspace) if workspace else _env_workspace()
        self._generator_store = (
            Path(generator_store) if generator_store else _env_generator_store()
        )
        self._filesystem_override = filesystem
        super().__init__(settings=settings or Settings(harness_family="pass_through"))

    def get_inference_class(self) -> type[LocalExecutionOnly]:
        """Bind local-only execution; attempts to invoke inference fail explicitly."""
        return LocalExecutionOnly

    def get_filesystem(self) -> type[Filesystem] | Filesystem:
        """Bind the supplied filesystem override or the local filesystem implementation."""
        if self._filesystem_override is not None:
            return self._filesystem_override
        return RealFilesystem

    def get_grants(self) -> list[object]:
        """Declare graph execution and caller-guidance capabilities for local recipes."""
        return [GraphExecute, GraphEscalate]

    def get_harness_class(self) -> type[AbstractHarness]:
        """Bind the pass-through harness for deterministic local recipe work."""
        return PassThroughHarness

    def get_asset_catalog(self) -> AssetCatalog:
        """Curated parameterized assets and scenes. Override to extend."""
        return builtin_catalog()

    def get_generator_local_work(self) -> type[ParameterizedAssetLocalWork]:
        """Compile ``waxworks.parameterized_asset`` runs into game manifests."""
        return ParameterizedAssetLocalWork

    def graph_template_classes(self) -> dict[str, type]:
        """Return only Waxworks recipe bindings, keyed by their stable IDs."""
        return dict(WAXWORKS_GRAPH_TEMPLATES)

    def get_generator_run_store(self) -> GeneratorRunStore:
        """Create the parent directory and bind a local file-backed durable run store."""
        path = self._generator_store
        path.parent.mkdir(parents=True, exist_ok=True)
        return FileGeneratorRunStore(path)

    def get_asset_pack_builder_class(self) -> type[AssetPackBuilder]:
        """Select the curated asset-pack builder implementation for injection."""
        return AssetPackBuilder

    def get_discovery_class(self) -> type[Discovery]:
        """Select the discovery implementation for this host."""
        return Discovery

    def get_optical_execution_class(self) -> type[OpticalExecution]:
        """Select the optical batch execution service."""
        return OpticalExecution

    def get_nvidia_adapter_class(self) -> type[NvidiaAdapter]:
        """Bind the CUDA and OptiX inspection adapter."""
        return NvidiaExecution

    def get_job_transport_class(self) -> type[JobTransport]:
        """Select the transport for explicitly requested NVIDIA jobs."""
        return JobTransport

    def get_execution_class(self) -> type[Execution]:
        """Select the execution implementation for this host."""
        return LocalExecution

    def get_motion_sampler_class(self) -> type[MotionSampler]:
        """Select the motion sampler implementation for this host."""
        return MotionSampler

    def get_geometry_builder_class(self) -> type[GeometryBuilder]:
        """Select the geometry builder implementation for this host."""
        return GeometryBuilder

    def get_traversal_class(self) -> type[Traversal]:
        """Select the traversal implementation for this host."""
        return Traversal

    def get_replay_class(self) -> type[ExactReplay]:
        """Select the replay implementation for this host."""
        return ExactReplay

    def get_render_actions_class(self) -> type[RenderActions]:
        """Select the render actions implementation for this host."""
        return RenderActions

    def get_metal_optimization_class(self) -> type[MetalOptimizationPolicy]:
        """Supply Metal plan selection for inspection and production renderers.

        Override with a MetalOptimizationPolicy subclass to run a reference
        or device experiment. Binding performs no compilation or GPU queries.
        See the policy pydoc for timings, rejected paths and parity limits.
        """
        return MetalOptimizationPolicy

    def get_renderer_class(self) -> type[Renderer]:
        """Prefer native Metal; override with PythonRenderer for explicit CPU/reference use.

        Binding is lazy: no GPU is probed until rendering. Missing Metal support
        raises RenderUnavailable; neither CPU nor WebGL is a silent fallback.
        """
        return MetalRenderer

    def get_repository_tasks_class(self) -> type[RepositoryTasks]:
        """Bind checkout task execution; override in isolated CLI tests."""
        return RepositoryTasks

    def get_production_workspace(self) -> ProductionWorkspace:
        """Select the checkout containing managed public/private production roots."""
        return ProductionWorkspace(self._workspace)

    def get_production_manager_class(self) -> type[ProductionManager]:
        """Bind production management; override for a host-specific implementation."""
        return ProductionManager

    def get_asset_actions_class(self) -> type[AssetActions]:
        """Select the shared asset application actions for CLI and acceptance hosts."""
        return AssetActions

    def get_generator_actions_class(self) -> type[GeneratorActions]:
        """Select the shared generator application actions for CLI and acceptance hosts."""
        return GeneratorActions

    def get_info_actions_class(self) -> type[InfoActions]:
        """Select the shared info application actions for CLI and acceptance hosts."""
        return InfoActions

    def get_operator_actions_class(self) -> type[OperatorActions]:
        """Select the shared operator application actions for CLI and acceptance hosts."""
        return OperatorActions

    def get_production_handoffs_class(self) -> type[ProductionHandoffs]:
        """Select the local artifact-exchange service for all project action callers."""
        return ProductionHandoffs

    def get_project_actions_class(self) -> type[ProjectActions]:
        """Select the shared project application actions for CLI and acceptance hosts."""
        return ProjectActions

    def get_scene_actions_class(self) -> type[SceneActions]:
        """Select real authored scene/optics/weather/rendering application actions."""
        return SceneActions

    def get_frame_actions_class(self) -> type[FrameActions]:
        """Select verified frame workflow actions; callers provide run identity and codec."""
        return FrameActions

    def configure(self) -> None:
        """Register inherited bindings, workspace paths, and the curated asset catalog."""
        super().configure()
        self.register_instance(RepoRoot, RepoRoot(repo_root()))
        self.register_instance(WorkspaceRoot, WorkspaceRoot(self._workspace))
        self.register_instance(AssetCatalog, self.get_asset_catalog())
        self.register(AssetPackBuilder, self.get_asset_pack_builder_class())
        self.register(MetalOptimizationPolicy, self.get_metal_optimization_class())
        self.register(Renderer, self.get_renderer_class())
        self.register(RenderService, RenderService)
        self.register(PythonRenderer, PythonRenderer)
        self.register(RayResolver, RayResolver)
        self.register(Discovery, self.get_discovery_class())
        self.register(JobTransport, self.get_job_transport_class())
        self.register(OpticalExecution, self.get_optical_execution_class())
        self.register(NvidiaAdapter, self.get_nvidia_adapter_class())
        self.register(Execution, self.get_execution_class())
        self.register(MotionSampler, self.get_motion_sampler_class())
        self.register(GeometryBuilder, self.get_geometry_builder_class())
        self.register(Traversal, self.get_traversal_class())
        self.register(ExactReplay, self.get_replay_class())
        self.register(RenderActions, self.get_render_actions_class())
        self.register(RepositoryTasks, self.get_repository_tasks_class())
        self.register_instance(ProductionWorkspace, self.get_production_workspace())
        self.register(ProductionManager, self.get_production_manager_class())
        self.register(ProductionHandoffs, self.get_production_handoffs_class())
        self.register(AssetActions, self.get_asset_actions_class())
        self.register(GeneratorActions, self.get_generator_actions_class())
        self.register(InfoActions, self.get_info_actions_class())
        self.register(OperatorActions, self.get_operator_actions_class())
        self.register(ProjectActions, self.get_project_actions_class())
        self.register(SceneActions, self.get_scene_actions_class())
        self.register(FrameActions, self.get_frame_actions_class())


def _env_workspace() -> Path:
    raw = os.environ.get("MECHA_WORKSPACE")
    return Path(raw) if raw else default_workspace()


def _env_generator_store() -> Path:
    raw = os.environ.get("MECHA_GENERATOR_STORE")
    return Path(raw) if raw else default_generator_store()


def build_injector(
    config: WaxworksConfig | None = None,
    *,
    stage: Stage = Stage.DEVELOPMENT,
) -> Injector:
    """Build a pyiv injector from :class:`WaxworksConfig`."""
    return get_injector(config or WaxworksConfig(), stage=stage)


def build_generator(config: WaxworksConfig | None = None) -> DurableGraphGenerator:
    """Inject a :class:`DurableGraphGenerator` for local CLI execution."""
    return build_injector(config).inject(DurableGraphGenerator)


__all__ = [
    "RepoRoot",
    "WaxworksConfig",
    "WorkspaceRoot",
    "build_generator",
    "build_injector",
]
