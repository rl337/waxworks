"""Render reference frames or a resumable scene sequence using Metal only.

GPU results must be reviewed before the full production sequence is accepted.
Run from a normal macOS Terminal; the agent sandbox cannot see the Metal device.
"""
import argparse,hashlib,json,os,signal,subprocess,time
from pathlib import Path
from scene_package import ScenePackage
from metal_scene import MetalScene

STOP=False
def stop(*_):
    global STOP
    STOP=True

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene',type=Path,default=Path('build/scenes/rain_cave'))
    parser.add_argument('--output',type=Path,default=Path('build/renders/rain-cave-metal'))
    parser.add_argument('--samples',type=int,choices=[16,32,64,128,256,512],default=256)
    parser.add_argument('--references',action='store_true',help='Render 0, 8, 64, 100 and 212 second parity frames')
    parser.add_argument('--start',type=int,default=0)
    parser.add_argument('--frames',type=int,default=1,help='5184 for the full film, at 24 fps')
    args=parser.parse_args()
    if args.start<0 or args.frames<1 or args.start+args.frames>5184:parser.error('Invalid frame range')
    args.output.mkdir(parents=True,exist_ok=True)
    status_path=args.output/'status.json'
    def status(**fields):
        fields['updated']=time.time();temp=status_path.with_suffix('.tmp');temp.write_text(json.dumps(fields,indent=2));temp.replace(status_path)
    signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
    # Prevent idle sleep during this process; child exits with its parent.
    subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
    mode='references' if args.references else 'sequence'
    try:
        sources=[p for p in args.scene.iterdir() if p.suffix in ('.bin','.json','.wav','.svg','.glsl','.vert','.frag')]
        sources+=list(Path(__file__).parent.glob('*.py'))+list(Path(__file__).parent.glob('*.metal'))
        fingerprint=hashlib.sha256()
        for p in sorted(sources):
            fingerprint.update(p.name.encode())
            with p.open('rb') as f:
                while data:=f.read(1048576):fingerprint.update(data)
        manifest={'source_sha256':fingerprint.hexdigest(),'samples':args.samples,'width':960,'height':540,'fps':24,'duration':216,'mode':mode,'backend':'metal','visual_parity':'pending'}
        path=args.output/'manifest.json'
        if path.exists() and json.loads(path.read_text())!=manifest:raise ValueError('Output manifest differs; choose a fresh --output directory')
        path.write_text(json.dumps(manifest,indent=2))
        status(phase='loading',mode=mode)
        scene=ScenePackage(args.scene);backend=MetalScene(scene)
        print('Metal device:',backend.device.name(),flush=True)
        jobs=[(int(t*24),f'reference-{t:03d}.png') for t in [0,8,64,100,212]] if args.references else [(frame,f'{frame:06d}.png') for frame in range(args.start,args.start+args.frames)]
        times=[]
        for frame,name in jobs:
            if STOP:break
            dest=args.output/name
            if dest.exists():continue
            print('Rendering',name,flush=True);start=time.monotonic()
            def progress(done,total,elapsed):
                status(phase='rendering',frame=frame,sample=done,samples=total,elapsed_seconds=elapsed,mode=mode)
                if STOP:raise InterruptedError('Cancelled between GPU samples; complete frames preserved')
            image=backend.render(frame/24,args.samples,progress)
            tmp=dest.with_suffix('.tmp');image.save(tmp,format='PNG');tmp.replace(dest)
            elapsed=time.monotonic()-start;times.append(elapsed)
            print(f'Saved {name}: {elapsed:.2f}s',flush=True)
        if STOP:status(phase='paused',mode=mode);return
        status(phase='references_ready' if args.references else 'frames_ready',mode=mode,frame_seconds=times,visual_parity='pending')
        if not args.references and all((args.output/f'{i:06d}.png').exists() for i in range(5184)):
            import imageio_ffmpeg
            status(phase='encoding',mode=mode)
            cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-framerate','24','-i',str(args.output/'%06d.png'),'-i',str(args.scene/'listen.wav'),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-af','apad','-t','216','-movflags','+faststart',str(args.output/'rain-cave.mp4')]
            with (args.output/'encode.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
            check=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(args.output/'rain-cave.mp4'),'-f','null','-'],capture_output=True,text=True,check=True)
            status(phase='encoded_decode_passed',mode=mode,visual_parity='pending')
    except Exception as exc:
        status(phase='paused' if isinstance(exc,InterruptedError) else 'failed',error=f'{type(exc).__name__}: {exc}',mode=mode)
        raise
if __name__=='__main__':main()
