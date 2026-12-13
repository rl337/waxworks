"""Explicit experimental shader transforms; fail when production patterns change."""
from pathlib import Path

def replace_once(source,old,new):
    if source.count(old)!=1:raise ValueError('Expected one shader pattern: '+old[:80])
    return source.replace(old,new)

def entry_arguments(source,arguments,setup):
    for name in ('scene_fragment','scene_fragment_opaque'):
        start=source.index('fragment float4 '+name+'(');body=source.index('{',start)
        signature=source[start:body].rstrip()
        source=source[:start]+signature[:-1]+','+arguments+')'+source[body:]
        start=source.index('fragment float4 '+name+'(')
        insertion=source.index(' Shade a;',start)+len(' Shade a;')
        source=source[:insertion]+setup+source[insertion:]
    return source

def hardware_intersections(source):
    source=source.replace('#include <metal_stdlib>','#include <metal_stdlib>\n#include <metal_raytracing>')
    source=source.replace('using namespace metal;','using namespace metal;\nusing namespace metal::raytracing;',1)
    source=source.replace('struct Shade {','struct Shade {\nprimitive_acceleration_structure acceleration;',1)
    start=source.index('bool opticalHit(');end=source.index('float opticalRandom(',start)
    software=source[start:end].replace('bool opticalHit(', 'bool opticalHitSoftware(',1)
    refined=software.replace('opticalHitSoftware(', 'opticalHitRefine(',1)
    refined=refined.replace('float3 ro,float3 rd,', 'float3 ro,float3 rd,float minimumDistance,float maximumDistance,',1)
    refined=refined.replace('distance=1000.;','distance=maximumDistance;',1)
    refined=refined.replace('opticalBox(ro,inv,','opticalBox(ro+rd*minimumDistance,inv,')
    refined=refined.replace(',distance)){',',distance-minimumDistance)){')
    refined=refined.replace('if(t<.000002||t>=distance)', 'if(t<max(.000002,minimumDistance)||t>=distance)')
    source=source[:start]+software+refined+'''bool opticalHitNative(float3 ro,float3 rd,thread float &distance,thread float3 &normal,thread float3 &geometric,thread float &index,thread float3 &coefficient,thread float &objectId,thread float &surfaceKind){
 ray r;r.origin=ro;r.direction=rd;r.min_distance=.000002;r.max_distance=1000.;
 intersector<triangle_data> query;
 query.assume_geometry_type(geometry_type::triangle);
 query.force_opacity(forced_opacity::opaque);
 query.accept_any_intersection(false);
 auto hit=query.intersect(r,acceleration);
 distance=1000.;if(hit.type==intersection_type::none)return false;
 float base=float(hit.primitive_id)*7.;
 float4 a=opticalFetch(opticalTriangles,opticalTriangleSize,base),b=opticalFetch(opticalTriangles,opticalTriangleSize,base+1.),c=opticalFetch(opticalTriangles,opticalTriangleSize,base+2.);
 float u=hit.triangle_barycentric_coord.x,v=hit.triangle_barycentric_coord.y;
 distance=hit.distance;index=a.w;objectId=b.w;surfaceKind=c.w;
 geometric=normalize(cross(b.xyz-a.xyz,c.xyz-a.xyz));
 float3 na=opticalFetch(opticalTriangles,opticalTriangleSize,base+3.).xyz,nb=opticalFetch(opticalTriangles,opticalTriangleSize,base+4.).xyz,nc=opticalFetch(opticalTriangles,opticalTriangleSize,base+5.).xyz;
 normal=normalize(na*(1.-u-v)+nb*u+nc*v);coefficient=opticalFetch(opticalTriangles,opticalTriangleSize,base+6.).xyz;
 return true;
}
bool opticalHit(float3 ro,float3 rd,thread float &distance,thread float3 &normal,thread float3 &geometric,thread float &index,thread float3 &coefficient,thread float &objectId,thread float &surfaceKind){
 if(!opticalHitNative(ro,rd,distance,normal,geometric,index,coefficient,objectId,surfaceKind))return false;
 // Hardware locates the narrow candidate interval; software preserves the
 // established floating-point and equal-distance surface selection within it.
 float margin=max(.000004,abs(distance)*.00003);
 float lower=max(0.,distance-margin),upper=min(1000.,distance+margin);
 if(opticalHitRefine(ro,rd,lower,upper,distance,normal,geometric,index,coefficient,objectId,surfaceKind))return true;
 // Explicit compatibility fallback if no old-style hit is inside the interval.
 return opticalHitSoftware(ro,rd,distance,normal,geometric,index,coefficient,objectId,surfaceKind);
}
'''+source[end:]
    source=entry_arguments(source,'primitive_acceleration_structure acceleration [[buffer(7)]]','a.acceleration=acceleration;')
    source+='''
kernel void compare_ray_intersections(device const packed_float3 *rays [[buffer(0)]],device float4 *output [[buffer(1)]],constant float4 *metadata [[buffer(2)]],primitive_acceleration_structure acceleration [[buffer(7)]],texture2d<float> nodes [[texture(0)]],texture2d<float> triangles [[texture(1)]],uint id [[thread_position_in_grid]]){
 if(id>=uint(metadata[0].w))return;
 Shade a;a.acceleration=acceleration;a.opticalNodes=nodes;a.opticalTriangles=triangles;a.opticalNodeSize=metadata[0].xy;a.opticalNodeCount=metadata[0].z;a.opticalTriangleSize=metadata[1].xy;
 float td,ts,iod,ios,obd,obs,kd,ks;float3 nd,ns,gd,gs,cd,cs;
 bool hd=a.opticalHit(rays[id*2],rays[id*2+1],td,nd,gd,iod,cd,obd,kd);
 bool hs=a.opticalHitSoftware(rays[id*2],rays[id*2+1],ts,ns,gs,ios,cs,obs,ks);
 float4 result=float4(hd!=hs?1.:0.,0,0,0);
 if(hd&&hs){result.y=abs(td-ts);result.z=max(length(nd-ns),length(gd-gs));result.w=max(max(abs(iod-ios),abs(obd-obs)),max(abs(kd-ks),length(cd-cs)));}
 output[id*2]=result;
 bool hn=a.opticalHitNative(rays[id*2],rays[id*2+1],td,nd,gd,iod,cd,obd,kd);
 result=float4(hn!=hs?1.:0.,0,0,0);
 if(hn&&hs){result.y=abs(td-ts);result.z=max(length(nd-ns),length(gd-gs));result.w=max(max(abs(iod-ios),abs(obd-obs)),max(abs(kd-ks),length(cd-cs)));}
 output[id*2+1]=result;
}
'''
    return source

WOOD_OLD='float knot=length((Q.xy-float2(-1.13,.94))*float2(2.,16.));float grain=.78+.22*sin(Q.y*520.+sin(Q.x*7.)*2.+5.*exp(-knot*knot));float checks=smoothstep(.94,.995,sin(Q.y*890.+sin(Q.x*9.)))*smoothstep(.45,.7,groundNoise(Q.xy*float2(5.,80.)));base*=grain*(.78+.34*field)*(1.-checks*.45);float absorb=smoothstep(groundNoise(Q.xy*float2(2.,45.))*.3,.65,wet);'
WOOD_NEW='float4 cachedWood=woodProperties(Q.xy);base*=cachedWood.x*(.78+.34*field);float absorb=smoothstep(cachedWood.y*.3,.65,wet);'

def surface_cache(source):
    source=source.replace('struct Shade {','''struct Shade {
texture2d<float> woodCache,earthCache;
float4 woodDomain,earthDomain;
float4 sampleProperties(texture2d<float> cache,float2 p,float4 domain){
 constexpr sampler linearSampler(coord::normalized,address::clamp_to_edge,filter::linear);
 return cache.sample(linearSampler,(p-domain.xy)/domain.zw);
}
float4 woodProperties(float2 p){return sampleProperties(woodCache,p,woodDomain);}
float4 earthProperties(float2 p){return sampleProperties(earthCache,p,earthDomain);}
''',1)
    # Both opaque and original fragment methods share the same material branch.
    if source.count(WOOD_OLD)!=2:raise ValueError('Wood branch no longer matches')
    source=source.replace(WOOD_OLD,WOOD_NEW)
    old='float broad=groundNoise(p*.7),silt=groundNoise(p*5.),grit=groundNoise(p*80.);'
    if source.count(old)!=2:raise ValueError('Earth branch no longer matches')
    source=source.replace(old,'float4 cachedEarth=earthProperties(p);float broad=cachedEarth.x,silt=cachedEarth.y,grit=cachedEarth.z;')
    source=entry_arguments(source,'texture2d<float> woodCache [[texture(7)]],texture2d<float> earthCache [[texture(8)]],constant float4 *cacheDomains [[buffer(8)]]','a.woodCache=woodCache;a.earthCache=earthCache;a.woodDomain=cacheDomains[0];a.earthDomain=cacheDomains[1];')
    source+='''
kernel void bake_surface_properties(texture2d<float,access::write> wood [[texture(0)]],texture2d<float,access::write> earth [[texture(1)]],constant float4 *domains [[buffer(0)]],uint2 pixel [[thread_position_in_grid]]){
 if(pixel.x>=wood.get_width()||pixel.y>=wood.get_height())return;
 Shade a;
 float2 uv=(float2(pixel)+.5)/float2(wood.get_width(),wood.get_height());
 float2 p=domains[0].xy+uv*domains[0].zw;
 float knot=length((p-float2(-1.13,.94))*float2(2.,16.));
 float grain=.78+.22*sin(p.y*520.+sin(p.x*7.)*2.+5.*exp(-knot*knot));
 float checks=smoothstep(.94,.995,sin(p.y*890.+sin(p.x*9.)))*smoothstep(.45,.7,a.groundNoise(p*float2(5.,80.)));
 wood.write(float4(grain*(1.-checks*.45),a.groundNoise(p*float2(2.,45.)),0,1),pixel);
 p=domains[1].xy+uv*domains[1].zw;
 earth.write(float4(a.groundNoise(p*.7),a.groundNoise(p*5.),a.groundNoise(p*80.),1),pixel);
}
'''
    return source
