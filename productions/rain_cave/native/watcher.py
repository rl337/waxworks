"""User-started Mac task watcher for this local production.

Only fixed task names are accepted; request data is never shell code. Start in
Terminal to grant this worker the same Metal access as the successful preflight.
No service installation, networking, git operations or automatic login startup.
"""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
import uuid

ROOT=repo_root()
NATIVE=ProductionManager(ProductionWorkspace(ROOT)).source('riverbed-resonance','native')
QUEUE=ROOT/'build/ci/metal'
STOP=False

def atomic(path, data):
    temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(path)

def command(request):
    if not isinstance(request,dict) or set(request)!={'id','task'}:
        raise ValueError('Request must contain only id and task')
    ident=request['id'];task=request['task']
    if not isinstance(ident,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',ident):
        raise ValueError('Invalid job ID')
    python=str(ROOT/'.venv/bin/python')
    if task=='preflight':return [python,str(NATIVE/'metal_preflight.py'),'--report',str(QUEUE/'results'/f'{ident}-preflight.json')],60
    if task=='diagnose':return [python,str(NATIVE/'diagnose.py')],1800
    if task=='references':return [python,str(NATIVE/'render.py'),'--references','--samples','64','--output',str(ROOT/'build/renders'/f'metal-reference-{ident}')],3600
    if task=='references-quality':return [python,str(NATIVE/'render.py'),'--references','--samples','256','--output',str(ROOT/'build/renders'/f'metal-quality-{ident}')],7200
    if task=='render-film':return [python,str(NATIVE/'render.py'),'--frames','5184','--samples','256','--output',str(ROOT/'build/renders/rain-cave-metal-256')],7*24*3600
    raise ValueError('Unknown task; allowed: preflight, diagnose, references, references-quality, render-film')

def stop(*_):
    global STOP
    STOP=True

def run(start_quality=False):
    for name in ['pending','running','results']: (QUEUE/name).mkdir(parents=True,exist_ok=True)
    lock=(QUEUE/'watcher.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('A watcher is already running')
    signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
    # No automatic rerun after a worker crash: preserve the interrupted request.
    for old in (QUEUE/'running').glob('*.json'):
        result=QUEUE/'results'/old.name
        if not result.exists():atomic(result,{'phase':'interrupted','request':json.loads(old.read_text()),'updated':time.time()})
        old.unlink()
    if start_quality:submit('references-quality')
    print(f'Watching {QUEUE}/pending; Ctrl-C stops the worker and its active task.',flush=True)
    child=None
    try:
        while not STOP:
            atomic(QUEUE/'heartbeat.json',{'pid':os.getpid(),'phase':'idle','updated':time.time()})
            pending=sorted((QUEUE/'pending').glob('*.json'))
            if not pending:time.sleep(1);continue
            src=pending[0];active=QUEUE/'running'/src.name;src.replace(active)
            result=QUEUE/'results'/src.name;request=None
            try:
                request=json.loads(active.read_text());argv,budget=command(request)
                if result.exists():raise ValueError('Job ID already completed; use a new ID')
                started=time.time();log=QUEUE/'results'/(src.stem+'.log')
                with log.open('w') as output:
                    child=subprocess.Popen(argv,cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
                    phase='running'
                    while child.poll() is None:
                        atomic(QUEUE/'heartbeat.json',{'pid':os.getpid(),'child_pid':child.pid,'phase':'running','task':request['task'],'id':request['id'],'started':started,'updated':time.time()})
                        if STOP or time.time()-started>budget:
                            phase='cancelled' if STOP else 'timed_out'
                            os.killpg(child.pid,signal.SIGTERM)
                            try:child.wait(timeout=10)
                            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
                            break
                        time.sleep(1)
                    code=child.wait();child=None
                if phase=='running':phase='passed' if code==0 else 'failed'
                record={'phase':phase,'request':request,'exit_code':code,'log':str(log),'started':started,'updated':time.time()}
            except Exception as exc:
                record={'phase':'refused','request':request,'error':str(exc),'updated':time.time()}
            atomic(result,record);atomic(QUEUE/'latest.json',record);active.unlink(missing_ok=True)
            print(json.dumps(record),flush=True)
    finally:
        if child and child.poll() is None:
            os.killpg(child.pid,signal.SIGTERM)
        atomic(QUEUE/'heartbeat.json',{'pid':os.getpid(),'phase':'stopped','updated':time.time()})
        lock.close()

def submit(task):
    ident=time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    request={'id':ident,'task':task};command(request)
    (QUEUE/'pending').mkdir(parents=True,exist_ok=True)
    atomic(QUEUE/'pending'/(ident+'.json'),request);print(json.dumps(request))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--submit',choices=['preflight','diagnose','references','references-quality','render-film'])
    parser.add_argument('--status',action='store_true')
    parser.add_argument('--start-quality',action='store_true',help='Start the watcher and queue five 256-sample reference frames')
    args=parser.parse_args()
    if args.submit:submit(args.submit)
    elif args.status:
        p=QUEUE/'heartbeat.json'
        if p.exists():
            record=json.loads(p.read_text());record['age_seconds']=time.time()-record['updated'];print(json.dumps(record,indent=2))
        else:print('Watcher has not been started')
    else:run(start_quality=args.start_quality)
