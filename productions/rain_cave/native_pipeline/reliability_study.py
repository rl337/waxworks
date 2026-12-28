"""Representative paired pass profiling and image parity on the accepted film."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse,json,subprocess,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from convergence import image_error
from sequence import gate
from waxworks.production.checkpoints import atomic_json
from waxworks.production.measurements import distribution
HERE=Path(__file__).resolve().parent
ROOT=repo_root()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--job-id',required=True);args=p.parse_args()
    out=ROOT/'build/benchmarks'/('dependable-'+args.job_id);out.mkdir(parents=True,exist_ok=False)
    frames=[0,1,1536,1537,2400,2401,3552,3553,5088,5089]
    base=ROOT/'build/renders/rain-cave-overnight-20261212-234504-f36cc087/combined-normal/frames'
    reports={}
    for mode in ['normal','single-slot','profile']:
        command=[sys.executable,str(HERE/'study.py'),'--output',str(out/mode),'--compare-existing','build/renders/rain-cave-metal-256','--baseline-log','build/ci/metal/results/20261212-170128-2e8b5c77.log','--frames','1','--samples','128','--no-adaptive','--fast-rays','--draw-lists','--surface-cache','--gpu-debris','--comparison-images',str(base),'--frame-indices',*map(str,frames)]
        if mode=='profile':command+=['--profile-passes']
        if mode=='single-slot':command+=['--inflight','1']
        atomic_json(out/'status.json',{'phase':mode,'updated':time.time()})
        with (out/(mode+'.log')).open('w') as log:subprocess.run(command,cwd=ROOT,stdout=log,stderr=log,check=True,timeout=1800)
        reports[mode]=json.loads((out/mode/'report.json').read_text())
    errors=[]
    for frame in frames:
        a=np.asarray(Image.open(out/'normal/adaptive'/f'{frame:06d}.png').convert('RGB'))
        b=np.asarray(Image.open(out/'profile/adaptive'/f'{frame:06d}.png').convert('RGB'))
        error=image_error(a,b);errors.append({'frame':frame,'error':error,'passed':gate(error)})
    costs={mode:sum(r['modes']['adaptive']['wall_seconds'] for r in report['results']) for mode,report in reports.items()}
    passes={}
    for row in reports['profile']['results']:
        for key,value in row['modes']['adaptive']['stages']['per_pass_gpu_seconds'].items():passes.setdefault(key,[]).append(value)
    result={'paired_images':errors,'passed':all(e['passed'] for e in errors) and all(r['numerical_gate_passed'] for report in reports.values() for r in report['results']),
            'single_slot_speedup':costs['normal']/costs['single-slot'],'wall_seconds':costs,'profiling_overhead_fraction':costs['profile']/costs['normal']-1,
            'gpu_pass_seconds':{k:distribution(v) for k,v in passes.items()},'visual_acceptance':'pending',
            'method':'Diagnostic serialized command buffers; includes extra pass boundaries, not production counter sampling.'}
    atomic_json(out/'report.json',result);atomic_json(out/'status.json',{'phase':'passed' if result['passed'] else 'failed','updated':time.time()})
    if not result['passed']:raise SystemExit('Image parity failed')

if __name__=='__main__':main()
