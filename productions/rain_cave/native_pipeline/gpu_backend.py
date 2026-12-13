"""Opt-in GPU orchestration with per-slot lifetime and image-equivalent pass lists."""
import struct,time
from collections import deque
import numpy as np
from PIL import Image
from preparation import ambiguity_flags,pass_indices


def optimized_backend(Base,args):
    class GpuPipeline(Base):
        def __init__(self,*pos,**kw):
            self.indices=None;self.ambiguity_buffer=None;self.optimization_timings={}
            super().__init__(*pos,**kw)
            M=self.M
            self.slots=[{'plants':self.texture(128,78,M.MTLPixelFormatRGBA8Unorm),'buffers':{}} for _ in range(args.inflight)]
            self.add=self.compute_pipeline('pipeline_accumulate')
            self.history=self.texture(self.width,self.height,M.MTLPixelFormatRGBA32Float)
            self.errors=self.texture(self.width,self.height,M.MTLPixelFormatR32Float)
            self.streak=self.texture((self.width+args.tile-1)//args.tile,(self.height+args.tile-1)//args.tile,M.MTLPixelFormatR32Float)
            self.history_pipeline=self.compute_pipeline('pipeline_history');self.tile_pipeline=self.compute_pipeline('pipeline_tiles');self.mask_pipeline=self.compute_pipeline('pipeline_mask')
            self.count_pipeline=self.compute_pipeline('pipeline_counts');self.count_buffer=self.device.newBufferWithLength_options_(self.width*self.height*4,M.MTLResourceStorageModeShared)
            if args.gpu_debris:self.prepare_debris()
        def params(self,*pos,**kw):
            data=np.frombuffer(super().params(*pos,**kw),dtype=np.float32).copy().reshape(-1,4)
            data[9,2]=args.glass_paths
            return data.tobytes()
        def build_acceleration(self):
            if args.fast_rays and self.ambiguity_buffer is None:
                started=time.monotonic();count=self.scene.optical['triangle_count']
                records=np.asarray(self.scene.triangles).reshape(-1,4)[:count*7].reshape(count,7,4)
                flags=ambiguity_flags(records,self.scene.nodes,self.scene.optical['node_count'])
                self.ambiguity_buffer=self.buffer(flags.tobytes())
                self.optimization_timings.update(ambiguity_build_seconds=time.monotonic()-started,ambiguous_triangle_fraction=float(flags.mean()))
            super().build_acceleration()
        def bind(self,encoder):
            super().bind(encoder)
            if args.fast_rays:encoder.setFragmentBuffer_offset_atIndex_(self.ambiguity_buffer,0,9)
        def prepare_lists(self):
            if self.indices is None:
                started=time.monotonic();lists=pass_indices(self.scene.geometry['materials'])
                self.indices={k:(self.buffer(v.tobytes()),len(v)) for k,v in lists.items()}
                self.optimization_timings.update(pass_list_seconds=time.monotonic()-started,pass_vertices={k:v[1] for k,v in self.indices.items()})
        def indexed(self,encoder,key):
            self.prepare_lists();buffer,count=self.indices[key]
            if count:encoder.drawIndexedPrimitives_indexCount_indexType_indexBuffer_indexBufferOffset_(self.M.MTLPrimitiveTypeTriangle,count,self.M.MTLIndexTypeUInt32,buffer,0)
        def draw(self,encoder,params,pipeline=None,depth=None):
            stage=np.frombuffer(params,dtype=np.float32)[18]
            if not args.draw_lists or stage<.5:return super().draw(encoder,params,pipeline,depth)
            encoder.setRenderPipelineState_(pipeline or self.pipeline);encoder.setDepthStencilState_(depth or self.less)
            encoder.setVertexBytes_length_atIndex_(params,len(params),5);encoder.setFragmentBytes_length_atIndex_(params,len(params),5)
            self.indexed(encoder,'glass')
        def build_shadow(self):
            if not args.draw_lists:return super().build_shadow()
            command=self.queue.commandBuffer();encoder=self.encoder(command,self.shadow,self.shadow_depth,clear=(1,1,1,1));self.bind(encoder)
            encoder.setRenderPipelineState_(self.shadow_pipeline);encoder.setDepthStencilState_(self.less);self.indexed(encoder,'shadow');encoder.endEncoding();self.complete(command)
        def prepare_debris(self):
            started=time.monotonic();p=[];n=[];c=[];owner=[]
            for i,(vertices,normals,tones,alpha,particle) in enumerate(self.particles.meshes):
                p.append(vertices);n.append(normals)
                c.append(np.column_stack([tones[:,None]*particle['colour'],alpha*particle['opacity']]))
                owner.append(np.tile([i,int(particle['kind']=='dust')],(len(vertices),1)))
            self.debris_vertices=sum(len(v) for v in p)
            self.debris_buffers=[self.buffer(np.concatenate(v).astype(dtype).tobytes()) for v,dtype in [(p,'<f4'),(n,'<f4'),(c,'<f4'),(owner,'<u4')]]
            self.debris_states=self.buffer(np.asarray(self.scene.debris_frames).tobytes())
            self.debris_metadata=np.asarray([self.scene.debris['fps'],self.scene.debris['frames'],self.scene.debris['count'],0],dtype='<f4').tobytes()
            self.debris_pipeline=self.render_pipeline('debris_vertex','particle_fragment',blend=True)
            self.optimization_timings.update(debris_upload_seconds=time.monotonic()-started,debris_cache_bytes=int(self.scene.debris_frames.nbytes))
        def reusable(self,slot,name,array):
            data=np.ascontiguousarray(array).view(np.uint8).ravel();size=data.nbytes
            if not size:return None
            old=slot['buffers'].get(name)
            if old is None or old[1]<size:
                capacity=1<<(size-1).bit_length();buffer=self.device.newBufferWithLength_options_(capacity,self.M.MTLResourceStorageModeShared)
                if buffer is None:raise MemoryError('Persistent staging allocation failed')
                slot['buffers'][name]=(buffer,capacity)
            buffer=slot['buffers'][name][0]
            np.frombuffer(buffer.contents().as_buffer(size),dtype=np.uint8)[:]=data
            return buffer
        def dispatch(self,command,pipeline,textures,settings=None,size=None):
            M=self.M;encoder=command.computeCommandEncoder();encoder.setComputePipelineState_(pipeline)
            for i,texture in enumerate(textures):encoder.setTexture_atIndex_(texture,i)
            if settings is not None:encoder.setBytes_length_atIndex_(settings,len(settings),0)
            w,h=size or (self.width,self.height)
            encoder.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(w,h,1),M.MTLSizeMake(8,8,1));encoder.endEncoding()
        def render(self,time_seconds,samples=128,progress=None):
            from sampling import optical_pattern
            M=self.M;pattern=optical_pattern(samples);motion=optical_pattern(args.motion_samples) if args.motion_samples else None
            pending=deque();start=time.monotonic();cpu_prepare=0.;gpu_wait=0.;submitted=0
            gpu_start=self.gpu_seconds;pass_times={};profile=getattr(args,"profile_passes",False)
            def measured(command,name):
                self.complete(command)
                pass_times[name]=pass_times.get(name,0.)+max(0.,command.GPUEndTime()-command.GPUStartTime())
            def continued():
                command=self.queue.commandBuffer();d=M.MTLRenderPassDescriptor.renderPassDescriptor()
                a=d.colorAttachments().objectAtIndexedSubscript_(0);a.setTexture_(self.sample);a.setLoadAction_(M.MTLLoadActionLoad);a.setStoreAction_(M.MTLStoreActionStore)
                a=d.depthAttachment();a.setTexture_(self.depth);a.setLoadAction_(M.MTLLoadActionLoad);a.setStoreAction_(M.MTLStoreActionStore)
                encoder=command.renderCommandEncoderWithDescriptor_(d);self.bind(encoder)
                return command,encoder
            self.replace(self.active_mask,np.full((self.height,self.width),255,np.uint8))
            def finish():
                nonlocal gpu_wait
                command,number,issued=pending.popleft();waiting=time.monotonic()
                while command.status() not in (M.MTLCommandBufferStatusCompleted,M.MTLCommandBufferStatusError):
                    if time.monotonic()-issued>self.timeout:
                        command.waitUntilCompleted()  # Retain this command and its slot until drained.
                        raise TimeoutError('GPU sample deadline exceeded; submitted work drained')
                    time.sleep(.001)
                gpu_wait+=time.monotonic()-waiting
                if command.status()==M.MTLCommandBufferStatusError:raise RuntimeError(str(command.error()))
                self.gpu_seconds+=max(0.,command.GPUEndTime()-command.GPUStartTime())
                if progress:progress(number,samples,time.monotonic()-start)
            try:
                for i,p in enumerate(pattern):
                    if len(pending)>=len(self.slots):finish()
                    slot=self.slots[i%len(self.slots)];prepare_start=time.monotonic()
                    shutter=motion[i%len(motion)]['time'] if motion else p['time']
                    t=max(0,min(216-1/48,time_seconds-1/96))+shutter/48
                    camera,plants,states=self.scene.sample(t)
                    self.plants=slot['plants'];self.textures[3]=self.plants;self.replace(self.plants,plants)
                    radius=camera['lens']/1000/(2*camera['aperture_f_number']);offset=np.asarray(p['disk'])*radius;jitter=np.asarray(p['pixel'])*2/[self.width,self.height]
                    arrays,rain=self.particles.evaluate(t,camera,states,include_debris=not args.gpu_debris)
                    rain_buffer=self.reusable(slot,'rain',rain)
                    particle_buffers=[self.reusable(slot,'particle'+str(j),a) for j,a in enumerate(arrays)]
                    cpu_prepare+=time.monotonic()-prepare_start
                    command=self.queue.commandBuffer()
                    if profile:
                        d=M.MTLRenderPassDescriptor.renderPassDescriptor()
                        a=d.colorAttachments().objectAtIndexedSubscript_(0);a.setTexture_(self.sample);a.setLoadAction_(M.MTLLoadActionClear);a.setStoreAction_(M.MTLStoreActionStore);a.setClearColor_(M.MTLClearColorMake(.1,.13,.15,1))
                        a=d.depthAttachment();a.setTexture_(self.depth);a.setLoadAction_(M.MTLLoadActionClear);a.setStoreAction_(M.MTLStoreActionStore);a.setClearDepth_(1.)
                        encoder=command.renderCommandEncoderWithDescriptor_(d)
                    else:encoder=self.encoder(command,self.sample,self.depth)
                    self.bind(encoder)
                    for stage,pipeline,depth in [(0,self.pipeline,self.less),(3,self.depth_pipeline,self.less),(1,self.glass_pipeline,self.equal)]:
                        self.draw(encoder,self.params(camera,t,offset,jitter,i,stage),pipeline,depth)
                        if profile:
                            encoder.endEncoding();measured(command,{0:'opaque',3:'glass_depth',1:'glass_shading'}[stage])
                            command,encoder=continued()
                            params=self.params(camera,t,offset,jitter,i,stage)
                            encoder.setVertexBytes_length_atIndex_(params,len(params),5);encoder.setFragmentBytes_length_atIndex_(params,len(params),5)
                    if len(rain):
                        encoder.setVertexBuffer_offset_atIndex_(rain_buffer,0,0);encoder.setRenderPipelineState_(self.rain_pipeline);encoder.setDepthStencilState_(self.less)
                        encoder.drawPrimitives_vertexStart_vertexCount_(M.MTLPrimitiveTypePoint,0,len(rain))
                    encoder.setDepthStencilState_(self.transparent_depth)
                    if args.gpu_debris:
                        for j,buffer in enumerate(self.debris_buffers):encoder.setVertexBuffer_offset_atIndex_(buffer,0,j)
                        encoder.setVertexBuffer_offset_atIndex_(self.debris_states,0,6);encoder.setVertexBytes_length_atIndex_(self.debris_metadata,len(self.debris_metadata),7)
                        encoder.setRenderPipelineState_(self.debris_pipeline);encoder.drawPrimitives_vertexStart_vertexCount_(M.MTLPrimitiveTypeTriangle,0,self.debris_vertices)
                    if len(arrays[0]):
                        for j,buffer in enumerate(particle_buffers):encoder.setVertexBuffer_offset_atIndex_(buffer,0,j)
                        encoder.setRenderPipelineState_(self.particle_pipeline);encoder.drawPrimitives_vertexStart_vertexCount_(M.MTLPrimitiveTypeTriangle,0,len(arrays[0]))
                    encoder.endEncoding()
                    if profile:
                        measured(command,'particles');command=self.queue.commandBuffer()
                    self.dispatch(command,self.add,[self.sample,self.sum,self.active_mask],struct.pack('<I',i))
                    done=i+1
                    if args.gpu_adaptive and done%32==0 and done<samples:
                        settings=struct.pack('<4I',args.tile,done,args.minimum,args.halo)
                        self.dispatch(command,self.history_pipeline,[self.sum,self.history,self.errors],struct.pack('<I',done))
                        self.dispatch(command,self.tile_pipeline,[self.errors,self.streak],settings,size=(self.streak.width(),self.streak.height()))
                        self.dispatch(command,self.mask_pipeline,[self.streak,self.active_mask],settings)
                    # Same queue and tracked resources order accumulation across submissions.
                    if profile:
                        measured(command,'accumulation_and_convergence')
                        if progress:progress(done,samples,time.monotonic()-start)
                    else:
                        issued=time.monotonic();command.commit();pending.append((command,done,issued))
                    submitted+=1
                while pending:finish()
            except BaseException:
                # Never release ring buffers while any previously submitted GPU work uses them.
                while pending:
                    try:finish()
                    except BaseException:pass
                raise
            resolve_start=self.gpu_seconds;read_start=time.monotonic()
            image=self.resolved(samples)
            resolve_readback=time.monotonic()-read_start;pass_times["resolve"]=self.gpu_seconds-resolve_start
            if args.gpu_adaptive:
                command=self.queue.commandBuffer();encoder=command.computeCommandEncoder();encoder.setComputePipelineState_(self.count_pipeline)
                encoder.setTexture_atIndex_(self.sum,0);encoder.setBuffer_offset_atIndex_(self.count_buffer,0,0)
                encoder.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(self.width,self.height,1),M.MTLSizeMake(8,8,1));encoder.endEncoding();self.complete(command)
                self.sample_counts=np.frombuffer(bytes(self.count_buffer.contents().as_buffer(self.width*self.height*4)),dtype=np.uint32).reshape(self.height,self.width)
            else:self.sample_counts=np.full((self.height,self.width),samples,np.uint32)
            self.frame_metrics={'gpu_completed_seconds':self.gpu_seconds-gpu_start,'resolve_and_readback_seconds':resolve_readback,'per_pass_gpu_seconds':pass_times if profile else None,'profiling_mode':'serialized-pass-command-buffers' if profile else 'normal','instrumentation_overhead':'measure against paired normal frames' if profile else None,'cpu_prepare_seconds':cpu_prepare,'gpu_wait_seconds':gpu_wait,'submitted_samples':submitted,'ring_slots':len(self.slots),'max_shared_buffer_bytes':sum(size for slot in self.slots for _,size in slot['buffers'].values()),'optimization_setup':self.optimization_timings,'device_allocated_bytes':int(self.device.currentAllocatedSize())}
            return Image.fromarray(np.dstack([image,np.full(image.shape[:2],255,np.uint8)]),'RGBA')
    return GpuPipeline
