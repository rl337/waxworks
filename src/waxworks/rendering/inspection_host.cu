#include "inspection.cuh"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <vector>
#ifdef WITH_OPTIX
#include <optix.h>
#include <optix_function_table_definition.h>
#include <optix_stubs.h>
#endif
using namespace std;
#define CHECK(call) do { auto e=(call); if(e){fprintf(stderr,"CUDA line %d: %s\n",__LINE__,cudaGetErrorString(e));exit(2);} }while(0)
template<class T> T* upload(const vector<T>& v) {
  T* dst;
  CHECK(cudaMalloc(&dst,sizeof(T)*v.size()));
  CHECK(cudaMemcpy(dst,v.data(),sizeof(T)*v.size(),cudaMemcpyHostToDevice));
  return dst;
}

#ifndef WITH_OPTIX
__global__ void inspect(Params p){
  unsigned i=blockIdx.x*blockDim.x+threadIdx.x;
  if(i>=p.s.width*p.s.height) return;
  unsigned x=i%p.s.width,y=i/p.s.width;
  double best=0;
  int id=-1;
  float a=0,b=0,c=0;
  for(unsigned j=0;j<p.s.count;j++){
    const Triangle& t=p.tri[j];
    double ax=t.a.x,ay=t.a.y,bx=t.b.x,by=t.b.y,cx=t.c.x,cy=t.c.y;
    if(x+.5<min(ax,min(bx,cx)) || x+.5>max(ax,max(bx,cx)) ||
       y+.5<min(ay,min(by,cy)) || y+.5>max(ay,max(by,cy))) continue;
    double den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
    if(fabs(den)<1e-8) continue;
    double u=((by-cy)*(x+.5-cx)+(cx-bx)*(y+.5-cy))/den;
    double v=((cy-ay)*(x+.5-cx)+(ax-cx)*(y+.5-cy))/den;
    double w=1-u-v;
    if(min(u,min(v,w))<0) continue;
    u*=t.a.w; v*=t.b.w; w*=t.c.w;
    double inv=u+v+w;
    if(inv>best){best=inv;id=j;a=u/inv;b=v/inv;c=w/inv;}
  }
  p.out[i]=shade(p,x,y,id,a,b,c);
}
#endif

int main(){
  auto start=chrono::steady_clock::now();
  auto now=[&](){return chrono::duration<double>(chrono::steady_clock::now()-start).count();};
  Settings s{};
  if(fread(&s,sizeof(s),1,stdin)!=1 || !s.count || !s.width || !s.height ||
     s.width>1024 || s.height>1024 || s.count>8192 || 1ULL*s.width*s.height*s.count>64000000) return 4;
  vector<Triangle> src(s.count);
  if(fread(src.data(),sizeof(Triangle),s.count,stdin)!=s.count) return 4;
  cudaDeviceProp device{};
  CHECK(cudaSetDevice(0));
  CHECK(cudaGetDeviceProperties(&device,0));
  double init=now();
  vector<uchar4> pixels(s.width*s.height);
  Params p{s,upload(src),nullptr,0};
  CHECK(cudaMalloc(&p.out,pixels.size()*sizeof(uchar4)));
#ifdef WITH_OPTIX
  vector<float3> points;
  for(auto &t:src)
    for(auto a:{t.a,t.b,t.c})
      points.push_back({(a.x-.5f*s.width)*a.z/s.width,(a.y-.5f*s.height)*a.z/s.width,a.z});
  CUdeviceptr verts=(CUdeviceptr)upload(points);
  unsigned vertices=points.size();
#endif
  CHECK(cudaDeviceSynchronize());
  double uploaded=now();
#ifdef WITH_OPTIX
#include "optix_setup.cuh"
  p.gas=gas;
  CHECK(cudaMemcpy((void*)dp,&p,sizeof(p),cudaMemcpyHostToDevice));
  CHECK(cudaDeviceSynchronize());
#endif
  double ready=now();
#ifdef WITH_OPTIX
  O(optixLaunch(pipeline,0,dp,sizeof(p),&sbt,s.width,s.height,1));
#else
  inspect<<<(pixels.size()+WW_BLOCK_SIZE-1)/WW_BLOCK_SIZE,WW_BLOCK_SIZE>>>(p);
  CHECK(cudaGetLastError());
#endif
  CHECK(cudaDeviceSynchronize());
  double done=now();
  CHECK(cudaMemcpy(pixels.data(),p.out,4*pixels.size(),cudaMemcpyDeviceToHost));
  double read=now();
  printf("%s\n%.9f %.9f %.9f %.9f\n",device.name,init+ready-uploaded,uploaded-init,done-ready,read-done);
  return fwrite(pixels.data(),4,pixels.size(),stdout)==pixels.size()?0:5;
}
