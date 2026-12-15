// Frame 192 study. Both paths share the same stackless BVH and optical
// integrator.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#ifdef __CUDACC__
#include <cuda_runtime.h>
#define HD __host__ __device__
#else
#define HD
#endif
using namespace std;
struct V {
  float x, y, z;
  HD V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  HD V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  HD V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  HD V operator*(float b) const { return {x * b, y * b, z * b}; }
  HD float operator[](int i) const { return i == 0 ? x : i == 1 ? y : z; }
};
HD float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
HD V cross(V a, V b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
HD V unit(V a) { return a * (1 / sqrtf(fmaxf(1e-28f, dot(a, a)))); }
struct F {
  V v;
  float w;
};
struct T {
  F a, b, c, n, m, l, col;
  V centre() const { return (a.v + b.v + c.v) * .5f; }
};
vector<T> ts;
struct Node {
  V lo, hi;
  int i, j, next;
};
vector<Node> tree;
void build(int i, int j) {
  int k = tree.size();
  V a{1e6, 1e6, 1e6}, b = a * (-1);
  for (int s = i; s < j; s++)
    for (V p : {ts[s].a.v, ts[s].b.v, ts[s].c.v}) {
      a = {min(a.x, p.x), min(a.y, p.y), min(a.z, p.z)};
      b = {fmaxf(b.x, p.x), fmaxf(b.y, p.y), fmaxf(b.z, p.z)};
    }
  tree.push_back({a, b, i, j, 0});
  if (j - i > 6) {
    V r = b - a;
    int d = r.x > r.y ? 0 : 1;
    if (r.z > r[d])
      d = 2;
    int h = (i + j) / 2;
    nth_element(
        ts.begin() + i, ts.begin() + h, ts.begin() + j,
        [d](const T &x, const T &y) { return x.centre()[d] < y.centre()[d]; });
    tree[k].j = i;
    build(i, h);
    build(h, j);
  }
  tree[k].next = tree.size();
}
struct Scene {
  const F *labels;
  const unsigned char *atlas;
  const T *tris;
  const Node *nodes;
  int count;
};
HD bool paper(Scene scene, V p, V &col) {
  auto labels = scene.labels;
  for (int i = 0; i < 90; i += 3) {
    auto a = labels[i], b = labels[i + 1];
    V q = p - a.v;
    float z = q.z / a.w;
    float v = b.w > .5 ? (z - .10) / .78 : (z - .12) / .36;
    if (v < .022 || v > .978 ||
        fabsf(sqrtf(q.x * q.x + q.y * q.y) - b.v.x) > .003)
      continue;
    float ang = remainderf(atan2f(q.y, q.x) + 1.5707963f - b.v.z, 6.2831853f);
    float u =
        b.w > .5 ? fmodf(1.1666667f + ang / 6.2831853f, 1.f) : .5f + ang / 3.8f;
    if (u < .02 || u > .98)
      continue;
    auto c = scene.atlas + 3 * (int(v * 768) * 3584 +
                                int(fminf(3583, fmaxf(0, (b.v.y + u) * 512))));
    col = V{powf(c[0] / 255.f, 2.2f), powf(c[1] / 255.f, 2.2f),
            powf(c[2] / 255.f, 2.2f)} *
              .69f +
          V{.075, .06, .032};
    return true;
  }
  return false;
}

HD float rnd(unsigned &state) {
  state = 1664525 * state + 1013904223;
  return (state >> 8) / 16777216.f;
}
HD V ray(Scene scene, V o, V d, unsigned state) {
  auto labels = scene.labels;
  V w{1, 1, 1}, sigma{}, sky{.16, .20, .23};
  float medium = 1.0003;
  for (int step = 0; step < 24; step++) {
    float best = 500, u = 0, v = 0;
    const T *t = nullptr;
    V inv{d.x ? 1 / d.x : 0, d.y ? 1 / d.y : 0, d.z ? 1 / d.z : 0};
    for (int k = 0; k < scene.count;) {
      auto &nd = scene.nodes[k];
      // A parallel ray on a closed slab boundary is inside. Multiplying
      // a zero displacement by an infinite reciprocal loses that boundary.
      float nearT = 0.f, farT = best;
      for (int axis = 0; axis < 3; ++axis) {
        float origin = o[axis], lo = nd.lo[axis], hi = nd.hi[axis];
        if (d[axis] == 0.f) {
          if (origin < lo || origin > hi)
            farT = -1.f;
          continue;
        }
        float a = (lo - origin) * inv[axis];
        float b = (hi - origin) * inv[axis];
        nearT = fmaxf(nearT, fminf(a, b));
        farT = fminf(farT, fmaxf(a, b));
      }
      if (nearT > farT + .000001f) {
        k = nd.next;
        continue;
      }
      k++;
      for (int i = nd.i; i < nd.j; i++) {
        auto &tr = scene.tris[i];
        V e = tr.b.v - tr.a.v, f = tr.c.v - tr.a.v, h = cross(d, f),
          s = o - tr.a.v;
        float det = dot(e, h);
        if (fabsf(det) < 1e-12f)
          continue;
        float x = dot(s, h) / det;
        if (x < 0 || x > 1)
          continue;
        V q = cross(s, e);
        float y = dot(d, q) / det;
        if (y < 0 || x + y > 1)
          continue;
        float z = dot(f, q) / det;
        if (z < .000002 || z >= best)
          continue;
        t = &tr;
        best = z;
        u = x;
        v = y;
      }
    }
    if (!t)
      return w * sky;
    w = w *
        V{expf(-sigma.x * best), expf(-sigma.y * best), expf(-sigma.z * best)};
    V p = o + d * best,
      n = unit(t->n.v * (1 - u - v) + t->m.v * u + t->l.v * v), c = t->col.v;
    if (dot(n, d) > 0)
      n = n * (-1);
    bool glass = t->a.w > .5;
    if ((glass || t->c.w == 2) && paper(scene, p, c))
      glass = false;
    if (!glass) {

      float s = fmaxf(0.f, dot(n, {-.365148, -.182574, .912871}));
      V l = V{.20, .2425, .285} * .41f + V{.13, .1575, .185} * (.41f * n.z) +
            V{.95, .86, .70} * (.14f * s);
      float f = expf(-best * .012f);
      if (t->c.w == 1) {
        float knot = hypotf((p.x + 1.13f) * 2, (p.y - .94f) * 16);
        c = c * (.78f + .22f * sinf(p.y * 520 + 2 * sinf(p.x * 7) +
                                    5 * expf(-knot * knot)));
        for (int i = 0; i < 90; i += 3) {
          V delta = labels[i].v - p;
          if (delta.z >= -.002f && delta.z < .04f)
            c = c * (1 - .6f *
                             fminf(1.f, fmaxf(0.f, (labels[i + 1].v.x + .022f -
                                                    hypotf(delta.x, delta.y)) /
                                                       .034f)) *
                             expf(-fmaxf(0.f, delta.z) * 65));
        }
      }
      if (t->c.w == 6)
        c = {.19, .17, .13};
      if (t->c.w == 7) {
        l = l * 1.35f;
        f = expf(-best * .028f);
      }
      if (t->c.w == 2)
        c = c * .60f;
      if (t->c.w == 6 || t->c.w == 1)
        l = l * .73f;

      return w *
             ((c * l + V{.006, .008, .011}) * f + V{.1, .13, .15} * (1 - f));
    }
    V g = unit(cross(t->b.v - t->a.v, t->c.v - t->a.v));
    bool enter = dot(g, d) < 0;
    if (!enter)
      g = g * (-1);
    float next = enter ? t->a.w : 1.0003f, eta = medium / next, ci, ct;
    V transmit;
    for (int i = 0; i < 2; i++) {
      ci = -dot(n, d);
      ct = sqrtf(fmaxf(0.f, 1 - eta * eta * (1 - ci * ci)));
      transmit = d * eta + n * (eta * ci - ct);
      if (dot(transmit, g) <= 0)
        break;
      n = g;
    }
    float rs = (eta * ci - ct) / (eta * ci + ct),
          rp = (ci - eta * ct) / (ci + eta * ct);
    if (ct == 0 || rnd(state) < .5f * (rs * rs + rp * rp)) {
      d = d + n * (2 * ci);
      if (dot(d, g) < 0)
        d = d - g * (2 * dot(d, g));
      o = p + g * .000008f;
    } else {
      d = unit(transmit);
      o = p - g * .000008f;
      medium = next;
      sigma = enter ? c : V{};
    }
  }
  return {};
}
// Camera bases in metres, already sampled at the production shutter times.
struct Camera {
  V origin, forward, right, up, offset;
  float lens, focus, jx, jy;
};
HD V sampleRay(Scene scene, Camera c, int pixel, int width, int j) {
  unsigned state = pixel * 747796405u + j * 2891336453u + 37;
  state ^= state >> 16;
  state *= 0x7feb352d;
  state ^= state >> 15;
  state *= 0x846ca68b;
  state ^= state >> 16;
  float x = pixel % width + .5f - width * .5f - c.jx;
  float y = width * 9 / 32.f - pixel / width - .5f + c.jy;
  V d = c.forward + (c.right * x + c.up * y) * (36.f / (width * c.lens));
  return ray(scene, c.origin + c.offset, unit(d * c.focus - c.offset), state);
}
#ifdef __CUDACC__
#define CHECK(call)                                                            \
  do {                                                                         \
    cudaError_t err = (call);                                                  \
    if (err != cudaSuccess) {                                                  \
      fprintf(stderr, "%s: %s\n", #call, cudaGetErrorString(err));             \
      exit(2);                                                                 \
    }                                                                          \
  } while (0)
template <class A> A *upload(const vector<A> &src) {
  A *dst = nullptr;
  size_t bytes = src.size() * sizeof(A);
  CHECK(cudaMalloc((void **)&dst, bytes));
  CHECK(cudaMemcpy(dst, src.data(), bytes, cudaMemcpyHostToDevice));
  return dst;
}
__global__ void accumulate(Scene scene, const Camera *cameras, V *sums,
                           int width, int start) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  if (i >= width * width * 9 / 16)
    return;
  V sum = sums[i];
  for (int j = start; j < start + 4; ++j)
    sum = sum + sampleRay(scene, cameras[j], i, width, j);
  sums[i] = sum;
}
#endif
int main(int argc, char **argv) {
  if (argc != 2)
    return 1;
  int width = atoi(argv[1]);
  if (width < 32 || width > 1024 || width % 16)
    return 1;
  FILE *f = fopen("data", "rb");
  if (!f)
    return 2;
  auto read = [&](auto &x) {
    if (fread(&x, sizeof x, 1, f) != 1)
      exit(3);
  };
  int a, b;
  read(a);
  read(b);
  if (a != 115744 || b < 1 || b > 1000000)
    return 3;
  vector<Camera> cameras(128);
  for (auto &c : cameras)
    read(c);
  vector<F> labels(90);
  vector<unsigned char> atlas(768 * 3584 * 3);
  if (fread(labels.data(), sizeof(F), 90, f) != 90 ||
      fread(atlas.data(), 1, atlas.size(), f) != atlas.size())
    return 3;
  ts.resize(a + b);
  if (fread(ts.data(), sizeof(T), a, f) != size_t(a))
    return 3;
  for (int i = a; i < a + b; i++) {
    auto &t = ts[i];
    read(t.a.v);
    read(t.b.v);
    read(t.c.v);
    read(t.col.v);
    t.c.w = 7;
    t.n.v = t.m.v = t.l.v = unit(cross(t.b.v - t.a.v, t.c.v - t.a.v));
  }
  if (fgetc(f) != EOF)
    return 3;
  fclose(f);
  build(0, a + b);
  vector<V> sums(width * width * 9 / 16);
  using Clock = chrono::steady_clock;
#ifdef __CUDACC__
  cudaDeviceProp prop{};
  CHECK(cudaGetDeviceProperties(&prop, 0));
  fprintf(stderr, "CUDA %s\n", prop.name);
  Scene scene{upload(labels), upload(atlas), upload(ts), upload(tree),
              int(tree.size())};
  auto cams = upload(cameras);
  auto buf = upload(sums);
  CHECK(cudaDeviceSynchronize());
  auto start = Clock::now();
  for (int j = 0; j < 128; j += 4) {
    accumulate<<<(sums.size() + 127) / 128, 128>>>(scene, cams, buf, width, j);
    CHECK(cudaGetLastError());
    CHECK(cudaDeviceSynchronize());
  }
  auto end = Clock::now();
  CHECK(cudaMemcpy(sums.data(), buf, sums.size() * sizeof(V),
                   cudaMemcpyDeviceToHost));
  CHECK(cudaDeviceReset());
#else
  Scene scene{labels.data(), atlas.data(), ts.data(), tree.data(),
              int(tree.size())};
  auto start = Clock::now();
  for (int i = 0; i < int(sums.size()); i++)
    for (int j = 0; j < 128; j++)
      sums[i] = sums[i] + sampleRay(scene, cameras[j], i, width, j);
  auto end = Clock::now();
#endif
  fprintf(stderr, "128 samples, render only %.4fs\n",
          chrono::duration<double>(end - start).count());
  for (auto c : sums)
    for (float q : {c.x, c.y, c.z}) {
      if (!isfinite(q) || q < 0)
        return 4;
      putchar(int(.5f + 255 * powf(q / (q + .7f * 128), 1 / 2.2f)));
    }
  return 0;
}
