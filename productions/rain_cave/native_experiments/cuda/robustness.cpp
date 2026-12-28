// Exercise the actual host path, including BVH traversal and glass transport.
#define main frame_program
#include "frame.cu"
#undef main

struct Probe {
  V origin, direction;
  unsigned seed;
  int triangle, node, count;
};
static vector<Probe> batch;
static vector<T> triangles;
static vector<Node> nodes;
static vector<V> reference;
static vector<const char *> names;
static int failures, probes, triangleBase, nodeBase;

HD V evaluate(const Probe &p, const F *materials, const T *faces, const Node *bounds) {
  return ray({materials, nullptr, faces+p.triangle, bounds+p.node, p.count},
             p.origin, p.direction, p.seed);
}

#ifdef __CUDACC__
__global__ void validate(const Probe *inputs, int count, const F *materials,
                         const T *faces, const Node *bounds, V *results) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  if (i < count) results[i] = evaluate(inputs[i], materials, faces, bounds);
}
#endif
static F labels[90]{};

static void sheet(float x, float w, float h, float z, int side=0) {
  V a{x,0,z}, b{x+w,0,z}, c{x+w,h,z}, e{x,h,z};
  F n{{0,0,1},0};
  if (side < 0) swap(b,e);
  for (V middle : {b,e}) {
    T t{};
    t.a = {a,side ? 1.5f : 0.f};
    t.b.v = middle.x == b.x ? b : c;
    t.c.v = middle.x == b.x ? c : e;
    t.n = t.m = t.l = n;
    if (side) t.col.v = {1000,1000,1000};
    ts.push_back(t);
  }
}
static void prepare() {
  tree.clear();
  build(0,ts.size());
  triangleBase = triangles.size();
  nodeBase = nodes.size();
  triangles.insert(triangles.end(), ts.begin(), ts.end());
  nodes.insert(nodes.end(), tree.begin(), tree.end());
}
static void check(const char *name,V o,V d,float expected,unsigned seed=0) {
  V c = ray({labels,nullptr,ts.data(),tree.data(),int(tree.size())},o,d,seed);
  batch.push_back({o,d,seed,triangleBase,nodeBase,int(tree.size())});
  names.push_back(name);
  reference.push_back(c);
  ++probes;
  if (!isfinite(c.x+c.y+c.z) || fabsf(c.x-expected)>1e-5f) {
    if (++failures<=8) fprintf(stderr,"%s (%g,%g,%g) red %g expected %g\n",
                              name,o.x,o.y,o.z,c.x,expected);
  }
}
int main() {
  for (auto &label: labels) label.w=1;
  V down{0,0,-1};
  float black=.006f*expf(-.012f)+.1f*(1-expf(-.012f));
  for (float x : {0.f,65536.f}) {
    ts.clear();
    sheet(x,1,1,0);
    prepare();
    for(int j=0;j<=64;++j)
      for(int i=0;i<=64;++i)
        check("closed grid",{x+i/64.f,j/64.f,1},down,black);
    check("outside",{nextafterf(x+1,INFINITY),.5f,1},down,.16f);
  }
  ts.clear();
  sheet(0,1,1,0);
  sheet(0,1,1,0);
  prepare();
  check("coincident",{.25f,.25f,1},down,black);
  check("grazing",{-.75f,.25f,1e-7f},{1,0,-1e-7f},black);
  check("parallel",{-.75f,.25f,1e-7f},{1,0,0},.16f);
  for(float h : {1.f,1.f/65536}) {
    ts.clear();
    sheet(0,1.f/65536,h,0);
    prepare();
    check("sliver or tiny",{1.f/131072,h/2,1},down,black);
  }
  ts.clear();
  for(int i=0;i<6;i++) {
    sheet(0,1,1,-i/64.f,1);
    sheet(0,1,1,-i/64.f-1.f/32768,-1);
  }
  prepare();
  // Each crossing offsets the origin by 8 microns into the absorber.
  check("six slabs",{.25f,.5f,1},down,.16f*expf(-6000*(1.f/32768-8e-6f)));
  check("first reflection",{.25f,.5f,1},down,.16f,1972);
  ts.clear();
  sheet(0,1,1,0,1);
  sheet(0,1,1,-1.f/32768,-1);
  prepare();
  // Seed 824 transmits, reflects twice internally, then exits.
  check("internal reflections",{.25f,.5f,1},down,.16f*expf(-3000*(1.f/32768-8e-6f)),824);
  constexpr int threads = 128;
  int blocks = (probes + threads - 1) / threads;
  vector<V> results(probes, V{NAN,NAN,NAN});
#ifdef __CUDACC__
  cudaDeviceProp device{};
  CHECK(cudaGetDeviceProperties(&device, 0));
  auto inputs = upload(batch);
  auto materials = upload(vector<F>(labels, labels+90));
  auto faces = upload(triangles);
  auto bounds = upload(nodes);
  auto output = upload(results);
  validate<<<blocks,threads>>>(inputs,probes,materials,faces,bounds,output);
  CHECK(cudaGetLastError());
  CHECK(cudaDeviceSynchronize());
  CHECK(cudaMemcpy(results.data(),output,probes*sizeof(V),cudaMemcpyDeviceToHost));
  CHECK(cudaFree(output));
  CHECK(cudaFree(bounds));
  CHECK(cudaFree(faces));
  CHECK(cudaFree(materials));
  CHECK(cudaFree(inputs));
  const char *mode = "cuda", *name = device.name;
#else
  for(int block=0;block<blocks;block++)
    for(int lane=0;lane<threads;lane++) {
      int i = block*threads+lane;
      if(i<probes) results[i]=evaluate(batch[i],labels,triangles.data(),nodes.data());
    }
  const char *mode = "simulation", *name = "CPU";
#endif
  float peak = 0;
  for(int i=0;i<probes;i++) {
    for(int channel=0;channel<3;channel++) {
      float error = fabsf(results[i][channel]-reference[i][channel]);
      if(!isfinite(error) || error>1e-5f) {
        if(++failures<=8) fprintf(stderr,"%s probe %d channel %d error %g\n",
                                  names[i],i,channel,error);
        break;
      }
      peak = max(peak,error);
    }
  }
  printf("{\"mode\":\"%s\",\"device\":\"%s\",\"probes\":%d,"
         "\"failures\":%d,\"max_abs_rgb\":%.9g}\n",mode,name,probes,failures,peak);
  return failures != 0;
}
