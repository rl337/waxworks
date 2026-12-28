"""Isolated paired Metal adaptive-sampling study. Never writes production sources.

Run from Terminal with GPU access, preferably after the active film completes.
Produces baseline/adaptive PNG pairs, tile budgets, GPU time and error reports.
No automatic changes to the production render or quality settings.
"""
import argparse, hashlib, importlib, json, os, re, shutil, struct, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from convergence import TileConvergence,image_error

HERE=Path(__file__).resolve().parent
PRODUCTION=HERE.parent/'native'

def snapshot(destination):
    destination.mkdir(parents=True,exist_ok=False)
    hashes={}
    for source in sorted(PRODUCTION.iterdir()):
        if source.suffix in ('.py','.metal'):
            shutil.copy2(source,destination/source.name)
            hashes[source.name]=hashlib.sha256(source.read_bytes()).hexdigest()
    (destination/'source-hashes.json').write_text(json.dumps(hashes,indent=2))
    return hashes


def instrument_shader(path):
    source=path.read_text()
    # Extra read-only tile mask. Check before material shading/BVH traversal.
    for name in ('scene_fragment','scene_fragment_opaque'):
        start=source.index('fragment float4 '+name+'(')
        body=source.index('{',start)
        signature=source[start:body]
        signature=signature.rstrip()[:-1]+',texture2d<float> active [[texture(6)]])'
        source=source[:start]+signature+'{\n if(active.read(uint2(in.position.xy)).r<.5){discard_fragment();return float4(0.);}\n'+source[body+1:]
    start=source.index('kernel void accumulate(')
    end=source.index('kernel void resolve(',start)
    source=source[:start]+'''kernel void accumulate(texture2d<float,access::read> sample [[texture(0)]],texture2d<float,access::read_write> sum [[texture(1)]],texture2d<float,access::read> active [[texture(2)]],constant uint &index [[buffer(0)]],uint2 p [[thread_position_in_grid]]){
 if(p.x>=sum.get_width()||p.y>=sum.get_height())return;
 float4 value=index==0?float4(0):sum.read(p);
 if(active.read(p).r>.5)value+=float4(sample.read(p).rgb,1.);
 sum.write(value,p);
}
'''+source[end:]
    source=source.replace('sum.read(p).rgb/float(count)','sum.read(p).rgb/max(sum.read(p).a,1.)')
    path.write_text(source)
    return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--times',type=float,nargs='+',default=[0,8,64,100,212])
    parser.add_argument('--compile-only',action='store_true')
    parser.add_argument('--compare-existing',type=Path)
    parser.add_argument('--baseline-log',type=Path)
    parser.add_argument('--frames',type=int,default=85)
    args=parser.parse_args()
    if args.output.exists():parser.error('Use a new output directory to preserve study evidence')
    baseline_times={}
    if args.compare_existing:
        if not args.baseline_log or not 1<=args.frames<=5184:parser.error('Provide --baseline-log and 1..5184 frames')
        manifest=json.loads((args.compare_existing/'manifest.json').read_text())
        if any(manifest.get(k)!=v for k,v in {'samples':256,'width':960,'height':540,'fps':24,'backend':'metal'}.items()):parser.error('Incompatible baseline settings')
        fingerprint=hashlib.sha256()
        sources=[p for p in Path('build/scenes/rain_cave').iterdir() if p.suffix in ('.bin','.json','.wav','.svg','.glsl','.vert','.frag')]
        sources+=list(PRODUCTION.glob('*.py'))+list(PRODUCTION.glob('*.metal'))
        for source in sorted(sources):
            fingerprint.update(source.name.encode())
            with source.open('rb') as f:
                while chunk:=f.read(1048576):fingerprint.update(chunk)
        if fingerprint.hexdigest()!=manifest['source_sha256']:parser.error('Scene/source fingerprint differs from saved baseline')
        baseline_times={int(frame):float(seconds) for frame,seconds in re.findall(r'Saved (\d{6})\.png: ([0-9.]+)s',args.baseline_log.read_text())}
        for frame in range(args.frames):
            if frame not in baseline_times or not (args.compare_existing/f'{frame:06d}.png').exists():parser.error(f'Missing baseline frame or timing: {frame}')
        args.times=[frame/24 for frame in range(args.frames)]
    args.output.mkdir(parents=True)
    snapshot_dir=args.output/'native-snapshot';hashes=snapshot(snapshot_dir)
    sys.path.insert(0,str(snapshot_dir))
    builder=importlib.import_module('build_shader');builder.SCENE=HERE.parent
    original_build=builder.build
    def build():return instrument_shader(original_build())
    builder.build=build
    shader=build()
    if args.compile_only:
        subprocess.run(['xcrun','metal','-fmodules-cache-path=/tmp/waxworks-metal-study-modules','-c',str(shader),'-o',str(args.output/'study.air')],check=True)
        print('Experimental shader compiled; no GPU execution performed.');return
    module=importlib.import_module('metal_scene')
    package=importlib.import_module('scene_package').ScenePackage(Path('build/scenes/rain_cave'))

    class StudyScene(module.MetalScene):
        def __init__(self,*a,**kw):
            self.active_mask=None;self.gpu_seconds=0
            super().__init__(*a,**kw)
        def bind(self,encoder):
            super().bind(encoder)
            if self.active_mask is None:
                self.active_mask=self.upload(np.full((self.height,self.width),255,np.uint8),self.M.MTLPixelFormatR8Unorm)
            encoder.setFragmentTexture_atIndex_(self.active_mask,6)
        def complete(self,command):
            super().complete(command)
            self.gpu_seconds+=max(0,command.GPUEndTime()-command.GPUStartTime())
        def resolved(self,count):
            M=self.M;cmd=self.queue.commandBuffer();e=cmd.computeCommandEncoder()
            e.setComputePipelineState_(self.resolve);e.setTexture_atIndex_(self.sum,0);e.setBuffer_offset_atIndex_(self.output,0,0)
            e.setBytes_length_atIndex_(struct.pack('<I',count),4,1)
            e.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(self.width,self.height,1),M.MTLSizeMake(8,8,1));e.endEncoding();self.complete(cmd)
            return np.asarray(Image.frombytes('RGBA',(self.width,self.height),bytes(self.output.contents().as_buffer(self.width*self.height*4))))[:,:,:3].copy()

    # Only the private snapshot gains the extra compute binding. Production is untouched.
    source=(snapshot_dir/'metal_scene.py').read_text()
    source=source.replace('e.setTexture_atIndex_(self.sum,1);','e.setTexture_atIndex_(self.sum,1);e.setTexture_atIndex_(self.active_mask,2);')
    # Replace render only, preserving the instrumented subclass's other methods.
    namespace={};exec(compile(source,str(snapshot_dir/'metal_scene.py'),'exec'),namespace)
    StudyScene.render=namespace['MetalScene'].render
    subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
    setup_start=time.monotonic();backend=StudyScene(package);setup_seconds=time.monotonic()-setup_start
    results=[];previous_residual=None
    (args.output/'adaptive').mkdir()
    def status(data):
        temp=args.output/'status.tmp';temp.write_text(json.dumps(data,indent=2));temp.replace(args.output/'status.json')
    for timestamp in args.times:
        entry={'time':timestamp,'modes':{}}
        images={};frame=round(timestamp*24)
        if args.compare_existing:
            images['baseline']=np.asarray(Image.open(args.compare_existing/f'{frame:06d}.png').convert('RGB'))
            entry['modes']['baseline']={'wall_seconds':baseline_times[frame],'source':'saved production log; includes PNG write','gpu_seconds':None}
        for adaptive in ((True,) if args.compare_existing else (False,True)):
            mode='adaptive' if adaptive else 'baseline'
            mask=np.full((backend.height,backend.width),255,np.uint8)
            backend.replace(backend.active_mask,mask)
            controller=TileConvergence(backend.height,backend.width)
            budgets=np.full(mask.shape,256,np.uint16);checkpoints=[]
            def progress(done,total,elapsed):
                nonlocal mask
                status({'phase':'rendering','frame':frame,'sample':done,'samples':total,'completed_frames':len(results),'updated':time.time()})
                if done%32 or done==total:return
                image=backend.resolved(done)
                if adaptive:
                    next_mask=controller.update(image/255.,done)
                    budgets[(mask>0)&(next_mask==0)]=done
                    mask=next_mask;backend.replace(backend.active_mask,mask)
                checkpoints.append({'samples':done,'active_fraction':float((mask>0).mean())})
            gpu_start=backend.gpu_seconds;started=time.monotonic()
            image=backend.render(timestamp,256,progress)
            destination=args.output/'adaptive'/f'{frame:06d}.png' if adaptive else args.output/f'{timestamp:07.2f}-{mode}.png'
            temp=destination.with_suffix('.tmp');image.save(temp,format='PNG');temp.replace(destination)
            duration=time.monotonic()-started
            images[mode]=np.asarray(image)[:,:,:3]
            entry['modes'][mode]={'wall_seconds':duration,'gpu_seconds':backend.gpu_seconds-gpu_start,'checkpoints':checkpoints}
            if adaptive:
                Image.fromarray((budgets/256*255).astype(np.uint8)).save(args.output/f'{timestamp:07.2f}-sample-budget.png')
                entry['mean_sample_budget']=float(budgets.mean())
        entry['error']=image_error(images['baseline'],images['adaptive'])
        entry['speedup']=entry['modes']['baseline']['wall_seconds']/entry['modes']['adaptive']['wall_seconds']
        entry['numerical_gate_passed']=entry['error']['p99']<=2/255 and entry['error']['p999']<=8/255 and entry['error']['maximum']<=32/255
        residual=images['adaptive'].astype(float)-images['baseline'].astype(float)
        if previous_residual is not None:
            change=np.abs(residual-previous_residual)/255
            entry['temporal_residual_change']={'mean':float(change.mean()),'p99':float(np.quantile(change,.99))}
        previous_residual=residual
        entry['frame']=frame;entry['visual_acceptance']='pending';results.append(entry)
        (args.output/'report.json').write_text(json.dumps({'device':str(backend.device.name()),'source_hashes':hashes,'results':results,'production_changed':False,'setup_seconds':setup_seconds,'aggregate_speedup':sum(r['modes']['baseline']['wall_seconds'] for r in results)/sum(r['modes']['adaptive']['wall_seconds'] for r in results)},indent=2))
        print(json.dumps(entry),flush=True)
    if args.compare_existing:
        import imageio_ffmpeg
        ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg,'-y','-framerate','24','-i',str(args.compare_existing/'%06d.png'),'-framerate','24','-i',str(args.output/'adaptive/%06d.png'),'-filter_complex','[0:v][1:v]hstack=inputs=2[v]','-map','[v]','-frames:v',str(args.frames),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(args.output/'baseline-left-adaptive-right.mp4')],check=True,stdout=subprocess.DEVNULL,stderr=(args.output/'encode.log').open('w'))
    status({'phase':'comparison_ready','completed_frames':len(results),'visual_acceptance':'pending','updated':time.time()})

if __name__=='__main__':main()
