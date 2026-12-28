"""Exercise real Metal interruption, corrupt-frame repair, resume and delivery."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse,json,subprocess,sys
from pathlib import Path
from waxworks.production.checkpoints import atomic_json,file_digest
HERE=Path(__file__).resolve().parent
ROOT=repo_root()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--job-id',required=True);args=p.parse_args()
    out=ROOT/'build/benchmarks'/('recovery-'+args.job_id);out.mkdir(parents=True,exist_ok=False)
    run=out/'sequence'
    original=ROOT/'build/renders/rain-cave-overnight-20261212-234504-f36cc087'
    command=[sys.executable,str(HERE/'study.py'),'--output',str(run),'--render-sequence','--smoke-test','--sequence-frames','4',
             '--compare-existing','build/renders/rain-cave-metal-256','--baseline-log','build/ci/metal/results/20261212-170128-2e8b5c77.log','--frames','1','--samples','128','--no-adaptive','--fast-rays','--draw-lists','--surface-cache','--gpu-debris',
             '--matched-baseline','build/benchmarks/native-four-20261212-182630/samples-128/adaptive','--validation-references',str(original/'references')]
    with (out/'interrupt.log').open('w') as log:
        result=subprocess.run([*command,'--stop-after-frames','2'],cwd=ROOT,stdout=log,stderr=log,timeout=900)
    state=json.loads((run/'status.json').read_text())
    if result.returncode==0 or state['phase']!='paused':raise RuntimeError('Expected preserved interruption')
    frames=run/'checkpoint/frames';first=frames/'000000.png';good=(file_digest(first),first.stat().st_mtime_ns)
    (frames/'000001.png').write_bytes(b'truncated-frame')
    with (out/'cancel-inflight.log').open('w') as log:
        result=subprocess.run([*command,'--resume','--stop-after-samples','16'],cwd=ROOT,stdout=log,stderr=log,timeout=900)
    state=json.loads((run/'status.json').read_text())
    if result.returncode==0 or state['phase']!='paused':raise RuntimeError('Expected in-flight cancellation')
    with (out/'resume.log').open('w') as log:subprocess.run([*command,'--resume'],cwd=ROOT,stdout=log,stderr=log,check=True,timeout=900)
    if (file_digest(first),first.stat().st_mtime_ns)!=good:raise RuntimeError('Resume rewrote valid frame')
    for frame in range(4):
        if file_digest(frames/f'{frame:06d}.png')!=file_digest(original/'combined-normal/frames'/f'{frame:06d}.png'):
            # Original PNG encoding can differ while pixels remain equal.
            from PIL import Image
            import numpy as np
            if not np.array_equal(np.asarray(Image.open(frames/f'{frame:06d}.png')),np.asarray(Image.open(original/'combined-normal/frames'/f'{frame:06d}.png'))):raise RuntimeError('Resumed pixels differ')
    delivery=json.loads((run/'delivery.json').read_text())
    atomic_json(out/'report.json',{'passed':True,'inflight_cancellation_drained':True,'valid_frame_untouched':True,'corrupt_frame_replaced':True,'four_frames_match_accepted_film':True,'delivery':delivery})

if __name__=='__main__':main()
