#define OPTICAL_RAYGEN
#include "optical_path.cuh"
extern "C" __global__ void __raygen__main(){
  auto idx=optixGetLaunchIndex();
  accumulatePixel(params,idx.y*params.width+idx.x);
}
