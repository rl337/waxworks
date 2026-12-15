// The same eight float4 records as inspection.metal, frozen by _prepare.
#pragma once
#include <cuda_runtime.h>
struct Triangle { float4 a,b,c,n0,n1,n2,color,material; };
struct Settings { unsigned width,height,count; float ambient,exposure; };
struct Params {
  Settings s;
  const Triangle *tri;
  uchar4 *out;
  unsigned long long gas;
};
static_assert(sizeof(Triangle)==128 && sizeof(Settings)==20);

__device__ uchar4 shade(Params p, unsigned x, unsigned y, int id, float u, float v, float w) {
  int bg=(x/20+y/20)%2 ? 214 : 238;
  if(id<0) return make_uchar4(bg,bg,bg,255);
  const Triangle &t=p.tri[id];
  float nx=u*t.n0.x+v*t.n1.x+w*t.n2.x;
  float ny=u*t.n0.y+v*t.n1.y+w*t.n2.y;
  float nz=u*t.n0.z+v*t.n1.z+w*t.n2.z;
  float face=fminf(1.f,fabsf(nz)/fmaxf(1e-12f,sqrtf(nx*nx+ny*ny+nz*nz)));
  float metal=t.material.x, ior=t.material.z;
  float f0=(ior-1)/(ior+1);
  f0*=f0;
  float opacity=1-t.material.y*(1-(f0+(1-f0)*powf(1-face,5.f)));
  float rough=fmaxf(.045f,t.color.w);
  float highlight=powf(face,fmaxf(2.f,2.f/(rough*rough)-2));
  float base[]={t.color.x,t.color.y,t.color.z};
  unsigned char rgb[3];
  for(int k=0;k<3;++k) {
    float refl=(f0*(1-metal)+base[k]*metal)*(.18f+highlight*2.5f);
    float linear=fmaxf(0.f,(base[k]*(p.s.ambient*.55f+.75f*face)*(1-metal*.85f)+refl)*exp2f(p.s.exposure));
    float srgb=powf(linear/(1+linear*.45f),1/2.2f);
    rgb[k]=(unsigned char)fminf(255.f,srgb*opacity*255+bg*(1-opacity)+.5f);
  }
  return make_uchar4(rgb[0],rgb[1],rgb[2],255);
}
