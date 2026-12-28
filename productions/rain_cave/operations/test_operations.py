import contextlib
import io
from pathlib import Path
import subprocess
import unittest
import cli
import watcher

class RecordingProcess(cli.LocalProcess):
    calls=[]
    def execute(self,script,arguments):self.calls.append((script,arguments))

class TestConfig(cli.ProductionConfig):
    def get_local_process_class(self):return RecordingProcess

class OperationsTests(unittest.TestCase):
    def setUp(self):RecordingProcess.calls=[]
    def run_command(self,args):
        with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(cli.main(args,TestConfig()),0)
        return RecordingProcess.calls[-1]
    def test_moving_rays_requires_native_job(self):
        script,args=self.run_command(['moving-rays','--job-id','motion-1'])
        self.assertEqual(script,cli.ROOT/'scripts/moving_ray_study.py')
        self.assertEqual(args,['--metal-job','motion-1'])

    def test_mesh_delivery_resume(self):
        script,args=self.run_command(['moving-mesh','--job-id','second','--resume-id','first'])
        self.assertEqual(script,cli.ROOT/'scripts/moving_ray_study.py')
        self.assertEqual(args,['--deliver','--metal-job','second','--resume-id','first'])

    def test_germination_dispatch(self):
        for extra,mode in [([], 'take'),(['--proof'],'proof')]:
            script,args=self.run_command(['germination','--job-id','seed',*extra])
            self.assertEqual(script,cli.ROOT/'scripts/moving_ray_study.py')
            self.assertEqual(args,['--germination',mode,'--metal-job','seed'])

    def test_growth_dispatch(self):
        for extra,mode in [([], 'take'),(['--proof'],'proof')]:
            script,args=self.run_command(['vegetative-growth','--job-id','seed',*extra])
            self.assertEqual(script,cli.ROOT/'scripts/moving_ray_study.py')
            self.assertEqual(args,['--vegetative-growth',mode,'--metal-job','seed'])

    def test_bumblebee_dispatch(self):
        for mode in ('proof','contact','landing','arch','arch-frames'):
            script,args=self.run_command(['bumblebee-study','--job-id','bee','--mode',mode])
            self.assertEqual(script,cli.ROOT/'scripts/moving_ray_study.py')
            self.assertEqual(args,['--bumblebee-study',mode,'--metal-job','bee'])

    def test_fruit_study_dispatch(self):
        for extra,mode in [([], 'take'),(['--proof'],'proof'),(['--patch-only'],'patch'),(['--emergence'],'emergence')]:
            script,args=self.run_command(['fruit-study','--job-id','seed',*extra])
            self.assertEqual(script,cli.ROOT/'scripts/moving_ray_study.py')
            self.assertEqual(args,['--fruit-study',mode,'--metal-job','seed'])

    def test_normal_and_high(self):
        for quality,samples in [('normal','128'),('high','256')]:
            script,args=self.run_command(['render-film','--quality',quality,'--job-id','test'])
            self.assertEqual(script,cli.PRODUCTION/'native/render.py')
            self.assertEqual(args[args.index('--samples')+1],samples)
            self.assertIn('--frames',args)
    def test_default_normal(self):
        _,args=self.run_command(['render-film'])
        self.assertEqual(args[args.index('--samples')+1],'128')
    def test_timeline_selection(self):
        for project,flag in [('riverbed-resonance','--selected-frames')]:
            prefix=['timeline-benchmark','--project',project,'--frames']
            script,args=self.run_command([*prefix,'103','0','96'])
            self.assertEqual(args[args.index(flag)+1:],['103','0','96'])
            before=len(RecordingProcess.calls)
            self.assertEqual(cli.main([*prefix,'0','0'],TestConfig()),1)
            self.assertEqual(len(RecordingProcess.calls),before)

    def test_injected_project(self):
        class Projects(cli.TimelineProjects):
            def invocation(self, project, job, frames, *, benchmark=False):
                assert project == 'another-film'
                return 'example.py', frames
        class Config(TestConfig):
            def get_timeline_projects_class(self):return Projects
        self.assertEqual(cli.main(['timeline-benchmark','--project','another-film',
                                   '--frames','299,0','12'],Config()),0)
        self.assertEqual(RecordingProcess.calls[-1][1],[299,0,12])

    def test_snow_benchmark_dispatch(self):
        script,args=self.run_command(["snow-benchmark","--job-id","trial-1"])
        self.assertEqual(script,cli.ROOT/"local-assets/productions/snowdrift/source/benchmark/trial.py")
        self.assertEqual(args,["trial-1"])
    def test_snow_instance_dispatch(self):
        _,args=self.run_command(["snow-benchmark","--job-id","trial-2","--instances"])
        self.assertEqual(args,["trial-2","--instances"])
    def test_shader_suite_dispatch(self):
        for option in ('--optimized', '--shader-cost', '--shadow-cost', '--shader', '--wide', '--expanded-shader', '--shadow-grid', '--expanded-grid', '--shadow-mask', '--shadow-audit', '--compact', '--expanded-compact', '--compact-layout', '--pressure', '--pressure-grid', '--pressure-queue', '--pressure-split', '--pressure-expanded', '--pressure-retest', '--pressure-groups', '--pressure-large'):
            with self.subTest(option=option):
                _,args=self.run_command(['snow-benchmark','--job-id','trial-4',option])
                self.assertEqual(args,['trial-4',option])
    def test_snow_tlas_dispatch(self):
        _,args=self.run_command(["snow-benchmark","--job-id","trial-3","--tlas"])
        self.assertEqual(args,["trial-3","--tlas"])
    def test_benchmark_dispatch(self):
        script,args=self.run_command(['benchmark','--variant','hardware-rays','--frames','1'])
        self.assertEqual(script,cli.PRODUCTION/'native_experiments/run_suite.py')
        self.assertEqual(args,['--frames','1','--variant','hardware-rays'])
    def test_fresh_entry_process(self):
        argv,budget=watcher.command({'id':'test','task':'benchmark','args':['--help'],'timeout_seconds':30})
        result=subprocess.run(argv,capture_output=True,text=True,cwd=cli.ROOT)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('--variant',result.stdout)
        self.assertEqual(budget,30)
    def test_unknown_command_fails_in_entrypoint(self):
        argv,_=watcher.command({'id':'test','task':'not-registered'})
        result=subprocess.run(argv,capture_output=True,text=True,cwd=cli.ROOT)
        self.assertEqual(result.returncode,2)
    def test_reject_injected_requests(self):
        for request in [
            {'id':'../escape','task':'benchmark'},
            {'id':'test','task':'../script.py'},
            {'id':'test','task':'benchmark','args':['--job-id=override']},
            {'id':'test','task':'benchmark','args':'shell text'},
            {'id':'test','task':'benchmark','timeout_seconds':0},
            {'id':'test','task':'benchmark','executable':'/bin/sh'},
        ]:
            with self.assertRaises(ValueError):watcher.command(request)

if __name__=='__main__':unittest.main()
