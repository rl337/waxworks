"""Run four independent, bounded comparisons against saved production frames."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse,json,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=repo_root()
VARIANTS=(
 ('hardware-rays',['--hardware-rays','--no-adaptive']),
 ('samples-128',['--samples','128','--no-adaptive']),
 ('adaptive-2px',['--tile','2','--halo','1','--minimum','128']),
 ('surface-cache',['--surface-cache','--cache-size','2048','--no-adaptive']),
)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frames',type=int,default=85)
    parser.add_argument('--variant',choices=[v[0] for v in VARIANTS])
    args=parser.parse_args()
    if not 1<=args.frames<=85:parser.error('Choose 1..85 saved frames')
    output=ROOT/'build/benchmarks'/time.strftime('native-four-%Y%m%d-%H%M%S')
    output.mkdir(parents=True,exist_ok=False)
    results=[]
    def status(data):
        temp=output/'status.tmp';temp.write_text(json.dumps(data,indent=2));temp.replace(output/'status.json')
    print('Study output:',output,flush=True)
    for name,options in VARIANTS:
        if args.variant and args.variant!=name:continue
        command=[sys.executable,str(HERE/'study.py'),'--compare-existing','build/renders/rain-cave-metal-256','--baseline-log','build/ci/metal/results/20261212-170128-2e8b5c77.log','--frames',str(args.frames),'--output',str(output/name),*options]
        status({'phase':'running','variant':name,'results':results,'updated':time.time()})
        print('Starting',name,flush=True);started=time.monotonic()
        with (output/f'{name}.log').open('w') as log:
            try:
                child=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=min(43200,max(900,args.frames*180)))
                phase='completed' if child.returncode==0 else 'failed'
            except subprocess.TimeoutExpired:phase='timed_out'
        result={'variant':name,'phase':phase,'wall_seconds':time.monotonic()-started}
        report=output/name/'report.json'
        if report.exists():
            data=json.loads(report.read_text());result.update(speedup=data['aggregate_speedup'],frames=len(data['results']),all_numerical_gates_passed=all(r['numerical_gate_passed'] for r in data['results']))
        results.append(result);print(json.dumps(result),flush=True)
        status({'phase':'between_variants','results':results,'updated':time.time()})
    status({'phase':'finished','results':results,'visual_acceptance':'pending','updated':time.time()})
    print('Review reports and side-by-side clips before changing production.',flush=True)

if __name__=='__main__':main()
