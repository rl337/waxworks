"""Bounded independent GPU pipeline tests; original frames remain immutable."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse,json,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=repo_root()
VARIANTS=(
 ('buffer-ring',['--no-adaptive']),
 ('draw-lists',['--draw-lists','--no-adaptive']),
 ('selective-rays',['--fast-rays','--no-adaptive']),
 ('gpu-convergence',['--gpu-adaptive','--tile','2','--minimum','128']),
 ('gpu-debris',['--gpu-debris','--no-adaptive']),
 ('separate-budgets',['--samples','128','--motion-samples','32','--glass-paths','1','--no-adaptive']),
 ('combined-normal',['--samples','128','--draw-lists','--fast-rays','--surface-cache','--gpu-debris','--no-adaptive']),
 ('combined-adaptive',['--samples','128','--draw-lists','--fast-rays','--surface-cache','--gpu-debris','--gpu-adaptive','--minimum','64','--tile','2']),
)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames',type=int,default=1,help='One-frame startup test by default; use 85 after reviewing it')
    parser.add_argument('--variant',choices=[v[0] for v in VARIANTS])
    args=parser.parse_args()
    if not 1<=args.frames<=85:parser.error('Choose 1..85 baseline frames')
    output=ROOT/'build/benchmarks'/time.strftime('gpu-pipeline-%Y%m%d-%H%M%S');output.mkdir(parents=True,exist_ok=False)
    results=[]
    def status(phase,variant=None):
        temp=output/'status.tmp';temp.write_text(json.dumps({'phase':phase,'variant':variant,'results':results,'updated':time.time()},indent=2));temp.replace(output/'status.json')
    print('Study output:',output,flush=True)
    for name,options in VARIANTS:
        if args.variant and name!=args.variant:continue
        command=[sys.executable,str(HERE/'study.py'),'--compare-existing','build/renders/rain-cave-metal-256','--baseline-log','build/ci/metal/results/20261212-170128-2e8b5c77.log','--frames',str(args.frames),'--output',str(output/name),*options]
        status('running',name);print('Starting',name,flush=True);started=time.monotonic()
        with (output/f'{name}.log').open('w') as log:
            try:
                child=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=min(43200,max(900,args.frames*180)))
                phase='completed' if child.returncode==0 else 'failed'
            except subprocess.TimeoutExpired:phase='timed_out'
        result={'variant':name,'phase':phase,'wall_seconds':time.monotonic()-started}
        report=output/name/'report.json'
        if report.exists():
            data=json.loads(report.read_text());result.update(speedup=data['aggregate_speedup'],frames=len(data['results']),numerical_gate_passed=all(r['numerical_gate_passed'] for r in data['results']))
        results.append(result);print(json.dumps(result),flush=True);status('between_variants')
    status('finished');print('Visual and temporal review remain required.',flush=True)

if __name__=='__main__':main()
