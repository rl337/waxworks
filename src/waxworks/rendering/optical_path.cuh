#pragma once
#include <cuda_runtime.h>
#ifdef OPTICAL_RAYGEN
#include <optix.h>
#endif
#define HD __host__ __device__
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
HD V unit(V a) {
#ifdef __CUDA_ARCH__
  return a * __fdiv_rn(1.f,__fsqrt_rn(fmaxf(1e-28f,dot(a,a))));
#else
  return a * (1.f/sqrtf(fmaxf(1e-28f,dot(a,a))));
#endif
}
struct F {
  V v;
  float w;
};
struct T {
  F a, b, c, n, m, l, col;
  V centre() const { return (a.v + b.v + c.v) * (1.f/3.f); }
};
struct Node {
  V lo, hi;
  int i, j, next;
};
struct Scene {
  const F *labels;
  const unsigned char *atlas;
  const T *tris;
  const Node *nodes;
  int count;
};
struct Camera {
  V origin, forward, right, up, offset;
  float lens, focus, jx, jy;
};

struct Params {
  Scene scene;
  const Camera *cameras;
  V *sums;
  unsigned long long *stats;
  unsigned long long gas;
  int width, start;
};
static_assert(sizeof(T)==112 && sizeof(Camera)==76);
#ifdef OPTICAL_RAYGEN
extern "C" { __constant__ Params params; }
#endif
#ifndef OPTICAL_HOST_ONLY
#undef HD
#define HD __device__
#include "verified_hit.cuh"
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
HD V ray(Params p0, V o, V d, unsigned state) {
  Scene scene=p0.scene;
  auto labels = scene.labels;
  V w{1, 1, 1}, sigma{}, sky{.16, .20, .23};
  float medium = 1.0003;
  for (int step = 0; step < 24; step++) {
    float best = 500, u = 0, v = 0;
    const T *t = nullptr;

    bool unsure=false;
#ifdef OPTICAL_RAYGEN
    optixTraverse(p0.gas,make_float3(o.x,o.y,o.z),make_float3(d.x,d.y,d.z),
                  .000002f,500.f,0.f,255,OPTIX_RAY_FLAG_DISABLE_ANYHIT,0,1,0);
    if(optixHitObjectIsHit()){
      t=scene.tris+optixHitObjectGetPrimitiveIndex();
      float2 uv=optixHitObjectGetTriangleBarycentrics();
      u=uv.x; v=uv.y; best=optixHitObjectGetRayTmax();
      unsure=fminf(u,fminf(v,1-u-v))<=1.e-6f;
      // Recompute the chosen surface with the same arithmetic as CUDA.
      const T &tr=*t;
      V e=tr.b.v-tr.a.v,f=tr.c.v-tr.a.v,h=cross(d,f),s=o-tr.a.v,q=cross(s,e);
      float det=dot(e,h);
      if(fabsf(det)<1e-12f) unsure=true;
      else {
        float x=__fdiv_rn(dot(s,h),det),y=__fdiv_rn(dot(d,q),det),z=__fdiv_rn(dot(f,q),det);
        if(x>=0 && y>=0 && x+y<=1 && z>=.000002f && z<500.f){
          u=x;v=y;best=z;
        } else unsure=true;
      }
    }
#else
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
        float x = __fdiv_rn(dot(s, h),det);
        if (x < 0 || x > 1)
          continue;
        V q = cross(s, e);
        float y = __fdiv_rn(dot(d, q),det);
        if (y < 0 || x + y > 1)
          continue;
        float z = __fdiv_rn(dot(f, q),det);
        if (z < .000002 || z >= best)
          continue;
        t = &tr;
        best = z;
        u = x;
        v = y;
      }
    }
#endif
    if(t) {
      V g=cross(t->b.v-t->a.v,t->c.v-t->a.v);
      unsure |= fminf(u,fminf(v,1-u-v))<=1.e-6f ||
                fabsf(dot(g,d))<=1.e-7f*sqrtf(dot(g,g)) || !isfinite(best+u+v);
    }
    if(unsure) replay(p0,o,d,t,best,u,v);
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
    float next = enter ? t->a.w : 1.0003f, eta = __fdiv_rn(medium,next), ci, ct;
    V transmit;
    for (int i = 0; i < 2; i++) {
      ci = -dot(n, d);
      ct = __fsqrt_rn(fmaxf(0.f, 1 - eta * eta * (1 - ci * ci)));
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
HD V sampleRay(Params scene, Camera c, int pixel, int width, int j) {
  unsigned state = pixel * 747796405u + j * 2891336453u + 37;
  state ^= state >> 16;
  state *= 0x7feb352d;
  state ^= state >> 15;
  state *= 0x846ca68b;
  state ^= state >> 16;
  float x = pixel % width + .5f - width * .5f - c.jx;
  float y = width * 9 / 32.f - pixel / width - .5f + c.jy;
  V d = c.forward + (c.right * x + c.up * y) * (__fdiv_rn(36.f,width*c.lens));
  return ray(scene, c.origin + c.offset, unit(d * c.focus - c.offset), state);
}

HD void accumulatePixel(Params job, int i) {
  V sum=job.sums[i];
  for(int j=job.start;j<job.start+16;++j)
    sum=sum+sampleRay(job,job.cameras[j],i,job.width,j);
  job.sums[i]=sum;
}
#endif
