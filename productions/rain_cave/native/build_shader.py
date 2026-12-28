"""Translate the owned scene's small GLSL subset into a compiled Metal shader.

This is a scene-local port, not a general GLSL compiler. Unsupported syntax must
fail Metal compilation. Material/optical equations remain sourced from the scene.
"""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from pathlib import Path
import re
HERE=Path(__file__).parent
SCENE=HERE.parent

def translate(s):
    s=re.sub(r'\b(highp|mediump|lowp)\s+','',s)
    for a,b in [('vec2','float2'),('vec3','float3'),('vec4','float4'),('sampler2D','texture2d<float>')]:s=re.sub(r'\b'+a+r'\b',b,s)
    s=re.sub(r'\b(?:out|inout)\s+(float[234]?|bool)\s+(\w+)',r'thread \1 &\2',s)
    s=s.replace('atan(p.y,p.x)','atan2(p.y,p.x)').replace('atan(sin(a),cos(a))','atan2(sin(a),cos(a))').replace('atan(hit.y,hit.x)','atan2(hit.y,hit.x)').replace('atan(sin(angle),cos(angle))','atan2(sin(angle),cos(angle))')
    s=s.replace('discard;','discard_fragment();')
    return s

def build():
    frag=(SCENE/'scene.frag').read_text()
    frag=frag.replace('// SHARED_OPTICAL_KERNEL',(repo_root()/'build/scenes/rain_cave/dielectric.glsl').read_text()+(SCENE/'optical_scene.glsl').read_text())
    frag=re.sub(r'precision\s+\w+\s+float;','',frag)
    frag=re.sub(r'\b(uniform|varying)\s+([^;]+);',lambda m: m[2]+';',frag)
    frag=frag.replace('samplerCube','texturecube<float>')
    frag=frag.replace('void main(){','float4 shade(){')
    frag=frag.replace('gl_FragColor=','return ')
    frag=frag.replace(';return;',';')
    frag=frag.replace('vec3 paper;', 'vec3 paper=vec3(0.);')
    frag=translate(frag).replace('texture2D(shadowMap,uv+', 'texture2D(shadowMap,float2(uv.x,1.-uv.y)+')
    frag=frag.replace('if(surfacePass<.5&&glass)discard_fragment();','if(surfacePass<.5&&glass){discard_fragment();return float4(0.);}')
    frag=frag.replace('if((surfacePass>.5&&surfacePass<1.5||surfacePass>2.5)&&!glass)discard_fragment();','if((surfacePass>.5&&surfacePass<1.5||surfacePass>2.5)&&!glass){discard_fragment();return float4(0.);}')
    # Integer-addressed reads preserve packed BVH values exactly.
    a=frag.index('float4 opticalFetch(');b=frag.index('bool glassLabel',a)
    frag=frag[:a]+'''float4 opticalFetch(texture2d<float> tex,float2 size,float index){uint i=uint(index);return tex.read(uint2(i%uint(size.x),i/uint(size.x)));}\n'''+frag[b:]
    opaque=frag[frag.index('float4 shade(){'):].replace('float4 shade(){','float4 shadeOpaque(){',1)
    opaque, removed=re.subn(r' if\(glass&&surfacePass<1.5\)\{.*?\n \}', '', opaque, flags=re.S)
    if removed!=1:raise ValueError('Expected exactly one glass branch in opaque shader specialization')
    frag += '\n'+opaque
    pre='''#include <metal_stdlib>
using namespace metal;
float mod(float a,float b){return a-b*floor(a/b);}
float2 mod(float2 a,float b){return a-b*floor(a/b);}
float4 texture2D(texture2d<float> t,float2 uv){constexpr sampler s(coord::normalized,address::clamp_to_edge,filter::nearest);return t.sample(s,uv);}
float4 textureCube(texturecube<float> t,float3 uv){constexpr sampler s(coord::normalized,address::clamp_to_edge,filter::linear);return t.sample(s,uv);}
struct Params {float4 eye,lateral,up,forward;float4 optics;float4 aperture;float4 weather;float4 nodeInfo;float4 triangleInfo;float4 size;};
struct VertexOut {float4 position [[position]];float3 N,Q,C;float4 M;};
struct Shade {
float4 gl_FragCoord;
'''
    vertex='''
vertex VertexOut scene_vertex(uint i [[vertex_id]],device const packed_float3 *p [[buffer(0)]],device const packed_float3 *n [[buffer(1)]],device const packed_float3 *c [[buffer(2)]],device const float4 *m [[buffer(3)]],device const float4 *motion [[buffer(4)]],constant Params &s [[buffer(5)]],texture2d<float> plants [[texture(3)]]){
 float3 point=p[i],normal=n[i];float4 mo=motion[i];
 if(mo.w>.5){uint index=uint(mo.w-1);float4 data=plants.read(uint2(index%128,index/128));float2 angle=data.xy*1.8-.9;float height=max(.025,data.z*1.5);float along=clamp((point.z-mo.z)/height,0.,1.);point+=float3(angle,sqrt(max(.01,1.-dot(angle,angle)))-1.)*height*along*along;normal=normalize(float3(normal.xy,normal.z-dot(normal.xy,angle)*2.*along));}
 float3 q=point-s.eye.xyz;float z=dot(q,s.forward.xyz),fx=s.optics.x/18.;float2 xy=float2(dot(q,s.lateral.xyz),dot(q,s.up.xyz))+s.aperture.xy*(z/max(s.optics.y,.1)-1.);
 VertexOut o;o.position=float4(xy.x*fx,xy.y*fx*s.size.x/s.size.y,1.00001*z-.0100001,z);o.position.xy+=s.aperture.zw*z;o.N=normal;o.Q=point;o.C=c[i];o.M=m[i];return o;
}
fragment float4 scene_fragment(VertexOut in [[stage_in]],constant Params &s [[buffer(5)]],texture2d<float> nodes [[texture(0)]],texture2d<float> triangles [[texture(1)]],texture2d<float> labels [[texture(2)]],texture2d<float> plants [[texture(3)]],texture2d<float> shadow [[texture(4)]],texturecube<float> environment [[texture(5)]]){
 Shade a;a.N=in.N;a.Q=in.Q;a.C=in.C;a.M=in.M;a.eye=s.eye.xyz;a.right=s.lateral.xyz;a.up=s.up.xyz;a.forward=s.forward.xyz;
 a.lens=s.optics.x;a.focusDistance_unused=0;
 a.wetness=s.weather.x;a.time=s.weather.y;a.rainRate=s.weather.z;a.sampleWeight=1.;a.surfacePass=s.optics.z;a.linearOutput=s.optics.w;
 a.apertureOffset=s.aperture.xy;a.renderSize=s.size.xy;a.gl_FragCoord=float4(in.position.x,s.size.y-in.position.y,in.position.zw);
 a.plantMotion=plants;a.plantTextureSize=float2(plants.get_width(),plants.get_height());a.shadowMap=shadow;a.sceneBehind=shadow;a.environmentMap=environment;
 a.opticalNodes=nodes;a.opticalTriangles=triangles;a.opticalNodeSize=s.nodeInfo.xy;a.opticalTriangleSize=s.triangleInfo.xy;a.opticalNodeCount=s.nodeInfo.z;a.opticalLabelBase=s.nodeInfo.w;a.opticalLabelCount=s.triangleInfo.z;a.opticalDebug=0.;a.opticalSample=s.triangleInfo.w;a.labelAtlas=labels;
 if(s.weather.w>1.5&&s.weather.w<2.5)return float4(max(in.C,float3(0)),1.);
 if(s.weather.w>.5&&s.weather.w<1.5){float k=in.M.z;return float4(fract(float3(.17,.37,.67)*(k+1.))*.8+.1,1.);}
 float4 result=a.shade();return all(isfinite(result))?result:float4(8.,0.,8.,1.);
}
kernel void accumulate(texture2d<float,access::read> sample [[texture(0)]],texture2d<float,access::read_write> sum [[texture(1)]],constant uint &index [[buffer(0)]],uint2 p [[thread_position_in_grid]]){if(p.x>=sum.get_width()||p.y>=sum.get_height())return;sum.write((index==0?float4(0):sum.read(p))+sample.read(p),p);}
kernel void resolve(texture2d<float,access::read> sum [[texture(0)]],device uchar4 *out [[buffer(0)]],constant uint &count [[buffer(1)]],uint2 p [[thread_position_in_grid]]){if(p.x>=sum.get_width()||p.y>=sum.get_height())return;float3 c=sum.read(p).rgb/float(count);c=pow(c/(c+.7),float3(1./2.2));out[p.y*sum.get_width()+p.x]=uchar4(uchar3(clamp(c*255.+.5,0.,255.)),255);}
'''.replace('a.focusDistance_unused=0;','')
    fragment_start=vertex.index('fragment float4 scene_fragment(')
    fragment_end=vertex.index('kernel void accumulate',fragment_start)
    opaque_entry=vertex[fragment_start:fragment_end].replace('scene_fragment(', 'scene_fragment_opaque(',1).replace('a.shade()', 'a.shadeOpaque()')
    text=pre+frag+'\n};\n'+vertex+opaque_entry+(HERE/'shadow.metal').read_text()+(HERE/'particles.metal').read_text()
    path=HERE/'scene.metal';path.write_text(text);return path
if __name__=='__main__':print(build())
