"""User-started Mac task watcher for this local production.

Only registered production subcommands execute; request data is never shell code. Start in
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
    if not isinstance(request,dict) or not {'id','task'}<=set(request) or set(request)-{'id','task','args','timeout_seconds'}:
        raise ValueError('Expected id/task, optional args/timeout_seconds')
    ident=request['id'];task=request['task']
    if not isinstance(ident,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',ident):raise ValueError('Invalid job ID')
    if not isinstance(task,str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,63}',task):raise ValueError('Invalid subcommand')
    if task=='watch':raise ValueError('Start the watcher directly, not as its own queued job')
    args=request.get('args',[])
    if not isinstance(args,list) or len(args)>64 or any(not isinstance(a,str) or len(a)>4096 or '\x00' in a for a in args):raise ValueError('Invalid argument vector')
    if any(a=='--job-id' or a.startswith('--job-id=') for a in args):raise ValueError('Job ID is owned by the watcher')
    budget=request.get('timeout_seconds',7*24*3600)
    if type(budget) is not int or not 1<=budget<=7*24*3600:raise ValueError('Timeout must be 1..604800 seconds')
    return [str(ROOT/'.venv/bin/python'),'-m','waxworks.cli','production',task,'--job-id',ident,*args],budget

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
    if (QUEUE/'preview.enabled').exists():
        subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/reed_idle.py'),'enable'],cwd=ROOT,check=True)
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

def submit(task,args=None,timeout_seconds=604800):
    ident=time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    request={'id':ident,'task':task,'args':args or [],'timeout_seconds':timeout_seconds};command(request)
    (QUEUE/'pending').mkdir(parents=True,exist_ok=True)
    atomic(QUEUE/'pending'/(ident+'.json'),request);print(json.dumps(request))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--submit',metavar='SUBCOMMAND')
    parser.add_argument('--timeout-seconds',type=int,default=604800)
    parser.add_argument('command_args',nargs=argparse.REMAINDER)
    parser.add_argument('--status',action='store_true')
    parser.add_argument('--start-quality',action='store_true',help='Start the watcher and queue five 256-sample reference frames')
    args=parser.parse_args()
    if args.submit:submit(args.submit,args.command_args[1:] if args.command_args[:1]==['--'] else args.command_args,args.timeout_seconds)
    elif args.status:
        p=QUEUE/'heartbeat.json'
        if p.exists():
            record=json.loads(p.read_text());record['age_seconds']=time.time()-record['updated'];print(json.dumps(record,indent=2))
        else:print('Watcher has not been started')
    else:run(start_quality=args.start_quality)
