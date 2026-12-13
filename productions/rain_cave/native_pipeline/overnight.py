"""Run parity-gated Normal renders with explicit, verified resume."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse,json,os,subprocess,sys,time
from pathlib import Path
from waxworks.production.checkpoints import atomic_json
HERE=Path(__file__).resolve().parent
ROOT=repo_root()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job-id',required=True)
    parser.add_argument('--resume-id')
    parser.add_argument('--sequence-frames',type=int,default=5184)
    parser.add_argument('--deadline-seconds',type=int,default=21600)
    args=parser.parse_args()
    for ident in (args.job_id,args.resume_id):
        if ident and not ident.replace('-','').replace('_','').isalnum():parser.error('Invalid job ID')
    if not 1<=args.sequence_frames<=5184 or not 1<=args.deadline_seconds<=604800:parser.error('Invalid bounded run settings')
    os.chdir(ROOT)
    started=time.monotonic()
    output=ROOT/'build/renders'/f'rain-cave-overnight-{args.resume_id or args.job_id}'
    if args.resume_id:
        if not (output/'selected.json').is_file():parser.error('No selected resumable run')
    else:output.mkdir(parents=True,exist_ok=False)
    def status(**fields):atomic_json(output/'status.json',dict(fields,updated=time.time()))
    subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
    def run(command,name):
        with (output/f'{name}.log').open('a') as log:
            remaining=args.deadline_seconds-(time.monotonic()-started)
            if remaining<=0:raise TimeoutError('Job deadline reached before next phase')
            child=subprocess.Popen([sys.executable,*map(str,command)],stdout=log,stderr=subprocess.STDOUT)
            try:return child.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                child.terminate()
                try:child.wait(timeout=130)
                except subprocess.TimeoutExpired:child.kill();child.wait()
                raise TimeoutError('Job deadline reached; child stopped and checkpoints preserved')
    try:
        if args.resume_id:
            selected=json.loads((output/'selected.json').read_text())
            status(phase='resuming',variant=selected['name'])
            result=run([*selected['command'],'--resume'],'resume')
            if result:raise RuntimeError('Resume stopped; inspect resume.log and child status')
            status(phase='complete',variant=selected['name']);return
        refs=output/'references';status(phase='reference_frames',output=str(output))
        if run([HERE.parent/'native/metal_preflight.py','--report',output/'preflight.json'],'preflight'):raise RuntimeError('Metal preflight failed')
        if run([HERE.parent/'native/render.py','--references','--samples',128,'--output',refs],'references'):raise RuntimeError('Reference rendering failed')
        source_manifest=json.loads((ROOT/'build/renders/rain-cave-metal-256/manifest.json').read_text())
        if json.loads((refs/'manifest.json').read_text())['source_sha256']!=source_manifest['source_sha256']:raise RuntimeError('Reference scene differs from original benchmark')
        for name,options in [('combined-normal',['--fast-rays','--draw-lists','--surface-cache','--gpu-debris','--inflight','1']),('selective-normal',['--fast-rays']),('refined-normal',['--hardware-rays']),('baseline-normal',[])]:
            command=[str(HERE/'study.py'),'--render-sequence','--compare-existing','build/renders/rain-cave-metal-256','--baseline-log','build/ci/metal/results/20261212-170128-2e8b5c77.log','--frames','85','--samples','128','--no-adaptive','--matched-baseline','build/benchmarks/native-four-20261212-182630/samples-128/adaptive','--validation-references',str(refs),'--output',str(output/name),'--sequence-frames',str(args.sequence_frames),'--deadline-seconds',str(args.deadline_seconds),*options]
            atomic_json(output/'selected.json',{'name':name,'command':command})
            status(phase='validating_then_rendering',variant=name,output=str(output/name))
            result=run(command,name)
            if result==0:
                status(phase='complete',variant=name,movie=str(output/name/'rain-cave.mp4'));return
            state=json.loads((output/name/'status.json').read_text()) if (output/name/'status.json').exists() else {}
            if not str(state.get('error','')).startswith('Image parity failed'):raise RuntimeError(f'{name} stopped: {state or result}')
        raise RuntimeError('All candidates failed image validation')
    except BaseException as exc:
        status(phase='failed',error=str(exc));raise

if __name__=='__main__':main()
