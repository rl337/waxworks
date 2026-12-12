#include <metal_stdlib>
using namespace metal;
struct Triangle { float4 a,b,c,n0,n1,n2,color,material; };
struct Settings { uint width,height,count,row; float ambient,exposure; };
kernel void inspect_mesh(device const Triangle *triangles [[buffer(0)]],
                         device uchar4 *output [[buffer(1)]],
                         constant Settings &s [[buffer(2)]],
                         uint2 pixel [[thread_position_in_grid]]) {
    uint x=pixel.x, y=pixel.y+s.row;
    if(x>=s.width || y>=s.height) return;
    float background=((x/20+y/20)%2 ? 214.f : 238.f)/255.f;
    float3 rgb=float3(background);
    float nearest=INFINITY;
    for(uint i=0;i<s.count;++i) {
        Triangle t=triangles[i];
        float ax=t.a.x,ay=t.a.y,bx=t.b.x,by=t.b.y,cx=t.c.x,cy=t.c.y;
        float denominator=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
        if(abs(denominator)<1e-8f) continue;
        float u=((by-cy)*(x+.5f-cx)+(cx-bx)*(y+.5f-cy))/denominator;
        float v=((cy-ay)*(x+.5f-cx)+(ax-cx)*(y+.5f-cy))/denominator;
        float q=1-u-v;
        if(min(u,min(v,q))<0) continue;
        float3 weights=float3(u*t.a.w,v*t.b.w,q*t.c.w);
        float inverse=weights.x+weights.y+weights.z;
        float z=1/inverse;
        if(z>=nearest) continue;
        nearest=z; weights/=inverse;
        float3 n=weights.x*t.n0.xyz+weights.y*t.n1.xyz+weights.z*t.n2.xyz;
        float facing=min(1.f,abs(n.z)/max(length(n),1e-12f));
        float metallic=t.material.x,transmission=t.material.y,ior=t.material.z;
        float f0=pow((ior-1)/(ior+1),2.f);
        float fresnel=f0+(1-f0)*pow(1-facing,5.f);
        float opacity=1-transmission*(1-fresnel);
        float rough=max(.045f,t.color.w);
        float highlight=pow(facing,max(2.f,2/(rough*rough)-2));
        float3 reflection=(f0*(1-metallic)+t.color.xyz*metallic)*(.18f+highlight*2.5f);
        float3 linear=max(float3(0),(t.color.xyz*(s.ambient*.55f+.75f*facing)*(1-metallic*.85f)+reflection)*exp2(s.exposure));
        float3 srgb=pow(linear/(1+linear*.45f),float3(1/2.2f));
        rgb=srgb*opacity+background*(1-opacity);
    }
    output[y*s.width+x]=uchar4(uchar3(clamp(rgb*255+.5f,0.f,255.f)),255);
}
