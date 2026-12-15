#include "inspection.cuh"
#include <optix.h>
extern "C" { __constant__ Params params; }

extern "C" __global__ void __raygen__main() {
  auto i=optixGetLaunchIndex();
  const Settings &s=params.s;
  // Camera space divided by the image width in X and Y preserves perspective.
  float3 d=make_float3((i.x+.5f-.5f*s.width)/s.width,
                       (i.y+.5f-.5f*s.height)/s.width,1.f);
  optixTraverse(params.gas,make_float3(0,0,0),d,0.f,1e30f,0.f,255,
                OPTIX_RAY_FLAG_DISABLE_ANYHIT,0,1,0);
  int id=-1;
  float2 b={};
  if(optixHitObjectIsHit()){
    id=optixHitObjectGetPrimitiveIndex();
    b=optixHitObjectGetTriangleBarycentrics();
  }
  params.out[i.y*s.width+i.x]=shade(params,i.x,i.y,id,1-b.x-b.y,b.x,b.y);
}
