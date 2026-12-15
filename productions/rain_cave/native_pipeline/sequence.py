"""Gate matching-quality frames, checkpoint verified output and deliver atomically."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import json,signal,time
from pathlib import Path
import numpy as np
from PIL import Image
from convergence import image_error
from delivery import audio_identity,deliver
from waxworks.actions.frames import FrameActions
from waxworks.production.frame_scene import FrameScene
from waxworks.di import ProjectConfigs, build_injector
from waxworks.production.checkpoints import atomic_json,file_digest
from waxworks.production.measurements import summarize


def gate(error):
    return error['p99']<=2/255 and error['p999']<=8/255 and error['maximum']<=32/255


def _frame_actions():
    configs = build_injector().inject(ProjectConfigs)
    return configs.injector('riverbed-resonance').inject(FrameActions)


def _production_frame(backend, args, frame, progress):
    """Keep the film clock and optical sampling identical for delivery and trials."""
    return backend.render(frame / 24, args.samples, progress)


def _validator(backend):
    def validate(path):
        with Image.open(path) as im:
            im.load()
            if im.size != (backend.width, backend.height):
                raise ValueError('Frame dimensions differ')
    return validate


def selected_frames(backend, args, hashes):
    """Sample the production backend without authorising delivery or resuming a film.

    No historic timing files, audio, or prefix frames are needed. These samples
    describe performance only. The full sequence still requires its parity gate.
    """
    def render(frame):
        def progress(done, total, elapsed):
            atomic_json(args.output/'status.json',dict(phase='rendering',frame=frame,
                sample=done,samples=total,elapsed_seconds=elapsed,updated=time.time()))
        return _production_frame(backend,args,frame,progress)

    identity = dict(project='riverbed-resonance',fps=24,source_hashes=hashes,
                    width=backend.width,height=backend.height,
                    options={k:str(v) for k,v in vars(args).items() if k!='output'})
    scene = FrameScene(identity,5184,_validator(backend),{'normal':render},'normal',
                       observe=lambda name:dict(stages=backend.frame_metrics))
    rows = _frame_actions().render(args.output/'timeline',scene,
                                   args.selected_frames,benchmark=args.benchmark)
    atomic_json(args.output/'status.json',dict(phase='benchmarked' if args.benchmark else 'rendered',samples=len(rows),
                visual_acceptance='pending'))


def render_sequence(backend,args,hashes):
    if args.samples!=128 or not args.no_adaptive or not args.matched_baseline or not args.validation_references:
        raise ValueError('Sequence requires fixed Normal/128 and matching validation sources')
    output=args.output
    count=getattr(args,'sequence_frames',5184)
    audio=getattr(args,'audio',None) or ProductionManager(ProductionWorkspace(repo_root())).build_path('riverbed-resonance','handoff-v5-camera/master.wav')
    cancelled=False;started_run=time.monotonic()
    deadline=getattr(args,'deadline_seconds',21600)
    def stop(*unused):
        nonlocal cancelled
        cancelled=True
    previous={s:signal.signal(s,stop) for s in (signal.SIGTERM,signal.SIGINT)}
    def status(**data):
        atomic_json(output/'status.json',dict(data,updated=time.time()))
    def check_stop():
        if cancelled:raise InterruptedError('Cancelled; complete frames preserved')
        if time.monotonic()-started_run>deadline:raise InterruptedError('Deadline reached; complete frames preserved')
    try:
        references=json.loads((args.validation_references/'manifest.json').read_text())
        if references['samples']!=128:raise ValueError('Reference sample count differs')
        tests=[(i,args.matched_baseline/f'{i:06d}.png') for i in range(85)]
        tests += [(t*24,args.validation_references/f'reference-{t:03d}.png') for t in [0,8,64,100,212]]
        if getattr(args,'smoke_test',False):
            if count>24:raise ValueError('Smoke test cannot authorize a full sequence')
            tests=tests[:2]+[(1536,args.validation_references/'reference-064.png')]
        audio_record=audio_identity(audio,count/24)
        excluded={'resume','output','deadline_seconds','compile_only','render_sequence','stop_after_frames','stop_after_samples'}
        identity={'samples':128,'fps':24,'frames':count,'width':backend.width,'height':backend.height,
                  'source_hashes':hashes,'scene_sha256':references['source_sha256'],
                  'options':{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items() if k not in excluded},
                  'references':{str(p):file_digest(p) for _,p in tests},'audio':audio_record}
        session=_frame_actions().open(
            output/'checkpoint',identity,_validator(backend),resume=getattr(args,'resume',False))
        store=session.checkpoints
        atomic_json(output/'manifest.json',dict(identity,visual_acceptance='pending'))
        rendered=0
        def render(frame,phase):
            nonlocal rendered
            check_stop()
            if getattr(args,'stop_after_frames',None) is not None and rendered>=args.stop_after_frames:raise InterruptedError('Requested recovery test interruption')
            def progress(done,total,elapsed):
                status(phase=phase,frame=frame,total_frames=count,sample=done,samples=total,elapsed_seconds=elapsed)
                check_stop()
                if getattr(args,'stop_after_samples',None) is not None and done>=args.stop_after_samples:raise InterruptedError('Requested in-flight cancellation test')
            def draw(index):
                image=_production_frame(backend,args,index,progress)
                check_stop()
                return image
            image,timing=session.render(frame,draw)
            rendered+=1
            elapsed=timing['frame_seconds']
            with (output/'timings.jsonl').open('a') as log:log.write(json.dumps({'frame':frame,'seconds':elapsed,'stages':backend.frame_metrics})+'\n')
            print(f'Saved {frame:06d}.png: {elapsed:.2f}s',flush=True)
            return image
        results=[]
        for frame,reference in tests:
            check_stop()
            image=Image.open(store.path(frame)) if store.reusable(frame) else render(frame,'validating')
            error=image_error(np.asarray(Image.open(reference).convert('RGB')),np.asarray(image.convert('RGB')))
            result={'frame':frame,'reference':str(reference),'error':error,'passed':gate(error)};results.append(result)
            atomic_json(output/'validation.json',results)
            if not result['passed']:raise ValueError(f'Image parity failed for frame {frame}: {error}')
        print(f'All {len(results)} selected matching-quality checks passed',flush=True)
        for frame in range(count):
            check_stop()
            if not store.reusable(frame):render(frame,'rendering')
        rows=[json.loads(line) for line in (output/'timings.jsonl').read_text().splitlines()]
        atomic_json(output/'profile-summary.json',summarize(rows))
        check_stop();status(phase='encoding')
        report=deliver(store,output,audio,audio_record,count,24,(backend.width,backend.height))
        status(phase='encoded_decode_passed',completed_frames=count,soundtrack=True,visual_acceptance='pending',delivery=report)
    except BaseException as exc:
        status(phase='paused' if isinstance(exc,(InterruptedError,KeyboardInterrupt)) else 'failed',error=str(exc));raise
    finally:
        for sig,handler in previous.items():signal.signal(sig,handler)
