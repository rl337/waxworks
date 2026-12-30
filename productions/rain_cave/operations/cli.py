"""Local production CLI using the project's pyiv command/config conventions.

Commands are explicitly registered. Each watcher job starts a fresh process, so
adding commands here does not require a watcher restart. No shell strings or
arbitrary script paths are accepted from queued requests.
"""
from __future__ import annotations
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse
import os
from pathlib import Path
import re
import sys
from pyiv.command import CLICommand, CommandRunner
from waxworks.di import ProjectConfig, ProjectConfigs, TimelineRenderer, WaxworksConfig, build_injector

ROOT=repo_root()
PRODUCTION=ProductionManager(ProductionWorkspace(ROOT)).source('riverbed-resonance')
QUALITY={'normal':128,'high':256}

def job_id(value):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',value):raise argparse.ArgumentTypeError('Invalid job ID')
    return value

class LocalProcess:
    """Replace this job with a fixed production script, retaining its process group."""
    def execute(self,script: Path,arguments: list[str]):
        script=script.resolve()
        if script not in (ROOT/"scripts/reed_draft.py",ROOT/"scripts/reed_idle.py",ROOT/"scripts/reed_timeline.py", ROOT/"scripts/moving_ray_study.py", ROOT/"local-assets/productions/remnant/editions/film-v002/blocking_preview.py", ROOT/"local-assets/productions/remnant/editions/film-v003/blocking_preview.py", ROOT/"local-assets/productions/remnant/editions/film-v004/blocking_preview.py") and script != ROOT/"local-assets/productions/snowdrift/source/benchmark/trial.py" and not any(script.is_relative_to(ProductionManager(ProductionWorkspace(ROOT)).source(ident)) for ident in ('riverbed-resonance','first-light')) or script.suffix!='.py':raise ValueError('Invalid production script')
        os.chdir(ROOT)
        os.execv(sys.executable,[sys.executable,str(script),*arguments])

class TimelineProjects:
    """Select a project's injected timeline without a per-film command table."""

    def __init__(self, configs: ProjectConfigs):
        self.configs = configs

    def invocation(self, project, job, frames, *, benchmark=False):
        graph = self.configs.injector(project)
        if graph.inject(ProjectConfig).get_timeline_renderer_class() is None:
            raise ValueError(f'{project} has no timeline renderer')
        renderer = graph.inject(TimelineRenderer)
        if renderer.project_id != project:
            raise ValueError("Timeline identity differs from the selected project")
        return renderer.render(job, frames, benchmark=benchmark)


class ProductionConfig(WaxworksConfig):
    def get_timeline_projects_class(self):return TimelineProjects
    def get_local_process_class(self):return LocalProcess
    def configure(self):
        super().configure()
        self.register(LocalProcess,self.get_local_process_class())
        self.register(TimelineProjects,self.get_timeline_projects_class())

class ProductionCommand(CLICommand):
    @classmethod
    def add_args(cls,parser):parser.add_argument('--job-id',type=job_id,default='manual')
    def run(self):
        script,arguments=self.invocation()
        self.injector.inject(LocalProcess).execute(PRODUCTION/script,arguments)

class TimelineRender(ProductionCommand):
    """Resolve project IDs to trusted production entry points, never user scripts."""

    @classmethod
    def get_name(cls):return 'timeline-render'
    @classmethod
    def get_description(cls):return 'Render absolute production frames in the supplied order'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('--benchmark',action='store_true')
        parser.add_argument('--project',required=True,help='Registered production ID')
        parser.add_argument('--frames',required=True,nargs='+',
                            help='Absolute frame indices separated by spaces or commas')

    def invocation(self):
        frames = [int(f) for group in self.args.frames for f in group.split(',')]
        return self.injector.inject(TimelineProjects).invocation(
            self.args.project, self.args.job_id, frames, benchmark=self.args.benchmark)


class IdlePreview(ProductionCommand):
    @classmethod
    def get_name(cls):return 'idle-preview'
    @classmethod
    def get_description(cls):return 'Preview active production timelines'
    def invocation(self):
        return ROOT/'scripts/reed_idle.py',['work']


class ReedDraft(ProductionCommand):
    @classmethod
    def get_name(cls):return 'reed-draft'
    @classmethod
    def get_description(cls):return 'Render the authored Reed Bed 4K draft'
    @classmethod
    def add_args(cls,parser):
        ProductionCommand.add_args(parser)
        parser.add_argument('--mode',choices=('idle-preview','spark-preview','resolution-study','sky','film','proof','cycle','motion','trial','spark','spark-segment','spark-resident','hybrid','growth-mac','growth-spark','profile-mac','profile-spark','profile-native','temporal-metal','temporal-cuda','temporal-cpu'),required=True)
        parser.add_argument('--height',type=int,choices=(480,1080,2160))
        parser.add_argument('--seconds',type=int,nargs='+',choices=range(228),metavar='SECOND')
        parser.add_argument('--reference')
        parser.add_argument('--shutter-workers',type=int,choices=(4,8))
        parser.add_argument('--passes',nargs='+',choices=('grass','terrain','shadow','post','gpu','clock','compare','parallel'))
    def invocation(self):
        args=['--mode',self.args.mode]
        if getattr(self.args, 'height', None):
            if self.args.mode != 'spark-preview':raise ValueError('Height requires spark-preview')
            args.extend(['--height',str(self.args.height)])
        if self.args.shutter_workers:
            if self.args.mode != 'spark':raise ValueError('Only Spark frame trials accept a worker override')
            args.extend(['--shutter-workers',str(self.args.shutter_workers)])
        if self.args.passes:
            if not self.args.mode.startswith('growth-'):raise ValueError('Select growth mode')
            args.extend(['--passes',*self.args.passes])
        if self.args.reference:
            if self.args.mode not in ('spark','hybrid'):raise ValueError('Reference requires spark or hybrid mode')
            args.extend(['--reference',self.args.reference])
        if self.args.seconds:
            if self.args.mode not in ('spark-preview','motion','trial','spark','spark-segment','spark-resident','hybrid','growth-mac','growth-spark','profile-mac','profile-spark','profile-native','temporal-metal','temporal-cuda','temporal-cpu'):raise ValueError('This mode does not accept seconds')
            args.extend(['--seconds',*map(str,self.args.seconds)])
        return ROOT/'scripts/reed_draft.py',args

class ReedVolume(TimelineRender):
    """Bounded CUDA comparison using the private project's configured target."""
    @classmethod
    def get_name(cls):return 'reed-volume'
    @classmethod
    def get_description(cls):return 'Inspect selected Reed Bed storm frames on the configured CUDA worker'
    @classmethod
    def add_args(cls,parser):
        ProductionCommand.add_args(parser)
        parser.add_argument('--frames',required=True,nargs='+',type=int)
        parser.add_argument('--air-study',action='store_true')
        parser.add_argument('--mist',action='store_true')
        parser.add_argument('--morning',action='store_true')
        parser.add_argument('--samples',type=int,choices=(144,432,864),default=144)
    def invocation(self):
        frames=self.args.frames
        if len(frames)>12 or any(f<0 or f>=(912 if self.args.mist or self.args.morning else 696) for f in frames):raise ValueError('Choose up to twelve opening frames')
        script,args=self.injector.inject(TimelineProjects).invocation('reed-bed',self.args.job_id,frames)
        return script,['--cuda','--samples',str(self.args.samples),*(['--air-study'] if self.args.air_study else []),*(['--mist'] if self.args.mist else []),*(['--morning'] if self.args.morning else []),*args]

class TimelineBenchmark(TimelineRender):
    """Compatibility spelling for existing watcher jobs."""
    @classmethod
    def get_name(cls):return 'timeline-benchmark'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.set_defaults(benchmark=True)


class SnowBenchmark(ProductionCommand):
    @classmethod
    def get_name(cls):return 'snow-benchmark'
    @classmethod
    def get_description(cls):return 'Compare Metal variants on the Snowdrift v1 vortex'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        group = parser.add_mutually_exclusive_group()
        parser.add_argument("--frames", nargs="+", type=int, help="Absolute Snowdrift frames in render order (0..215)")
        for option, description in (
            ("--pose-serial", "Time the injected plan with serial CPU geometry"),
            ("--pose-ahead", "Prepare one future pose while rendering the current frame"),
            ("--optimized", "Check the injected renderer against the original expanded reference"),
            ("--wide", "Test 8, 16 and 32 sample lanes"),
            ("--shadow-audit", "Check rejected sunlight rays against actual traversal"),
            ("--pressure-large", "Test 256 through 1024 threads against a single SIMD group"),
            ("--pressure-groups", "Sweep actual threadgroup sizes on expanded crystals"),
            ("--pressure-split", "Separate snow specialisation and deferred normals"),
            ("--pressure-expanded", "Verify specialisation against the expanded reference"),
            ("--pressure-retest", "Compare specialised direct, grid and packed traversal"),
            ("--pressure", "Profile Snowdrift shader resource pressure"),
            ("--pressure-grid", "Profile resource pressure with sunlight rejection"),
            ("--pressure-queue", "Profile resource pressure with compacted rays"),
            ("--compact-layout", "Compare per-pixel haze queue layouts"),
            ("--compact", "Pack haze rays across five steps per pixel"),
            ("--expanded-compact", "Verify haze queues with expanded crystal geometry"),
            ("--shadow-mask", "Compare precomputed shadow reach masks"),
            ("--shadow-grid", "Compare conservative sunlight grids on instances"),
            ("--expanded-grid", "Compare conservative sunlight grids on expanded crystals"),
            ("--expanded-shader", "Verify sample lanes against expanded crystal geometry"),
            ("--instances", "Compare crystal geometry strategies"),
            ("--shadow-cost", "Isolate volume and surface shadow costs"),
            ("--shader-cost", "Measure Snowdrift effects with diagnostic omissions"),
            ("--shader", "Test full-quality Snowdrift shading"),
            ("--tlas", "Compare periodic and per-frame instance tree builds"),
        ):
            group.add_argument(option, dest="suite", action="store_const", const=option, help=description)

    def invocation(self):
        args = [self.args.job_id]
        if self.args.suite:
            args.append(self.args.suite)
        if self.args.frames:
            args.extend(["--frames", *map(str, self.args.frames)])
        return ROOT/'local-assets/productions/snowdrift/source/benchmark/trial.py', args
class MovingRays(ProductionCommand):
    @classmethod
    def get_name(cls):return 'moving-rays'
    @classmethod
    def get_description(cls):return 'Verify Metal ray refits against animated CPU geometry'
    def invocation(self):return ROOT/'scripts/moving_ray_study.py',['--metal-job',self.args.job_id]

class Germination(ProductionCommand):
    @classmethod
    def get_name(cls):return 'germination'
    @classmethod
    def get_description(cls):return 'Render scarlet pimpernel from swelling through the first true leaves'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('--proof',action='store_true')
    def invocation(self):return ROOT/'scripts/moving_ray_study.py',['--germination','proof' if self.args.proof else 'take','--metal-job',self.args.job_id]

class VegetativeGrowth(Germination):
    @classmethod
    def get_name(cls):return 'vegetative-growth'
    @classmethod
    def get_description(cls):return 'Render branching scarlet pimpernel through closed flower buds'
    def invocation(self):return ROOT/'scripts/moving_ray_study.py',['--vegetative-growth','proof' if self.args.proof else 'take','--metal-job',self.args.job_id]

class BumblebeeStudy(ProductionCommand):
    @classmethod
    def get_name(cls):return 'bumblebee-study'
    @classmethod
    def get_description(cls):return 'Compare Bombus colour patterns and flower loads'
    @classmethod
    def add_args(cls,parser):
        ProductionCommand.add_args(parser)
        parser.add_argument('--mode',choices=('proof','contact','landing','arch','arch-frames'),default='proof')
    def invocation(self):
        return ROOT/'scripts/moving_ray_study.py',['--bumblebee-study',self.args.mode,'--metal-job',self.args.job_id]

class FruitStudy(Germination):
    @classmethod
    def get_name(cls):return 'fruit-study'
    @classmethod
    def get_description(cls):return 'Render pimpernel seed release and a four-species patch'
    @classmethod
    def add_args(cls,parser):
        ProductionCommand.add_args(parser)
        modes=parser.add_mutually_exclusive_group()
        modes.add_argument('--proof',action='store_true')
        modes.add_argument('--patch-only',action='store_true')
        modes.add_argument('--emergence',action='store_true')
    def invocation(self):
        mode='emergence' if self.args.emergence else 'patch' if self.args.patch_only else 'proof' if self.args.proof else 'take'
        return ROOT/'scripts/moving_ray_study.py',['--fruit-study',mode,'--metal-job',self.args.job_id]

class SoilComparison(ProductionCommand):
    @classmethod
    def get_name(cls):return 'soil-comparison'
    @classmethod
    def get_description(cls):return 'Compare three 3D soil treatments with a fixed camera'
    def invocation(self):return ROOT/'scripts/moving_ray_study.py',['--compare-soil','--metal-job',self.args.job_id]

class SoilMacro(ProductionCommand):
    @classmethod
    def get_name(cls):return 'soil-macro'
    @classmethod
    def get_description(cls):return 'Render a native perspective soil emergence study'
    def invocation(self):return ROOT/'scripts/moving_ray_study.py',['--macro','--metal-job',self.args.job_id]

class MovingMesh(ProductionCommand):
    @classmethod
    def get_name(cls):return 'moving-mesh'
    @classmethod
    def get_description(cls):return 'Render checkpointed Metal cutaway frames and encode the full sequence'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('--resume-id',type=job_id)
        parser.add_argument('--limit',type=int)
    def invocation(self):
        args=['--deliver','--metal-job',self.args.job_id]
        if self.args.resume_id:args.extend(['--resume-id',self.args.resume_id])
        if self.args.limit is not None:args.extend(['--limit',str(self.args.limit)])
        return ROOT/'scripts/moving_ray_study.py',args

class Preflight(ProductionCommand):
    @classmethod
    def get_name(cls):return 'preflight'
    @classmethod
    def get_description(cls):return 'Verify native Metal device access'
    def invocation(self):return 'native/metal_preflight.py',['--report',str(ROOT/'build/ci/metal/results'/f'{self.args.job_id}-preflight.json')]

class Diagnose(ProductionCommand):
    @classmethod
    def get_name(cls):return 'diagnose'
    @classmethod
    def get_description(cls):return 'Run geometry and shader diagnostics'
    def invocation(self):return 'native/diagnose.py',[]

class References(ProductionCommand):
    @classmethod
    def get_name(cls):return 'references'
    @classmethod
    def get_description(cls):return 'Render five optical reference views'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser);parser.add_argument('--quality',choices=QUALITY,default='normal')
    def invocation(self):return 'native/render.py',['--references','--samples',str(QUALITY[self.args.quality]),'--output',str(ROOT/'build/renders'/f'references-{self.args.quality}-{self.args.job_id}')]

class QualityReferences(References):
    @classmethod
    def get_name(cls):return 'references-quality'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser);parser.set_defaults(quality='high')

class Film(References):
    @classmethod
    def get_name(cls):return 'render-film'
    @classmethod
    def get_description(cls):return 'Render the full film with soundtrack; Normal=128, High=256'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser);parser.add_argument('--render-id',type=job_id,help='Reuse an existing render ID to resume matching checkpoints')
    def invocation(self):return 'native/render.py',['--frames','5184','--samples',str(QUALITY[self.args.quality]),'--output',str(ROOT/'build/renders'/f'rain-cave-{self.args.quality}-{self.args.render_id or self.args.job_id}')]

class Benchmark(ProductionCommand):
    @classmethod
    def get_name(cls):return 'benchmark'
    @classmethod
    def get_description(cls):return 'Run isolated comparisons against saved production frames'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('--variant',choices=['hardware-rays','samples-128','adaptive-2px','surface-cache'])
        parser.add_argument('--frames',type=int,choices=range(1,86),default=85)
    def invocation(self):
        args=['--frames',str(self.args.frames)]
        if self.args.variant:args+=['--variant',self.args.variant]
        return 'native_experiments/run_suite.py',args

class ScriptCommand(ProductionCommand):
    """Compatibility adapter for an existing fixed script; forward flags after --."""
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('arguments',nargs=argparse.REMAINDER,help='Existing script arguments after --')
    def invocation(self):
        args=self.args.arguments
        return self.script,args[1:] if args[:1]==['--'] else args

class AgingStudy(ScriptCommand):
    script='aging/study.py'
    @classmethod
    def get_name(cls):return 'aging-study'
    @classmethod
    def get_description(cls):return 'Run aging-study; legacy options follow --'

class AgingComponents(ScriptCommand):
    script='aging/render_components.py'
    @classmethod
    def get_name(cls):return 'aging-components'
    @classmethod
    def get_description(cls):return 'Run aging-components; legacy options follow --'

class ExportServer(ScriptCommand):
    script='export_server.py'
    @classmethod
    def get_name(cls):return 'export-server'
    @classmethod
    def get_description(cls):return 'Run export-server; legacy options follow --'

class DebrisBuild(ScriptCommand):
    script='debris_particles.py'
    @classmethod
    def get_name(cls):return 'build-debris'
    @classmethod
    def get_description(cls):return 'Run build-debris; legacy options follow --'

class CameraOptics(ScriptCommand):
    script='camera_optics.py'
    @classmethod
    def get_name(cls):return 'camera-optics'
    @classmethod
    def get_description(cls):return 'Run camera-optics; legacy options follow --'

class GlassStudy(ScriptCommand):
    script='glass_study.py'
    @classmethod
    def get_name(cls):return 'glass-study'
    @classmethod
    def get_description(cls):return 'Run glass-study; legacy options follow --'

class LabelAtlas(ScriptCommand):
    script='build_label_atlas.py'
    @classmethod
    def get_name(cls):return 'build-label-atlas'
    @classmethod
    def get_description(cls):return 'Run build-label-atlas; legacy options follow --'

class PrepareScene(ScriptCommand):
    script='native/scene_package.py'
    @classmethod
    def get_name(cls):return 'prepare-scene'
    @classmethod
    def get_description(cls):return 'Run prepare-scene; legacy options follow --'

class BuildShader(ScriptCommand):
    script='native/build_shader.py'
    @classmethod
    def get_name(cls):return 'build-shader'
    @classmethod
    def get_description(cls):return 'Run build-shader; legacy options follow --'

class RenderFrames(ScriptCommand):
    script='native/render.py'
    @classmethod
    def get_name(cls):return 'render-frames'
    @classmethod
    def get_description(cls):return 'Run render-frames; legacy options follow --'

class AdaptiveStudy(ScriptCommand):
    script='native_optimization/study.py'
    @classmethod
    def get_name(cls):return 'adaptive-study'
    @classmethod
    def get_description(cls):return 'Run adaptive-study; legacy options follow --'

class ExperimentStudy(ScriptCommand):
    script='native_experiments/study.py'
    @classmethod
    def get_name(cls):return 'experiment-study'
    @classmethod
    def get_description(cls):return 'Run experiment-study; legacy options follow --'

class RayAudit(ScriptCommand):
    script='native_experiments/ray_geometry_audit.py'
    @classmethod
    def get_name(cls):return 'audit-rays'
    @classmethod
    def get_description(cls):return 'Run audit-rays; legacy options follow --'

class CheckPort(ScriptCommand):
    script='native/check_port.py'
    @classmethod
    def get_name(cls):return 'check-port'
    @classmethod
    def get_description(cls):return 'Run check-port; legacy options follow --'

class TasklightBuild(ScriptCommand):
    script=ProductionManager(ProductionWorkspace(repo_root())).source('first-light','build_scene.py')
    @classmethod
    def get_name(cls):return 'build-tasklight'
    @classmethod
    def get_description(cls):return 'Run build-tasklight; legacy options follow --'

class Watch(ScriptCommand):
    script='operations/watcher.py'
    @classmethod
    def get_name(cls):return 'watch'
    @classmethod
    def get_description(cls):return 'Run watch; legacy options follow --'

class PipelineBenchmark(ProductionCommand):
    @classmethod
    def get_name(cls):return 'pipeline-benchmark'
    @classmethod
    def get_description(cls):return 'Compare GPU work reuse, draw lists, ray acceleration and sampling budgets'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('--frames',type=int,choices=range(1,86),default=1)
        parser.add_argument('--variant',choices=['buffer-ring','draw-lists','selective-rays','gpu-convergence','gpu-debris','separate-budgets','combined-normal','combined-adaptive'])
    def invocation(self):
        args=['--frames',str(self.args.frames)]
        if self.args.variant:args+=['--variant',self.args.variant]
        return 'native_pipeline/run_suite.py',args

class OvernightRender(ProductionCommand):
    @classmethod
    def get_name(cls):return 'render-overnight'
    @classmethod
    def get_description(cls):return 'Validate optimized Normal optics, render the full film, and mux the soundtrack'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.add_argument('--resume-id',type=job_id)
        parser.add_argument('--sequence-frames',type=int,default=5184)
        parser.add_argument('--deadline-seconds',type=int,default=21600)
    def invocation(self):
        arguments=['--job-id',self.args.job_id,'--sequence-frames',str(self.args.sequence_frames),'--deadline-seconds',str(self.args.deadline_seconds)]
        if self.args.resume_id:arguments+=['--resume-id',self.args.resume_id]
        return 'native_pipeline/overnight.py',arguments

class ReliabilityStudy(ProductionCommand):
    @classmethod
    def get_name(cls):return 'reliability-study'
    @classmethod
    def get_description(cls):return 'Measure representative Metal passes and verify matching-quality images'
    def invocation(self):return 'native_pipeline/reliability_study.py',['--job-id',self.args.job_id]


class RecoveryStudy(ProductionCommand):
    @classmethod
    def get_name(cls):return 'recovery-study'
    @classmethod
    def get_description(cls):return 'Verify real Metal interruption, resume and short film delivery'
    def invocation(self):return 'native_pipeline/recovery_study.py',['--job-id',self.args.job_id]


class HipReferenceCohort(ProductionCommand):
    """Fixed reference selection, with no caller-supplied paths."""
    @classmethod
    def get_name(cls):return 'hip-reference-cohort'
    @classmethod
    def get_description(cls):return 'Fetch bounded Remnant pelvic CT labels'
    def run(self):
        study = ProductionManager(ProductionWorkspace(ROOT)).source("remnant", "source/cohort_fetch.py")
        os.chdir(ROOT)
        os.execv(sys.executable, [sys.executable, str(study)])

class TissueComparison(ProductionCommand):
    """Fixed local physics diagnostic, with no caller-supplied paths."""
    @classmethod
    def get_name(cls):return 'tissue-comparison'
    @classmethod
    def get_description(cls):return 'Compare local tissue deformation strategies'
    def run(self):
        study = ProductionManager(ProductionWorkspace(ROOT)).source("remnant", "source/run_comparison.py")
        os.chdir(ROOT)
        os.execv(sys.executable, [sys.executable, str(study)])


class StorageCleanup(ProductionCommand):
    """Run the bounded, receipt-backed production closeout."""

    @classmethod
    def get_name(cls):
        return "storage-cleanup"

    @classmethod
    def get_description(cls):
        return "Verify staged archives and clean finished outputs through Reed Bed"

    @classmethod
    def add_args(cls, parser):
        super().add_args(parser)
        parser.allow_abbrev = False
        parser.add_argument("--apply", action="store_true")

    def run(self):
        code = ROOT / ".worktrees/reed-bed-previews"
        os.chdir(ROOT)
        args = [sys.executable, str(code / "scripts/production_closeout.py")]
        if self.args.apply:
            args.append("--apply")
        os.execve(sys.executable, args, dict(os.environ, PYTHONPATH=str(code / "src")))


class FinalMaster(ProductionCommand):
    """Bridge only final-master through the configured engineering launcher."""
    @classmethod
    def get_name(cls):return 'final-master'
    @classmethod
    def get_description(cls):return 'Finish Reed Bed SDR deliveries on JuneSpark'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.allow_abbrev=False
        parser.add_argument("--reuse-snapshot")
    def run(self):
        launcher=ROOT/'build/bin/waxworks'
        arguments=[str(launcher),'production','final-master','--job-id',self.args.job_id]
        if self.args.reuse_snapshot:arguments+=['--reuse-snapshot',self.args.reuse_snapshot]
        os.execv(str(launcher),arguments)


class RenderToMastering(ProductionCommand):
    """Route a bounded future render through the shared engineering action."""
    @classmethod
    def get_name(cls):return 'render-to-mastering'
    @classmethod
    def get_description(cls):return 'Deliver a render batch to its pinned mastering workstation'
    @classmethod
    def add_args(cls,parser):
        super().add_args(parser)
        parser.allow_abbrev=False
        parser.add_argument('--expect-plan',required=True)
        parser.add_argument('--project',required=True)
        parser.add_argument('--height',type=int,choices=(480,1080,2160),default=2160)
        parser.add_argument('--seconds',type=int,nargs='+',required=True)
    def run(self):
        launcher=ROOT/'build/bin/waxworks'
        arguments=[str(launcher),'production','render-to-mastering','--project',self.args.project,'--expect-plan',self.args.expect_plan,'--job-id',self.args.job_id,'--height',str(self.args.height),'--seconds',*map(str,self.args.seconds)]
        os.execv(str(launcher),arguments)


COMMANDS={c.get_name():c for c in [RenderToMastering,FinalMaster,StorageCleanup,HipReferenceCohort,TissueComparison,Preflight,Diagnose,References,QualityReferences,Film,Benchmark,AgingStudy,AgingComponents,ExportServer,DebrisBuild,CameraOptics,GlassStudy,LabelAtlas,PrepareScene,BuildShader,RenderFrames,AdaptiveStudy,ExperimentStudy,RayAudit,CheckPort,TasklightBuild,Watch,PipelineBenchmark,OvernightRender,ReliabilityStudy,RecoveryStudy,TimelineRender,IdlePreview,ReedDraft,ReedVolume,TimelineBenchmark,SnowBenchmark,MovingRays,MovingMesh,SoilMacro,SoilComparison,Germination,VegetativeGrowth,FruitStudy,BumblebeeStudy]}

def main(argv=None,config=None):
    config=config or ProductionConfig()
    parser=CommandRunner(config=config).create_parser(prog='waxworks-production',description=__doc__,commands=COMMANDS)
    args=parser.parse_args(argv)
    return COMMANDS[args.command](args,injector=build_injector(config)).execute()

if __name__=='__main__':raise SystemExit(main())
