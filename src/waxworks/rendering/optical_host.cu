#ifdef WITH_OPTIX
#define OPTICAL_HOST_ONLY
#endif
#include "optical_path.cuh"
#include <algorithm>
#include <unistd.h>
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

vector<T> ts;
vector<Node> tree;
// 16-bin surface-area heuristic, with bounded median fallback.
void build(int i, int j, int depth=0) {
  int k = tree.size();
  V a{1e6, 1e6, 1e6}, b = a * (-1);
  for (int s = i; s < j; s++)
    for (V p : {ts[s].a.v, ts[s].b.v, ts[s].c.v}) {
      a = {min(a.x, p.x), min(a.y, p.y), min(a.z, p.z)};
      b = {fmaxf(b.x, p.x), fmaxf(b.y, p.y), fmaxf(b.z, p.z)};
    }
  tree.push_back({a, b, i, j, 0});
  if (j - i > 6) {
    struct Box {
      V l{1e9,1e9,1e9},u{-1e9,-1e9,-1e9};
      int n=0;
      void add(V p){
        l={min(l.x,p.x),min(l.y,p.y),min(l.z,p.z)};
        u={max(u.x,p.x),max(u.y,p.y),max(u.z,p.z)};
      }
      void merge(const Box &q){if(q.n){add(q.l);add(q.u);n+=q.n;}}
      float cost(){V r=u-l;return n*(r.x*r.y+r.y*r.z+r.z*r.x);}
    };
    Box centers;
    for(int t=i;t<j;t++)centers.add(ts[t].centre());
    float best=1e30;
    int axis=-1,split=0;
    auto bin=[&](const T&t,int d){
      return min(15,int(16*(t.centre()[d]-centers.l[d])/(centers.u[d]-centers.l[d])));
    };
    for(int d=0;d<3;d++){
      if(centers.u[d]<=centers.l[d])continue;
      Box bins[16],left,right;
      for(int t=i;t<j;t++){
        auto &q=bins[bin(ts[t],d)];
        q.add(ts[t].a.v);q.add(ts[t].b.v);q.add(ts[t].c.v);q.n++;
      }
      float costs[16];
      for(int t=15;t>0;t--){right.merge(bins[t]);costs[t]=right.cost();}
      for(int t=1;t<16;t++){
        left.merge(bins[t-1]);
        float c=left.cost()+costs[t];
        if(left.n && left.n<j-i && c<best){axis=d;split=t;best=c;}
      }
    }
    int h=(i+j)/2;
    if(axis>=0 && depth<48)h=partition(ts.begin()+i,ts.begin()+j,[&](const T&t){return bin(t,axis)<split;})-ts.begin();
    if(h<=i || h>=j) h=(i+j)/2;
    tree[k].j = i;
    build(i,h,depth+1);
    build(h,j,depth+1);
  }
  tree[k].next = tree.size();
}
#ifndef WITH_OPTIX
__global__ void accumulate(Params job) {
  int i=blockIdx.x*blockDim.x+threadIdx.x;
  if(i<job.width*job.width*9/16) accumulatePixel(job,i);
}
#endif

int main(){
  auto start=chrono::steady_clock::now();
  auto now=[&](){return chrono::duration<double>(chrono::steady_clock::now()-start).count();};
  auto read=[](void *ptr,size_t bytes){
    if(fread(ptr,1,bytes,stdin)!=bytes) exit(4);
  };
  int width,count,a,b;
  read(&width,4); read(&count,4); read(&a,4); read(&b,4);
  if(width<32 || width>3840 || width%16 || count<1 || count>12 ||
     a<1 || a>1000000 || b<0 || b>1500000) return 4;
  vector<F> labels(90);
  vector<unsigned char> atlas(768*3584*3);
  read(labels.data(),labels.size()*sizeof(F));
  read(atlas.data(),atlas.size());
  ts.resize(a+b);
  read(ts.data(),a*sizeof(T));
  for(int i=a;i<a+b;i++){
    T &t=ts[i];
    read(&t.a.v,12);read(&t.b.v,12);read(&t.c.v,12);read(&t.col.v,12);
    t.c.w=7;
    t.n.v=t.m.v=t.l.v=unit(cross(t.b.v-t.a.v,t.c.v-t.a.v));
  }
  vector<Camera> cameras(count*128);
  read(cameras.data(),cameras.size()*sizeof(Camera));
  if(getchar()!=EOF) return 4;
  // Reject invalid coordinates before binning or launching device code.
  for(const T &tri:ts){
    for(auto f:{tri.a,tri.b,tri.c,tri.n,tri.m,tri.l,tri.col}){
      if(!isfinite(f.v.x)||!isfinite(f.v.y)||!isfinite(f.v.z)||!isfinite(f.w)) return 4;
    }
    for(auto f:{tri.a,tri.b,tri.c})
      if(max({fabsf(f.v.x),fabsf(f.v.y),fabsf(f.v.z)})>1.e6f) return 4;
  }
  for(const auto &label:labels)
    if(!isfinite(label.v.x)||!isfinite(label.v.y)||!isfinite(label.v.z)||!isfinite(label.w)) return 4;
  build(0,a+b);
  cudaDeviceProp device{};
  CHECK(cudaSetDevice(0));
  CHECK(cudaGetDeviceProperties(&device,0));
  double init=now();
  Scene scene{upload(labels),upload(atlas),upload(ts),upload(tree),int(tree.size())};
  const int n=width*width*9/16;
  vector<V> sums(n);
  vector<unsigned char> rgb(3*n);
  auto cams=upload(cameras);
  Params p{scene,cams,upload(sums),nullptr,0,width,0};
  CHECK(cudaMalloc(&p.stats,16));
#ifdef WITH_OPTIX
  vector<V> positions;
  positions.reserve(ts.size()*3);
  for(auto &t:ts) positions.insert(positions.end(),{t.a.v,t.b.v,t.c.v});
  CUdeviceptr verts=(CUdeviceptr)upload(positions);
  unsigned vertices=positions.size();
#endif
  CHECK(cudaDeviceSynchronize());
  double uploaded=now();
#ifdef WITH_OPTIX
#include "optix_setup.cuh"
  p.gas=gas;
  CHECK(cudaDeviceSynchronize());
#endif
  printf("%s\n%.9f %.9f\n",device.name,init+now()-uploaded,uploaded-init);
  for(int frame=0;frame<count;++frame){
    p.cameras=cams+128*frame;
    CHECK(cudaMemset(p.sums,0,n*sizeof(V)));
    CHECK(cudaMemset(p.stats,0,16));
    double trace=0;
    for(int j=0;j<128;j+=16){
      if(system(("bash guard "+to_string(getpid())+" </dev/null >&2").c_str())) return 8;
      p.start=j;
      auto tick=now();
#ifdef WITH_OPTIX
      CHECK(cudaMemcpy((void*)dp,&p,sizeof(p),cudaMemcpyHostToDevice));
      O(optixLaunch(pipeline,0,dp,sizeof(p),&sbt,width,width*9/16,1));
#else
      accumulate<<<(n+WW_BLOCK_SIZE-1)/WW_BLOCK_SIZE,WW_BLOCK_SIZE>>>(p);
      CHECK(cudaGetLastError());
#endif
      CHECK(cudaDeviceSynchronize());
      trace+=now()-tick;
    }
    auto copied=now();
    unsigned long long stats[2];
    CHECK(cudaMemcpy(sums.data(),p.sums,n*sizeof(V),cudaMemcpyDeviceToHost));
    CHECK(cudaMemcpy(stats,p.stats,16,cudaMemcpyDeviceToHost));
    auto tone=now();
    size_t cursor=0;
    for(auto c:sums) for(float q:{c.x,c.y,c.z}){
      if(!isfinite(q) || q<0) return 5;
      rgb[cursor++]=int(.5f+255*powf(q/(q+.7f*128),1/2.2f));
    }
    printf("%.9f %.9f %.9f %llu %llu\n",trace,tone-copied,now()-tone,stats[0],stats[1]);
    if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size()) return 6;
  }
}
