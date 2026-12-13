// Per-pixel linear accumulation, convergence history and tile mask remain on GPU.
kernel void pipeline_accumulate(texture2d<float,access::read> sample [[texture(0)]],texture2d<float,access::read_write> sum [[texture(1)]],texture2d<float,access::read> active [[texture(2)]],constant uint &index [[buffer(0)]],uint2 p [[thread_position_in_grid]]){
 if(p.x>=sum.get_width()||p.y>=sum.get_height())return;
 float4 v=index==0?float4(0):sum.read(p);
 if(active.read(p).r>.5)v+=float4(sample.read(p).rgb,1.);
 sum.write(v,p);
}
kernel void pipeline_history(texture2d<float,access::read> sum [[texture(0)]],texture2d<float,access::read_write> history [[texture(1)]],texture2d<float,access::write> errors [[texture(2)]],constant uint &count [[buffer(0)]],uint2 p [[thread_position_in_grid]]){
 if(p.x>=sum.get_width()||p.y>=sum.get_height())return;
 float4 v=sum.read(p);float3 colour=v.rgb/max(v.a,1.);
 colour=pow(colour/(colour+.7),float3(1./2.2));
 float3 old=history.read(p).rgb;float delta=max(max(abs(colour.x-old.x),abs(colour.y-old.y)),abs(colour.z-old.z));
 errors.write(float4(count==32?1.:delta),p);history.write(float4(colour,1),p);
}
kernel void pipeline_tiles(texture2d<float,access::read> errors [[texture(0)]],texture2d<float,access::read_write> streak [[texture(1)]],constant uint4 &settings [[buffer(0)]],uint2 tile [[thread_position_in_grid]]){
 if(tile.x>=streak.get_width()||tile.y>=streak.get_height())return;
 float error=0.;for(uint y=0;y<settings.x;y++)for(uint x=0;x<settings.x;x++){
 uint2 p=tile*settings.x+uint2(x,y);if(p.x<errors.get_width()&&p.y<errors.get_height())error=max(error,errors.read(p).r);}
 float old=settings.y==32?0.:streak.read(tile).r;
 streak.write(float4(error<=1./255.?min(255.,old+1.):0.),tile);
}
kernel void pipeline_mask(texture2d<float,access::read> streak [[texture(0)]],texture2d<float,access::read_write> active [[texture(1)]],constant uint4 &settings [[buffer(0)]],uint2 p [[thread_position_in_grid]]){
 if(p.x>=active.get_width()||p.y>=active.get_height())return;
 if(settings.y<settings.z)return;
 int2 tile=int2(p/settings.x);bool noisy=false;
 for(int y=-int(settings.w);y<=int(settings.w);y++)for(int x=-int(settings.w);x<=int(settings.w);x++){
 int2 q=tile+int2(x,y);if(all(q>=0)&&q.x<int(streak.get_width())&&q.y<int(streak.get_height()))noisy|=streak.read(uint2(q)).r<2.;}
 if(!noisy)active.write(float4(0),p);
}
// Mesh topology/colour and the complete authored motion cache are uploaded once.
vertex ParticleOut debris_vertex(uint i [[vertex_id]],device const packed_float3 *p [[buffer(0)]],device const packed_float3 *n [[buffer(1)]],device const float4 *colour [[buffer(2)]],device const uint2 *owner [[buffer(3)]],constant Params &s [[buffer(5)]],device const float4 *states [[buffer(6)]],constant float4 &metadata [[buffer(7)]]){
 uint particle=owner[i].x;float frame=clamp(s.weather.y*metadata.x,0.,metadata.y-1.);uint a=uint(frame),b=min(a+1,uint(metadata.y)-1);
 uint ia=(a*uint(metadata.z)+particle)*2,ib=(b*uint(metadata.z)+particle)*2;
 float4 a0=states[ia],a1=states[ia+1],b0=states[ib],b1=states[ib+1];
 float u=a1.z==b1.z?fract(frame):0.;float4 v0=mix(a0,b0,u),v1=mix(a1,b1,u);
 float3 point=p[i],normal=n[i];
 if(owner[i].y!=0){point=s.lateral.xyz*point.x+s.up.xyz*point.y;normal=-s.forward.xyz;}
 else{
 float cx=cos(v0.w),sx=sin(v0.w),cy=cos(v1.x),sy=sin(v1.x),cz=cos(v1.y),sz=sin(v1.y);
 float3x3 rx=float3x3(float3(1,0,0),float3(0,cx,sx),float3(0,-sx,cx));
 float3x3 ry=float3x3(float3(cy,0,-sy),float3(0,1,0),float3(sy,0,cy));
 float3x3 rz=float3x3(float3(cz,sz,0),float3(-sz,cz,0),float3(0,0,1));
 point=rz*ry*rx*point;normal=rz*ry*rx*normal;
 }
 ParticleOut o;o.position=project_particle(point+v0.xyz,s);o.normal=normal;o.colour=float4(colour[i].rgb,colour[i].a*min(1.,v1.w*2.));return o;
}
kernel void pipeline_counts(texture2d<float,access::read> sum [[texture(0)]],device uint *counts [[buffer(0)]],uint2 p [[thread_position_in_grid]]){
 if(p.x<sum.get_width()&&p.y<sum.get_height())counts[p.y*sum.get_width()+p.x]=uint(sum.read(p).a);
}
