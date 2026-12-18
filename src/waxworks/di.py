"""Waxworks MechaHarness host Config — local execution + durable generator.

Only this module (and thin CLI entrypoints) should import pyiv /
mechaharness DI surfaces for production wiring. Domain types stay
injector-agnostic when practical.
"""

from __future__ import annotations

import hashlib
import importlib.util
import inspect
import os
import sys
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Protocol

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
from waxworks.actions.projects import ProjectInjectionStatus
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
from waxworks.rendering.backends import (
    BackendChain,
    BackendFactory,
    InspectionDefaults,
    LocalExecution,
)
from waxworks.rendering.coverage import CudaCoverage
from waxworks.rendering.cuda_session import CudaSession
from waxworks.rendering.devices import (
    Backend,
    Discovery,
    Execution,
    NvidiaAdapter,
)
from waxworks.rendering.hardware import OpenGLPolicy, WebGLPolicy
from waxworks.rendering.metal_optimization import MetalOptimizationPolicy
from waxworks.rendering.metal_renderer import MetalRenderer
from waxworks.rendering.nvidia import JobTransport, NvidiaExecution
from waxworks.rendering.nvidia_optimization import (
    CudaPolicy,
    NvidiaPolicies,
    OptixPolicy,
)
from waxworks.rendering.opengl_renderer import OpenGLRenderer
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
from waxworks.rendering.resident import ResidentGeometry
from waxworks.rendering.temporal import TemporalCompiler
from waxworks.repository_tasks import RepositoryTasks


class _InjectedBackends(BackendFactory):
    def __init__(self, injector: Injector):
        self.injector = injector

    def create(self, handler):
        return self.injector.inject(handler)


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

    def get_backend_chain_class(self) -> type[BackendChain]:
        """Provide ordered hardware handlers independently of runtime discovery."""
        return BackendChain

    def get_cuda_policy_class(self) -> type[CudaPolicy]:
        """Select the portable kernel launch policy."""
        return CudaPolicy

    def get_optix_policy_class(self) -> type[OptixPolicy]:
        """Select acceleration structure preferences."""
        return OptixPolicy

    def get_opengl_policy_class(self) -> type[OpenGLPolicy]:
        """Select desktop GL strip scheduling."""
        return OpenGLPolicy

    def get_webgl_policy_class(self) -> type[WebGLPolicy]:
        """Select the browser mesh upload strategy."""
        return WebGLPolicy

    def get_discovery_class(self) -> type[Discovery]:
        """Select the discovery implementation for this host."""
        return Discovery

    def get_optical_execution_class(self) -> type[OpticalExecution]:
        """Select the optical batch execution service."""
        return OpticalExecution

    def get_nvidia_adapter_class(self) -> type[NvidiaAdapter]:
        """Bind the CUDA and OptiX inspection adapter."""
        return NvidiaExecution

    def get_cuda_session_class(self) -> type[CudaSession]:
        """Choose grouping for bounded batches of production shutter samples."""
        return CudaSession

    def get_temporal_compiler_class(self) -> type[TemporalCompiler]:
        """Select the local temporal surface compiler."""
        return TemporalCompiler

    def get_resident_geometry_class(self) -> type[ResidentGeometry]:
        """Select the opt-in device geometry trial."""
        return ResidentGeometry

    def get_cuda_coverage_class(self) -> type[CudaCoverage]:
        """Choose the experimental projected triangle coverage worker."""
        return CudaCoverage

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

    def get_project_configs_class(self) -> type[ProjectConfigs]:
        """Choose the project config resolver for the current workspace."""
        return ProjectConfigs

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
        renderer = self.get_renderer_class()
        self.register(Renderer, renderer)
        # Bind project subclasses at their family boundary without creating a GPU.
        defaults = InspectionDefaults()
        for base, apis in (
            (MetalRenderer, defaults.apis),
            (PythonRenderer, (Backend.CPU,)),
            (OpenGLRenderer, (Backend.OPENGL,)),
        ):
            selected = issubclass(renderer, base)
            self.register(base, renderer if selected else base)
            if selected:
                defaults = InspectionDefaults(apis)
        self.register_instance(InspectionDefaults, defaults)
        self.register(RenderService, RenderService)
        self.register(RayResolver, RayResolver)
        self.register(BackendFactory, _InjectedBackends)
        self.register(BackendChain, self.get_backend_chain_class())
        self.register(CudaPolicy, self.get_cuda_policy_class())
        self.register(OptixPolicy, self.get_optix_policy_class())
        self.register(OpenGLPolicy, self.get_opengl_policy_class())
        self.register(WebGLPolicy, self.get_webgl_policy_class())
        self.register(NvidiaPolicies, NvidiaPolicies)
        self.register(Discovery, self.get_discovery_class())
        self.register(JobTransport, self.get_job_transport_class())
        self.register(TemporalCompiler, self.get_temporal_compiler_class())
        self.register(ResidentGeometry, self.get_resident_geometry_class())
        self.register(CudaCoverage, self.get_cuda_coverage_class())
        self.register(CudaSession, self.get_cuda_session_class())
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
        self.register(ProjectConfigs, self.get_project_configs_class())
        self.register(ProjectInjectionStatus, self.get_project_configs_class())
        self.register(ProductionHandoffs, self.get_production_handoffs_class())
        self.register(AssetActions, self.get_asset_actions_class())
        self.register(GeneratorActions, self.get_generator_actions_class())
        self.register(InfoActions, self.get_info_actions_class())
        self.register(OperatorActions, self.get_operator_actions_class())
        self.register(ProjectActions, self.get_project_actions_class())
        self.register(SceneActions, self.get_scene_actions_class())
        self.register(FrameActions, self.get_frame_actions_class())


class PreviewCancellation(Protocol):
    """Cooperative cancellation shared by local and remote workers."""

    def is_set(self) -> bool:
        """Return true when foreground work or a change of selection interrupts a batch."""
        ...


class IdlePreview(Protocol):
    """Optional batch interface for a production with preview support."""

    def next_height(self) -> int | None:
        """Return 480 or 1080 for the next gap, or None when complete."""
        ...

    def render_batch(self, priority: PreviewCancellation) -> None:
        """Render one bounded batch and publish only while the source is current."""
        ...


class TimelineRenderer(ABC):
    """Project-specific production entry point for the local frame watcher.

    Keep GPU construction in the worker. The injected object owns the film's
    timing bounds and production invocation. A still project can bind the
    normal Renderer without advertising a timeline.
    """

    project_id: str

    def __init__(self, manager: ProductionManager):
        self.manager = manager

    @property
    def frame_count(self) -> int:
        """Read the authored duration and frame rate. Reject fractional frame extents."""
        from fractions import Fraction

        data = self.manager.get(self.project_id)["manifest"]
        if data["kind"] == "still":
            return 1
        if "duration_seconds" not in data or "frame_rate" not in data:
            raise ValueError("Timeline needs duration_seconds and frame_rate")
        count = Fraction(str(data["duration_seconds"])) * Fraction(str(data["frame_rate"]))
        if count.denominator != 1:
            raise ValueError("Timeline must contain a whole number of frames")
        return int(count)

    def idle_preview(self) -> IdlePreview | None:
        """Return an optional local preview adapter for a trusted active timeline.

        next_height() reports 480, 1080 or None when complete. render_batch(stop)
        renders one bounded batch, polling stop.is_set() before publishing.
        """
        return None

    @abstractmethod
    def command(self) -> tuple[Path, list[str]]:
        """Return the production worker and invariant settings for this scene."""

    def render(self, job: str, frames: list[int], *, benchmark: bool = False):
        """Launch the same worker with the same settings in both schedules.

        Keep mode out of command() so project bindings cannot substitute a
        cheaper scene, camera or shader for timings. Preserve absolute indices
        and isolate measured outputs from delivery and resume checkpoints.
        """
        count = self.frame_count
        if not frames or len(set(frames)) != len(frames) or any(
            type(f) is not int or not 0 <= f < count for f in frames
        ):
            raise ValueError(f"Expected distinct frames in 0..{count - 1}")
        folder = "benchmarks" if benchmark else "renders"
        output = self.manager.build_path(self.project_id, f"{folder}/{job}")
        script, settings = self.command()
        return script, [
            *settings, "--output", str(output), *(["--benchmark"] if benchmark else []),
            "--selected-frames", *map(str, frames),
        ]


class ProjectConfig(WaxworksConfig, ABC):
    """One project's pyiv configuration, exported as ProjectConfig in project_config.py.

    The manifest owns identity and location. The module owns bindings. Inherit
    the host services, override get_renderer_class and optionally supply a
    TimelineRenderer for films. Override configure for additional dependencies,
    calling super first. Constructors must accept workspace as a keyword.

    Resolve through ProjectConfigs so two projects can select different
    implementations in one process. Inject ProjectConfig to receive the same
    instance that configured the active graph. No device is required to load it.
    """

    @abstractmethod
    def get_renderer_class(self) -> type[Renderer]:
        """Choose the implementation injected into RenderService."""

    def get_timeline_renderer_class(self) -> type[TimelineRenderer] | None:
        """Return the production timeline adapter when the project has one."""
        return None

    def configure(self) -> None:
        """Bind the selected config and optional timeline in this graph only."""
        super().configure()
        self.register_instance(ProjectConfig, self)
        timeline = self.get_timeline_renderer_class()
        if timeline is not None:
            if not isinstance(timeline, type) or not issubclass(timeline, TimelineRenderer) or inspect.isabstract(timeline):
                raise TypeError("Expected a concrete TimelineRenderer")
            self.register(TimelineRenderer, timeline)


class ProjectConfigs(ProjectInjectionStatus):
    """Discover manifests without running code, then load one trusted local module.

    Each collection package is keyed by its absolute path so identical public and
    private folder names and non-identifier names work with relative imports.
    Reuse Python's module cache for stable class identity. Restart a long-lived
    client after editing package code. A fresh injector owns each render job.
    Only load trusted project checkouts. Importing a config executes Python.
    """

    def __init__(self, manager: ProductionManager):
        self.manager = manager

    def discover(self) -> list[str]:
        """List registered IDs with a config module, without importing it."""
        return sorted(
            row["id"] for row in self.manager.discover()
            if row["state"] == "registered" and (Path(row["path"]) / "project_config.py").is_file()
        )

    def load(self, ident: str) -> ProjectConfig:
        """Validate identity and resolve an exported concrete config by manifest ID."""
        entry = self.manager.source(ident, "project_config.py")
        root = entry.parent.parent
        package = "_waxworks_projects_" + hashlib.sha256(str(root).encode()).hexdigest()
        with _project_lock:
            parent = _load_module(package, root / "__init__.py")
            key = ident.replace("-", "_")
            module = _load_module(package + "." + key, entry)
            setattr(parent, key, module)
        cls = getattr(module, "ProjectConfig", None)
        if not isinstance(cls, type) or not issubclass(cls, ProjectConfig) or inspect.isabstract(cls):
            raise TypeError(f"{ident} must export a concrete ProjectConfig")
        config = cls(workspace=self.manager.workspace.root)
        renderer = config.get_renderer_class()
        if not isinstance(renderer, type) or not issubclass(renderer, Renderer) or inspect.isabstract(renderer):
            raise TypeError(f"{ident} must declare a concrete Renderer")
        return config

    def status(self, ident: str) -> dict:
        """Check real pyiv resolution without allocating a device or rendering.

        Loading a module or finding a manifest cannot show that configure()
        registered the project. Resolve the interface and verify that pyiv
        returns the same instance. Keep exceptions local to this project so
        one incomplete checkout does not hide other projects.
        """
        try:
            config = self.load(ident)
            graph = build_injector(config)
            if graph.inject(ProjectConfig) is not config:
                raise ValueError("ProjectConfig binding does not match the selected config")
            timeline = config.get_timeline_renderer_class()
            return {
                "injectable": True,
                "renderer": config.get_renderer_class().__name__,
                "timeline_renderer": timeline.__name__ if timeline else None,
                "preview_capable": bool(timeline and timeline.idle_preview is not TimelineRenderer.idle_preview),
            }
        except (Exception, SystemExit) as exc:
            return {"injectable": False, "injection_error": f"{type(exc).__name__}: {exc}"}

    def injector(self, ident: str) -> Injector:
        """Build an independent pyiv graph with the project's renderer bindings."""
        return build_injector(self.load(ident))


_project_lock = threading.RLock()


def _load_module(name, path):
    """Use ordinary relative imports without emitting bytecode into source inventories."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular project module at {path}")
    if name in sys.modules:
        module = sys.modules[name]
        if module.__file__ != str(path):
            raise ImportError(f"Conflicting project module {name}")
        return module
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None:
        raise ImportError(str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        exec(compile(path.read_bytes(), str(path), "exec", dont_inherit=True), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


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
    "ProjectConfig",
    "ProjectConfigs",
    "TimelineRenderer",
    "RepoRoot",
    "WaxworksConfig",
    "WorkspaceRoot",
    "build_generator",
    "build_injector",
]
