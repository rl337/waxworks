"""Standalone offscreen Metal scene backend. Native GPU validation pending.

This first reference-frame backend covers static geometry, animated grass,
materials, labels, shadows, environment capture and glass. Moving debris, rain and surface runoff are evaluated at each shutter sample.
All GPU paths still require image validation on an accessible device.
"""
from pathlib import Path
import io,struct,time
import numpy as np
from PIL import Image
from scene_package import ScenePackage
from build_shader import build

class MetalScene:
    def __init__(self, scene: ScenePackage, width=960, height=540, timeout=120):
        import Metal as M
        self.M=M;self.scene=scene;self.width=width;self.height=height;self.timeout=timeout;self.diagnostic=0
        self.device=M.MTLCreateSystemDefaultDevice()
        if self.device is None:raise RuntimeError('Metal device unavailable; run from normal Terminal. No fallback.')
        self.queue=self.device.newCommandQueue()
        options=M.MTLCompileOptions.alloc().init();options.setFastMathEnabled_(False)
        self.library,error=self.device.newLibraryWithSource_options_error_(build().read_text(),options,None)
        if self.library is None:raise RuntimeError(str(error))
        self.buffers=[self.buffer(scene.geometry[k].tobytes()) for k in ['positions','normals','colours','materials','motion']]
        for name,buffer in zip(['positions','normals','colours','materials','motion'],self.buffers):
            expected=scene.geometry[name].tobytes()
            actual=bytes(buffer.contents().as_buffer(len(expected)))
            if actual!=expected:raise RuntimeError('GPU buffer upload mismatch: '+name)
        self.pipeline=self.render_pipeline('scene_vertex','scene_fragment_opaque')
        self.glass_pipeline=self.render_pipeline('scene_vertex','scene_fragment')
        self.depth_pipeline=self.render_pipeline('scene_vertex','scene_fragment_opaque',writes=False)
        self.shadow_pipeline=self.render_pipeline('shadow_vertex','shadow_fragment',fmt=M.MTLPixelFormatRGBA8Unorm)
        self.less=self.depth_state(M.MTLCompareFunctionLess,True);self.equal=self.depth_state(M.MTLCompareFunctionEqual,False)
        from particles import Particles
        self.particles=Particles(scene)
        self.particle_pipeline=self.render_pipeline('particle_vertex','particle_fragment',blend=True)
        self.rain_pipeline=self.render_pipeline('rain_vertex','rain_fragment')
        self.transparent_depth=self.depth_state(M.MTLCompareFunctionLess,False)
        self.add=self.compute_pipeline('accumulate');self.resolve=self.compute_pipeline('resolve')
        self.sample=self.texture(width,height,M.MTLPixelFormatRGBA32Float)
        self.sum=self.texture(width,height,M.MTLPixelFormatRGBA32Float)
        self.depth=self.texture(width,height,M.MTLPixelFormatDepth32Float)
        self.output=self.device.newBufferWithLength_options_(width*height*4,M.MTLResourceStorageModeShared)
        nodes=self.upload(scene.nodes,M.MTLPixelFormatRGBA32Float)
        triangles=self.upload(scene.triangles,M.MTLPixelFormatRGBA32Float)
        import resvg_py
        labels=Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_path=str(scene.root/'label-atlas.svg')))).convert('RGBA')
        labels=np.asarray(labels)[::-1].copy()
        self.plants=self.texture(128,78,M.MTLPixelFormatRGBA8Unorm)
        self.shadow=self.texture(2048,2048,M.MTLPixelFormatRGBA8Unorm)
        self.shadow_depth=self.texture(2048,2048,M.MTLPixelFormatDepth32Float)
        self.environment=self.texture(256,256,M.MTLPixelFormatRGBA32Float,cube=True)
        # Separate dummy cube avoids binding the current render target for reads.
        self.empty_environment=self.texture(1,1,M.MTLPixelFormatRGBA32Float,cube=True)
        self.textures=[nodes,triangles,self.upload(labels,M.MTLPixelFormatRGBA8Unorm),self.plants,self.shadow,self.empty_environment]
        self.build_shadow();self.build_environment();self.textures[5]=self.environment

    def buffer(self,data):
        b=self.device.newBufferWithBytes_length_options_(data,len(data),self.M.MTLResourceStorageModeShared)
        if b is None:raise MemoryError('Metal buffer allocation failed')
        return b
    def texture(self,w,h,fmt,cube=False):
        M=self.M;d=M.MTLTextureDescriptor.alloc().init();d.setWidth_(w);d.setHeight_(h);d.setPixelFormat_(fmt)
        d.setTextureType_(M.MTLTextureTypeCube if cube else M.MTLTextureType2D)
        d.setStorageMode_(M.MTLStorageModePrivate if fmt==M.MTLPixelFormatDepth32Float else M.MTLStorageModeShared)
        d.setUsage_(M.MTLTextureUsageRenderTarget|M.MTLTextureUsageShaderRead|(0 if fmt==M.MTLPixelFormatDepth32Float else M.MTLTextureUsageShaderWrite))
        t=self.device.newTextureWithDescriptor_(d)
        if t is None:raise MemoryError('Metal texture allocation failed')
        return t
    def upload(self,array,fmt):
        t=self.texture(array.shape[1],array.shape[0],fmt);self.replace(t,array);return t
    def replace(self,t,array):
        a=np.ascontiguousarray(array);t.replaceRegion_mipmapLevel_withBytes_bytesPerRow_(self.M.MTLRegionMake2D(0,0,a.shape[1],a.shape[0]),0,a.tobytes(),a.strides[0])
    def render_pipeline(self,vertex,fragment,writes=True,fmt=None,blend=False):
        M=self.M;d=M.MTLRenderPipelineDescriptor.alloc().init();d.setVertexFunction_(self.library.newFunctionWithName_(vertex));d.setFragmentFunction_(self.library.newFunctionWithName_(fragment));d.setDepthAttachmentPixelFormat_(M.MTLPixelFormatDepth32Float)
        a=d.colorAttachments().objectAtIndexedSubscript_(0);a.setPixelFormat_(fmt or M.MTLPixelFormatRGBA32Float);a.setWriteMask_(M.MTLColorWriteMaskAll if writes else M.MTLColorWriteMaskNone)
        if blend:
            a.setBlendingEnabled_(True);a.setSourceRGBBlendFactor_(M.MTLBlendFactorSourceAlpha);a.setDestinationRGBBlendFactor_(M.MTLBlendFactorOneMinusSourceAlpha);a.setSourceAlphaBlendFactor_(M.MTLBlendFactorOne);a.setDestinationAlphaBlendFactor_(M.MTLBlendFactorOneMinusSourceAlpha)
        p,e=self.device.newRenderPipelineStateWithDescriptor_error_(d,None)
        if p is None:raise RuntimeError(str(e))
        return p
    def compute_pipeline(self,name):
        p,e=self.device.newComputePipelineStateWithFunction_error_(self.library.newFunctionWithName_(name),None)
        if p is None:raise RuntimeError(str(e))
        return p
    def depth_state(self,compare,write):
        d=self.M.MTLDepthStencilDescriptor.alloc().init();d.setDepthCompareFunction_(compare);d.setDepthWriteEnabled_(write);return self.device.newDepthStencilStateWithDescriptor_(d)
    def complete(self,command):
        M=self.M;command.commit();deadline=time.monotonic()+self.timeout
        while command.status() not in (M.MTLCommandBufferStatusCompleted,M.MTLCommandBufferStatusError):
            if time.monotonic()>deadline:raise TimeoutError('GPU command deadline exceeded')
            time.sleep(.001)
        if command.status()==M.MTLCommandBufferStatusError:raise RuntimeError(str(command.error()))
    def encoder(self,command,target,depth,slice=0,clear=(.1,.13,.15,1)):
        M=self.M;d=M.MTLRenderPassDescriptor.renderPassDescriptor();a=d.colorAttachments().objectAtIndexedSubscript_(0);a.setTexture_(target);a.setSlice_(slice);a.setLoadAction_(M.MTLLoadActionClear);a.setStoreAction_(M.MTLStoreActionStore);a.setClearColor_(M.MTLClearColorMake(*clear))
        a=d.depthAttachment();a.setTexture_(depth);a.setLoadAction_(M.MTLLoadActionClear);a.setStoreAction_(M.MTLStoreActionDontCare);a.setClearDepth_(1.)
        return command.renderCommandEncoderWithDescriptor_(d)
    def bind(self,e):
        for i,b in enumerate(self.buffers):e.setVertexBuffer_offset_atIndex_(b,0,i)
        for i,t in enumerate(self.textures):e.setFragmentTexture_atIndex_(t,i)
        e.setVertexTexture_atIndex_(self.plants,3)
        e.setCullMode_(self.M.MTLCullModeNone)
    @staticmethod
    def unit(v):return np.asarray(v)/np.linalg.norm(v)
    def params(self,c,time,offset=(0,0),jitter=(0,0),sample=0,stage=0,linear=1,size=None,basis=None):
        f=self.unit(np.asarray(c['target'])-c['eye']);r=self.unit(np.cross(f,[0,0,1]));u=np.cross(r,f)
        if basis is not None:r,u,f=basis
        meta=self.scene.optical;w=self.scene.weather[min(len(self.scene.weather)-1,int(time*4))]
        rows=[[*c['eye'],0],[*r,0],[*u,0],[*f,0],[c['lens'],c['focus_distance_m'],stage,linear],[*offset,*jitter],[w['wetness'],time,w['rate'],self.diagnostic],[*meta['nodes'],meta['node_count'],meta['label_base']],[*meta['triangles'],meta['label_count'],sample],[*(size or (self.width,self.height)),0,0]]
        return np.asarray(rows,dtype='<f4').tobytes()
    def draw(self,e,params,pipeline=None,depth=None):
        e.setRenderPipelineState_(pipeline or self.pipeline);e.setDepthStencilState_(depth or self.less)
        e.setVertexBytes_length_atIndex_(params,len(params),5);e.setFragmentBytes_length_atIndex_(params,len(params),5)
        e.drawPrimitives_vertexStart_vertexCount_(self.M.MTLPrimitiveTypeTriangle,0,self.scene.review['vertices'])
    def build_shadow(self):
        cmd=self.queue.commandBuffer();e=self.encoder(cmd,self.shadow,self.shadow_depth,clear=(1,1,1,1));self.bind(e);e.setRenderPipelineState_(self.shadow_pipeline);e.setDepthStencilState_(self.less);e.drawPrimitives_vertexStart_vertexCount_(self.M.MTLPrimitiveTypeTriangle,0,self.scene.review['vertices']);e.endEncoding();self.complete(cmd)
    def build_environment(self):
        c,plant,_=self.scene.sample(0);self.replace(self.plants,plant);depth=self.texture(256,256,self.M.MTLPixelFormatDepth32Float)
        dirs=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];ups=[[0,-1,0],[0,-1,0],[0,0,1],[0,0,-1],[0,-1,0],[0,-1,0]]
        c.update(eye=np.array([0,.7,.65]),target=np.array([1,.7,.65]),lens=18,focus_distance_m=1)
        for i,(f,u) in enumerate(zip(dirs,ups)):
            cmd=self.queue.commandBuffer();e=self.encoder(cmd,self.environment,depth,slice=i);self.bind(e);p=self.params(c,0,linear=0,size=(256,256),basis=(np.cross(f,u),u,f));self.draw(e,p);e.endEncoding();self.complete(cmd)
    def render(self,time_seconds,samples=256,progress=None):
        from sampling import optical_pattern
        M=self.M;pattern=optical_pattern(samples);start=time.monotonic()
        for i,p in enumerate(pattern):
            t=max(0,min(216-1/48,time_seconds-1/96))+p['time']/48
            c,plants,states=self.scene.sample(t);self.replace(self.plants,plants)
            radius=c['lens']/1000/(2*c['aperture_f_number']);offset=np.array(p['disk'])*radius;jitter=np.array(p['pixel'])*2/[self.width,self.height]
            cmd=self.queue.commandBuffer();e=self.encoder(cmd,self.sample,self.depth);self.bind(e)
            for stage,pipeline,depth in ([(0,self.pipeline,self.less)] if self.diagnostic and self.diagnostic!=4 else [(0,self.pipeline,self.less),(3,self.depth_pipeline,self.less),(1,self.glass_pipeline,self.equal)]):self.draw(e,self.params(c,t,offset,jitter,i,stage),pipeline,depth)
            particle_arrays,rain=self.particles.evaluate(t,c,states)
            retained=[]
            if len(rain) and not self.diagnostic:
                b=self.buffer(rain.tobytes());retained.append(b);e.setVertexBuffer_offset_atIndex_(b,0,0);e.setRenderPipelineState_(self.rain_pipeline);e.setDepthStencilState_(self.less);e.drawPrimitives_vertexStart_vertexCount_(M.MTLPrimitiveTypePoint,0,len(rain))
            for slot,array in enumerate(particle_arrays):
                b=self.buffer(array.tobytes());retained.append(b);e.setVertexBuffer_offset_atIndex_(b,0,slot)
            e.setRenderPipelineState_(self.particle_pipeline);e.setDepthStencilState_(self.transparent_depth);e.drawPrimitives_vertexStart_vertexCount_(M.MTLPrimitiveTypeTriangle,0,0 if self.diagnostic else len(particle_arrays[0]))
            e.endEncoding();e=cmd.computeCommandEncoder();e.setComputePipelineState_(self.add);e.setTexture_atIndex_(self.sample,0);e.setTexture_atIndex_(self.sum,1);e.setBytes_length_atIndex_(struct.pack('<I',i),4,0);e.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(self.width,self.height,1),M.MTLSizeMake(8,8,1));e.endEncoding();self.complete(cmd)
            if progress:progress(i+1,samples,time.monotonic()-start)
        cmd=self.queue.commandBuffer();e=cmd.computeCommandEncoder();e.setComputePipelineState_(self.resolve);e.setTexture_atIndex_(self.sum,0);e.setBuffer_offset_atIndex_(self.output,0,0);e.setBytes_length_atIndex_(struct.pack('<I',samples),4,1);e.dispatchThreads_threadsPerThreadgroup_(M.MTLSizeMake(self.width,self.height,1),M.MTLSizeMake(8,8,1));e.endEncoding();self.complete(cmd)
        return Image.frombytes('RGBA',(self.width,self.height),bytes(self.output.contents().as_buffer(self.width*self.height*4)))
