"""Isolated paired Metal adaptive-sampling study. Never writes production sources.

Run from Terminal with GPU access, preferably after the active film completes.
Produces baseline/adaptive PNG pairs, tile budgets, GPU time and error reports.
No automatic changes to the production render or quality settings.
"""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import argparse, fcntl, hashlib, importlib, json, os, re, shutil, struct, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from convergence import TileConvergence,image_error
from shader_options import hardware_intersections,surface_cache
from gpu_shader import extend
from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector

HERE=Path(__file__).resolve().parent
PRODUCTION=HERE.parent/'native'
CORE=repo_root()/'src/waxworks/production'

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
    parser.add_argument('--selected-frames',type=int,nargs='+')
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--render-sequence',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--smoke-test',action='store_true')
    parser.add_argument('--stop-after-frames',type=int)
    parser.add_argument('--stop-after-samples',type=int)
    parser.add_argument('--sequence-frames',type=int,default=5184)
    parser.add_argument('--deadline-seconds',type=float,default=21600)
    parser.add_argument('--audio',type=Path,default=ProductionManager(ProductionWorkspace(repo_root())).build_path('riverbed-resonance','handoff-v5-camera/master.wav'))
    parser.add_argument('--profile-passes',action='store_true')
    parser.add_argument('--validation-references',type=Path)
    parser.add_argument('--matched-baseline',type=Path)
    parser.add_argument('--times',type=float,nargs='+',default=[0,8,64,100,212])
    parser.add_argument('--compile-only',action='store_true')
    parser.add_argument('--compare-existing',type=Path)
    parser.add_argument('--baseline-log',type=Path)
    parser.add_argument('--frames',type=int,default=85)
    parser.add_argument('--frame-indices',type=int,nargs='+')
    parser.add_argument('--comparison-images',type=Path)
    parser.add_argument('--samples',type=int,choices=[128,256],default=256)
    parser.add_argument('--no-adaptive',action='store_true')
    parser.add_argument('--tile',type=int,choices=[1,2,4,8],default=8)
    parser.add_argument('--halo',type=int,choices=[0,1],default=1)
    parser.add_argument('--minimum',type=int,choices=[64,96,128],default=128)
    parser.add_argument('--hardware-rays',action='store_true')
    parser.add_argument('--surface-cache',action='store_true')
    parser.add_argument('--cache-size',type=int,choices=[1024,2048,4096],default=2048)
    parser.add_argument('--draw-lists',action='store_true')
    parser.add_argument('--fast-rays',action='store_true')
    parser.add_argument('--gpu-adaptive',action='store_true')
    parser.add_argument('--gpu-debris',action='store_true')
    parser.add_argument('--inflight',type=int,choices=[1,2,3],default=3)
    parser.add_argument('--glass-paths',type=int,choices=[1,2],default=2)
    parser.add_argument('--motion-samples',type=int,choices=[16,32,64,128,256])
    args=parser.parse_args()
    if args.fast_rays:args.hardware_rays=True
    if args.gpu_adaptive and args.no_adaptive:parser.error("GPU adaptive and no-adaptive are mutually exclusive")
    if args.motion_samples and args.motion_samples>args.samples:parser.error("Motion samples cannot exceed aperture samples")
    if args.benchmark and not args.selected_frames:
        parser.error('--benchmark requires --selected-frames')
    if args.selected_frames:
        if args.render_sequence or args.compile_only or args.compare_existing or args.samples!=128 or not args.no_adaptive:
            parser.error('Selected frames require standalone fixed Normal/128')
    elif not args.compile_only and not args.compare_existing:parser.error('Experimental variants require --compare-existing for an unchanged baseline')
    if not 1<=args.sequence_frames<=5184 or not 0<args.deadline_seconds<=604800:parser.error('Invalid frame range or deadline')
    if args.smoke_test and (not args.render_sequence or args.sequence_frames>24):parser.error('Smoke test is limited to 24 delivery frames')
    if args.resume and not args.render_sequence:parser.error('Resume is only supported for frame sequences')
    if args.output.exists() and not args.resume:parser.error('Use a new output directory or explicit --resume')
    if args.resume and not (args.output/'checkpoint/checkpoint.json').is_file():parser.error('No verified checkpoint to resume')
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
        if args.frame_indices:
            if any(not 0<=f<5184 for f in args.frame_indices) or not args.comparison_images:parser.error('Frame indices need matching comparison images and range 0..5183')
            args.times=[frame/24 for frame in args.frame_indices]
            timing_file=args.comparison_images.parent/'timings.jsonl'
            baseline_times={int(r['frame']):float(r['seconds']) for r in map(json.loads,timing_file.read_text().splitlines())}
    args.output.mkdir(parents=True,exist_ok=args.resume)
    lock=(args.output/'writer.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:parser.error('Another writer owns this render')
    if args.resume:
        # Compare all inputs before replacing snapshots or touching complete frames.
        saved=json.loads((args.output/'checkpoint/checkpoint.json').read_text())['identity']['source_hashes']
        current={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PRODUCTION.iterdir() if p.suffix in ('.py','.metal')}
        current.update({'experiment/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.iterdir() if p.suffix in ('.py','.metal')})
        current.update({'core/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in CORE.glob('*.py')})
        if current!=saved:parser.error('Renderer sources differ from checkpoint')
        shutil.rmtree(args.output/'native-snapshot');shutil.rmtree(args.output/'implementation')
    snapshot_dir=args.output/'native-snapshot';hashes=snapshot(snapshot_dir)
    implementation=args.output/'implementation';implementation.mkdir()
    for file in HERE.iterdir():
        if file.suffix in ('.py','.metal'):
            shutil.copy2(file,implementation/file.name)
            hashes['experiment/'+file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
    hashes.update({'core/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in CORE.glob('*.py')})
    particles=snapshot_dir/'particles.py'
    code=particles.read_text().replace('def evaluate(self,t,c,states):','def evaluate(self,t,c,states,include_debris=True):').replace('zip(states,self.meshes):','zip(states,self.meshes if include_debris else ()):')
    code=code.replace("[np.concatenate(x).astype('<f4') for x in [vertices,normals,colours]]","[np.concatenate(x).astype('<f4') if x else np.empty((0,width),dtype='<f4') for x,width in zip([vertices,normals,colours],[3,3,4])]")
    particles.write_text(code)
    sys.path.insert(0,str(snapshot_dir))
    builder=importlib.import_module('build_shader');builder.SCENE=HERE.parent
    original_build=builder.build
    def build():
        path=instrument_shader(original_build());source=path.read_text()
        if args.hardware_rays:source=hardware_intersections(source)
        if args.surface_cache:source=surface_cache(source)
        path.write_text(extend(source,args));return path
    builder.build=build
    shader=build()
    if args.compile_only:
        subprocess.run(['xcrun','metal','-fmodules-cache-path=/tmp/waxworks-metal-study-modules','-c',str(shader),'-o',str(args.output/'study.air')],check=True)
        print('Experimental shader compiled; no GPU execution performed.');return
    module=importlib.import_module('metal_scene')
    package=importlib.import_module('scene_package').ScenePackage(Path('build/scenes/rain_cave'))

    class StudyScene(module.MetalScene):
        def __init__(self,*a,**kw):
            self.active_mask=None;self.gpu_seconds=0;self.acceleration=None;self.cache_textures=None
            super().__init__(*a,**kw)
        def bind(self,encoder):
            super().bind(encoder)
            if self.active_mask is None:
                self.active_mask=self.upload(np.full((self.height,self.width),255,np.uint8),self.M.MTLPixelFormatR8Unorm)
            encoder.setFragmentTexture_atIndex_(self.active_mask,6)
            if args.hardware_rays:
                if self.acceleration is None:self.build_acceleration()
                encoder.setFragmentAccelerationStructure_atBufferIndex_(self.acceleration,7)
            if args.surface_cache:
                if self.cache_textures is None:self.bake_properties()
                for slot,texture in enumerate(self.cache_textures,7):encoder.setFragmentTexture_atIndex_(texture,slot)
                encoder.setFragmentBytes_length_atIndex_(self.cache_domains,len(self.cache_domains),8)
        def build_acceleration(self):
            M=self.M
            if not self.device.supportsRaytracing() or not self.device.supportsRaytracingFromRender():
                raise RuntimeError('Native ray tracing from fragment shaders is unsupported; no fallback')
            count=self.scene.optical['triangle_count']
            records=np.asarray(self.scene.triangles).reshape(-1,4)[:count*7].reshape(count,7,4)
            vertices=np.ascontiguousarray(records[:,:3,:3],dtype=np.float32)
            self.ray_vertices=self.buffer(vertices.tobytes())
            geometry=M.MTLAccelerationStructureTriangleGeometryDescriptor.descriptor()
            geometry.setVertexBuffer_(self.ray_vertices);geometry.setVertexStride_(12)
            geometry.setVertexFormat_(M.MTLAttributeFormatFloat3)
            geometry.setTriangleCount_(count);geometry.setOpaque_(True)
            descriptor=M.MTLPrimitiveAccelerationStructureDescriptor.descriptor();descriptor.setGeometryDescriptors_([geometry])
            sizes=self.device.accelerationStructureSizesWithDescriptor_(descriptor)
            self.acceleration=self.device.newAccelerationStructureWithSize_(sizes.accelerationStructureSize)
            scratch=self.device.newBufferWithLength_options_(sizes.buildScratchBufferSize,M.MTLResourceStorageModePrivate)
            if self.acceleration is None or scratch is None:raise MemoryError('Acceleration structure allocation failed')
            command=self.queue.commandBuffer();encoder=command.accelerationStructureCommandEncoder()
            encoder.buildAccelerationStructure_descriptor_scratchBuffer_scratchBufferOffset_(self.acceleration,descriptor,scratch,0)
            encoder.endEncoding();self.complete(command)
            # Probe both sides of triangle centres plus camera-directed rays.
            selected=vertices[np.linspace(0,count-1,min(1024,count),dtype=int)]
            centres=selected.mean(axis=1);normals=np.cross(selected[:,1]-selected[:,0],selected[:,2]-selected[:,0])
            lengths=np.linalg.norm(normals,axis=1);centres=centres[lengths>1e-10];normals=normals[lengths>1e-10]/lengths[lengths>1e-10,None]
            eye=np.asarray(self.scene.cameras[0]['eye']);toward=centres-eye;toward/=np.linalg.norm(toward,axis=1)[:,None]
            rays=np.concatenate([np.stack([centres+normals*.05,-normals],axis=1),np.stack([centres-normals*.05,normals],axis=1),np.stack([np.broadcast_to(eye,centres.shape),toward],axis=1)])
            rays=np.ascontiguousarray(rays,dtype=np.float32);number=len(rays)
            input_buffer=self.buffer(rays.tobytes());output=self.device.newBufferWithLength_options_(number*32,M.MTLResourceStorageModeShared)
            metadata=np.asarray([[*self.scene.optical['nodes'],self.scene.optical['node_count'],number],[*self.scene.optical['triangles'],0,0]],dtype=np.float32).tobytes()
            command=self.queue.commandBuffer();encoder=command.computeCommandEncoder();encoder.setComputePipelineState_(self.compute_pipeline('compare_ray_intersections'))
            encoder.setBuffer_offset_atIndex_(input_buffer,0,0);encoder.setBuffer_offset_atIndex_(output,0,1);encoder.setBytes_length_atIndex_(metadata,len(metadata),2)
            encoder.setAccelerationStructure_atBufferIndex_(self.acceleration,7)
            if args.fast_rays:encoder.setBuffer_offset_atIndex_(self.ambiguity_buffer,0,9)
            encoder.setTexture_atIndex_(self.textures[0],0);encoder.setTexture_atIndex_(self.textures[1],1)
            encoder.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(number,1,1),M.MTLSizeMake(64,1,1));encoder.endEncoding();self.complete(command)
            comparisons=np.frombuffer(bytes(output.contents().as_buffer(number*32)),dtype=np.float32).reshape(number,2,4)
            values=comparisons[:,0];raw=comparisons[:,1]
            np.savez(args.output/'ray-parity-details.npz',rays=rays,refined_errors=values,native_errors=raw)
            report={'rays':number,'hit_mismatches':int(values[:,0].sum()),'max_distance_error_m':float(values[:,1].max()),'max_normal_error':float(values[:,2].max()),'max_material_error':float(values[:,3].max()),'finite':bool(np.isfinite(values).all())}
            report['native_only']={'hit_mismatches':int(raw[:,0].sum()),'max_distance_error_m':float(raw[:,1].max()),'max_normal_error':float(raw[:,2].max()),'max_material_error':float(raw[:,3].max())}
            report['failing_ray_indices']=np.flatnonzero((values[:,0]!=0)|(values[:,1]>=1e-4)|(values[:,2]>=.01)|(values[:,3]>=1e-4)).tolist()
            report['passed']=report['finite'] and report['hit_mismatches']==0 and report['max_distance_error_m']<1e-4 and report['max_normal_error']<.01 and report['max_material_error']<1e-4
            (args.output/'ray-parity.json').write_text(json.dumps(report,indent=2))
            if not report['passed']:raise RuntimeError('Hardware/software ray parity failed; inspect ray-parity.json before rendering')
        def bake_properties(self):
            M=self.M;domains=[]
            positions=np.asarray(self.scene.geometry['positions']);kinds=np.asarray(self.scene.geometry['materials'])[:,2]
            for low,high in ((.5,1.5),(5.5,6.5)):
                points=positions[(kinds>low)&(kinds<high),:2]
                if not len(points):raise ValueError('Missing surface cache geometry')
                lower=points.min(axis=0)-.01;upper=points.max(axis=0)+.01
                domains.append([*lower,*(upper-lower)])
            self.cache_domains=np.asarray(domains,dtype=np.float32).tobytes()
            self.cache_textures=[self.texture(args.cache_size,args.cache_size,M.MTLPixelFormatRGBA32Float) for _ in range(2)]
            pipeline=self.compute_pipeline('bake_surface_properties')
            command=self.queue.commandBuffer();encoder=command.computeCommandEncoder();encoder.setComputePipelineState_(pipeline)
            for slot,texture in enumerate(self.cache_textures):encoder.setTexture_atIndex_(texture,slot)
            encoder.setBytes_length_atIndex_(self.cache_domains,len(self.cache_domains),0)
            encoder.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(args.cache_size,args.cache_size,1),M.MTLSizeMake(8,8,1))
            encoder.endEncoding();self.complete(command)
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
    graph=build_injector().inject(ProjectConfigs).injector('riverbed-resonance')
    factory=graph.inject(TimelineRenderer)
    setup_start=time.monotonic();backend=factory.create(StudyScene,args,package);setup_seconds=time.monotonic()-setup_start
    if args.selected_frames:
        from sequence import selected_frames
        selected_frames(backend,args,hashes)
        return
    if args.render_sequence:
        from sequence import render_sequence
        render_sequence(backend,args,hashes)
        return
    results=[];previous_residual=None
    (args.output/'adaptive').mkdir()
    def status(data):
        temp=args.output/'status.tmp';temp.write_text(json.dumps(data,indent=2));temp.replace(args.output/'status.json')
    for timestamp in args.times:
        entry={'time':timestamp,'modes':{}}
        images={};frame=round(timestamp*24)
        if args.compare_existing:
            images['baseline']=np.asarray(Image.open((args.comparison_images or args.compare_existing)/f'{frame:06d}.png').convert('RGB'))
            entry['modes']['baseline']={'wall_seconds':baseline_times[frame],'source':'saved production log; includes PNG write','gpu_seconds':None}
        for adaptive in ((True,) if args.compare_existing else (False,True)):
            mode='adaptive' if adaptive else 'baseline'
            mask=np.full((backend.height,backend.width),255,np.uint8)
            backend.replace(backend.active_mask,mask)
            controller=TileConvergence(backend.height,backend.width,tile=args.tile,minimum=args.minimum,halo=args.halo)
            sample_count=args.samples if adaptive else 256
            budgets=np.full(mask.shape,sample_count,np.uint16);checkpoints=[]
            def progress(done,total,elapsed):
                nonlocal mask
                status({'phase':'rendering','frame':frame,'sample':done,'samples':total,'completed_frames':len(results),'updated':time.time()})
                return  # GPU convergence; no per-checkpoint CPU readback or mask writes.
            gpu_start=backend.gpu_seconds;started=time.monotonic()
            image=backend.render(timestamp,sample_count,progress)
            destination=args.output/'adaptive'/f'{frame:06d}.png' if adaptive else args.output/f'{timestamp:07.2f}-{mode}.png'
            temp=destination.with_suffix('.tmp');image.save(temp,format='PNG');temp.replace(destination)
            duration=time.monotonic()-started
            budgets=backend.sample_counts
            images[mode]=np.asarray(image)[:,:,:3]
            entry['modes'][mode]={'wall_seconds':duration,'gpu_seconds':backend.gpu_seconds-gpu_start,'checkpoints':checkpoints,'stages':backend.frame_metrics}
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
        (args.output/'report.json').write_text(json.dumps({'device':str(backend.device.name()),'source_hashes':hashes,'results':results,'production_changed':False,'setup_seconds':setup_seconds,'options':{k:v for k,v in vars(args).items() if not isinstance(v,Path)},'aggregate_speedup':sum(r['modes']['baseline']['wall_seconds'] for r in results)/sum(r['modes']['adaptive']['wall_seconds'] for r in results)},indent=2))
        print(json.dumps(entry),flush=True)
    if args.compare_existing and not args.frame_indices:
        import imageio_ffmpeg
        ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg,'-y','-framerate','24','-i',str(args.compare_existing/'%06d.png'),'-framerate','24','-i',str(args.output/'adaptive/%06d.png'),'-filter_complex','[0:v][1:v]hstack=inputs=2[v]','-map','[v]','-frames:v',str(args.frames),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(args.output/'baseline-left-adaptive-right.mp4')],check=True,stdout=subprocess.DEVNULL,stderr=(args.output/'encode.log').open('w'))
    status({'phase':'comparison_ready','completed_frames':len(results),'visual_acceptance':'pending','updated':time.time()})

if __name__=='__main__':main()
