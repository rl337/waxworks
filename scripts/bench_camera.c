// Perspective inspection pass for Reed Bed. Camera-space depth and scene units
// in mm.
#ifdef __APPLE__
#include <dispatch/dispatch.h>
#endif
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct {
  float x, y, z;
} Vec;
typedef struct {
  Vec p, c;
} Vertex;
typedef struct {
  int w, h;
  Vec eye, right, up, front, sun, solar;
  float f, day, wet, pool, age, time;
  Vec *rgb;
  float *depth;
  float *wind;
  int cells;
  float scales[3], focus, pupil;
  int dry_plain, flower_role, grass_role;
} View;
static float sat(float x) { return fminf(1, fmaxf(0, x)); }
static float smooth(float x) {
  x = sat(x);
  return x * x * (3 - 2 * x);
}
static Vec add(Vec a, Vec b) { return (Vec){a.x + b.x, a.y + b.y, a.z + b.z}; }
static Vec mul(Vec a, float s) { return (Vec){a.x * s, a.y * s, a.z * s}; }
static Vec sub(Vec a, Vec b) { return add(a, mul(b, -1)); }
static float dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static Vec mix(Vec a, Vec b, float w) { return add(mul(a, 1 - w), mul(b, w)); }
static Vec unit(Vec v) { return mul(v, 1 / sqrtf(dot(v, v) + 1e-20f)); }
static Vec cross(Vec a, Vec b) {
  return (Vec){a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z,
               a.x * b.y - a.y * b.x};
}
// Premultiply each half of the focus range independently. In particular,
// a focused petal must not colour distant pixels as the kernel grows.
typedef struct { Vec rgb; float weight; } LensPixel;

void lens_layer(int count, const Vec *rgb, const float *sigma, float scale,
                LensPixel *layer) {
  for (int i = 0; i < count; i++) {
    float w = sat(sigma[i] * scale);
    layer[i] = (LensPixel){mul(rgb[i], w*w), w*w};
  }
}

static LensPixel lens_mix(LensPixel a, LensPixel b, float t) {
  return (LensPixel){mix(a.rgb, b.rgb, t), a.weight + t*(b.weight-a.weight)};
}

// Only two levels contribute to any pixel. Interpolate premultiplied samples
// before dividing by coverage, including at the borders of odd-sized images.
void lens_level(int w, int h, const float *sigma, Vec *result, int cols, int rows,
                const LensPixel *layer, float step, float target, float sign) {
  // pyrDown centres sample i on source pixel step*i, even on odd grids.
  float scale = 1/step, previous = step == 1 ? 0 : target*.5f;
  float inv = 1/(target*target - previous*previous);
  for (int j = 0; j < h; ++j) {
    float y = fminf(rows-1, j*scale);
    int y0 = (int)y, y1 = y0+1 < rows ? y0+1 : y0;
    const LensPixel *a = layer + y0*cols, *b = layer + y1*cols;
    for (int i = 0; i < w; ++i) {
      int k = j*w+i;
      float r = sign*sigma[k];
      if (r <= previous || r >= 2*target) continue;
      float x = fminf(cols-1, i*scale);
      int x0 = (int)x, x1 = x0+1 < cols ? x0+1 : x0;
      LensPixel v = lens_mix(lens_mix(a[x0],a[x1],x-x0),
                             lens_mix(b[x0],b[x1],x-x0),y-y0);
      if (v.weight <= 1e-12f) continue;
      float t = sat((r*r - previous*previous)*inv);
      result[k] = mix(result[k], mul(v.rgb, 1/v.weight), t);
    }
  }
}

static Vec project(View *v, Vec p) {
  Vec u = sub(p, v->eye);
  float d = dot(u, v->front), s = v->f / fmaxf(d, .001f);
  return (Vec){v->w * .5f + s * dot(u, v->right),
               v->h * .5f - s * dot(u, v->up), d};
}
#ifdef WW_GROWTH
#include "growth_raster.h"
#endif
typedef struct {
  Vec center, rgb;
  float scale, detail, fine;
} Stone;
static Vec stone_light(View *, const Stone *, Vec, int, int, float);
static inline void raster_surface(View *v, Vertex a, Vertex b, Vertex c, const Stone *stone, int spans) {
  if (a.p.z < .001f || b.p.z < .001f || c.p.z < .001f)
    return;
  int l = fmaxf(0, fminf(a.p.x, fminf(b.p.x, c.p.x))),
      r = fminf(v->w - 1, fmaxf(a.p.x, fmaxf(b.p.x, c.p.x)));
  int t = fmaxf(0, fminf(a.p.y, fminf(b.p.y, c.p.y))),
      bot = fminf(v->h - 1, fmaxf(a.p.y, fmaxf(b.p.y, c.p.y)));
#ifdef WW_GROWTH
  if(high){if(t<low)t=low;if(bot>=high)bot=high-1;}
#endif
  if (l > r || t > bot)
    return;
  Vec u = sub(b.p, a.p), w = sub(c.p, a.p);
  float det = u.x * w.y - u.y * w.x;
  if (fabsf(det) < 1e-6f)
    return;
  // Between the lowest and highest vertices the long edge is linear.
  // The third vertex gives the largest signed horizontal departure from
  // that line, so a parallel strip encloses every triangle sample. Keep
  // the original edge tests, interpolation and depth order inside it.
  float slope = 0, origin = 0, left = 0, right = 0;
  int narrow = spans && r - l >= 12 && bot - t >= 2;
  if (narrow) {
    Vec lo = a.p, mid = b.p, hi = c.p;
    if (lo.y > mid.y) { Vec tmp = lo; lo = mid; mid = tmp; }
    if (mid.y > hi.y) { Vec tmp = mid; mid = hi; hi = tmp; }
    if (lo.y > mid.y) { Vec tmp = lo; lo = mid; mid = tmp; }
    origin = lo.y;
    slope = (hi.x - lo.x) / (hi.y - lo.y);
    float side = mid.x - lo.x - slope * (mid.y - lo.y);
    // Include half-pixel centres, rounding and the 1e-5 edge tolerance.
    float pad = 1.f + .0001f * (fabsf(u.x) + fabsf(w.x));
    left = lo.x + fminf(0, side) - pad;
    right = lo.x + fmaxf(0, side) + pad;
    narrow = right - left < r - l;
  }
  for (int j = t; j <= bot; j++) {
    int start = l, end = r;
    if (narrow) {
      float shift = (j + .5f - origin) * slope;
      start = fminf(r + 1, fmaxf(l, shift + left));
      end = fmaxf(-1, fminf(r, shift + right));
    }
    for (int i = start; i <= end; i++) {
      float x = i + .5f - a.p.x, y = j + .5f - a.p.y;
      float m = (x * w.y - y * w.x) / det, n = (y * u.x - x * u.y) / det;
      if (m < -.00001f || n < -.00001f || m + n > 1.00001f)
        continue;
      int k = j * v->w + i;
      float p = (1 - m - n) / a.p.z, q = m / b.p.z, s = n / c.p.z,
            z = 1 / (p + q + s);
      if (z >= v->depth[k])
        continue;
      v->depth[k] = z;
      Vec value = mul(add(add(mul(a.c, p), mul(b.c, q)), mul(c.c, s)), z);
      v->rgb[k] = stone ? stone_light(v, stone, value, i, j, z) : value;
    }
  }
}
#ifdef WW_GROWTH
static void raster(View *v, Vertex a, Vertex b, Vertex c) {
#else
static void triangle(View *v, Vertex a, Vertex b, Vertex c) {
#endif
  raster_surface(v, a, b, c, NULL, 0);
}
// Interpolate the plant's prelit corner attributes across each triangle.
void seed_mesh(View *v, int count, const Vertex *vertices) {
  for (int i=0; i<count; ++i, vertices+=3) {
    Vertex a=vertices[0], b=vertices[1], c=vertices[2];
    a.p=project(v,a.p);
    b.p=project(v,b.p);
    c.p=project(v,c.p);
    triangle(v,a,b,c);
  }
}
static void face(View *v, Vec a, Vec b, Vec c, Vec rgb, float translucency) {
  Vec normal = unit(cross(sub(b, a), sub(c, a)));
  if (dot(normal, sub(v->eye, a)) < 0)
    normal = mul(normal, -1);
  float lambert = dot(normal, v->sun);
  float diffuse = .45f + .68f * (sat(lambert) + translucency * sat(-lambert)) +
                  .13f * normal.z;
  Vec color = mul(rgb, diffuse);
  float spec =
      powf(sat(dot(normal, unit(add(v->sun, unit(sub(v->eye, a)))))), 28);
  color = add(color, mul((Vec){.78, .89, 1}, (.023f + .055f * v->wet) * spec));
  triangle(v, (Vertex){project(v, a), color}, (Vertex){project(v, b), color},
           (Vertex){project(v, c), color});
}
void objects(View *v, int count, Vec *points, Vec *colors, float trans) {
  for (int i = 0; i < count; i++, points += 3)
    face(v, points[0], points[1], points[2], colors[i], trans);
}
// Entry and visit cameras share a large static field. Reject only faces
// whose projected bounding box cannot cover the raster. Keep draw order.
void field_objects(View *v, int count, Vec *points, Vec *colors, float trans) {
  for (int i=0; i<count; ++i, points+=3) {
    Vec a=project(v,points[0]), b=project(v,points[1]), c=project(v,points[2]);
    if (a.z<.001f || b.z<.001f || c.z<.001f) continue;
    if (fmaxf(a.x,fmaxf(b.x,c.x)) < -1 || fminf(a.x,fminf(b.x,c.x)) > v->w ||
        fmaxf(a.y,fmaxf(b.y,c.y)) < -1 || fminf(a.y,fminf(b.y,c.y)) > v->h) continue;
    face(v,points[0],points[1],points[2],colors[i],trans);
  }
}
typedef struct {
  Vec p, rgb, n;
  float cover, pool, fertility;
} Ground;
// Resolve fractures in world space even where the mesh is too coarse
// to represent their depth. Filter narrow seams by projected pixel size.
static float jitter(uint32_t v) {
  v ^= v >> 16;
  v *= 0x7feb352du;
  v ^= v >> 15;
  v *= 0x846ca68bu;
  v ^= v >> 16;
  return (v & 65535) / 65535.f;
}
// Use stone-local 3D coordinates so a moving grain carries its erosion with it.
// Each cavity ends inside its cell, with a soft lip and a concave normal.
static float cavities(Vec p, float weight, Vec *normal) {
  int x = floorf(p.x), y = floorf(p.y), z = floorf(p.z);
  uint32_t h = x*73856093u ^ y*19349663u ^ z*83492791u;
  float r = .13f + .23f*jitter(h);
  Vec q = sub(p, (Vec){x+.36f+.28f*jitter(h+1), y+.36f+.28f*jitter(h+2),
                       z+.36f+.28f*jitter(h+3)});
  q = mul(q, 1/r);
  float fall = sat(1-dot(q,q));
  *normal = sub(*normal, mul(q, 1.8f*weight*fall));
  // The worn lip catches light while the bottom stays occluded.
  return 1 + weight * fall * (.84f - 1.48f * fall);
}

static Vec stone_light(View *v, const Stone *stone, Vec n, int i, int j, float d) {
  Vec ray = add(v->front, add(mul(v->right,(i+.5f-v->w*.5f)/v->f),
                               mul(v->up,(v->h*.5f-j-.5f)/v->f)));
  n = unit(n);
  float shade = 1;
  if (stone->detail > 0) {
    Vec local = mul(add(sub(v->eye,stone->center),mul(ray,d)),stone->scale);
    shade = cavities(local,stone->detail,&n);
    shade *= cavities(add(mul(local,2.7f),(Vec){9,5,3}),stone->fine,&n);
    n = unit(n);
  }
  float diffuse = .54f + .57f*sat(dot(n,v->sun)) + .12f*n.z;
  float satin = powf(sat(dot(n,unit(sub(v->sun,unit(ray))))),7);
  Vec glint = mul((Vec){1,.94f,.86f}, (.001f+.004f*v->wet)*satin);
  return mul(add(mul(stone->rgb,diffuse),glint),shade);
}

// Project the edge midpoint towards both endpoint tangent planes. Adjacent
// triangles agree exactly and the collision cage stays unchanged.
static Vertex worn_mid(Vertex a, Vertex b) {
  Vec edge = sub(b.p,a.p);
  Vec bend = sub(mul(b.c,dot(edge,b.c)),mul(a.c,dot(edge,a.c)));
  return (Vertex){add(mul(add(a.p,b.p),.5f),mul(bend,.125f)),unit(add(a.c,b.c))};
}

static void worn_face(View *v, Stone *stone, Vertex a, Vertex b, Vertex c, int level) {
  if (level) {
    Vertex x=worn_mid(a,b), y=worn_mid(b,c), z=worn_mid(c,a);
    worn_face(v,stone,a,x,z,level-1);
    worn_face(v,stone,x,b,y,level-1);
    worn_face(v,stone,z,y,c,level-1);
    worn_face(v,stone,x,y,z,level-1);
    return;
  }
  a.p=project(v,a.p);
  b.p=project(v,b.p);
  c.p=project(v,c.p);
  raster_surface(v,a,b,c,stone,0);
}

void pebbles(View *v, int count, int faces, Vec *points, int8_t *normals, Vec *colors) {
  int stride=3*faces;
  for (int k=0;k<count;k++,points+=stride,normals+=3*stride) {
    Vec center={0};
    for (int i=0;i<stride;i++) center=add(center,sub(points[i],points[0]));
    center=add(points[0],mul(center,1.f/stride));
    float radius=0;
    for (int i=0;i<stride;i++) {
      Vec u=sub(points[i],center);
      radius=fmaxf(radius,dot(u,u));
    }
    radius=sqrtf(radius);
    Vec p=project(v,center);
    if (radius<=0 || p.z+radius<=0) continue;
    float pixels=v->f*radius/fmaxf(.001f,p.z);
    float margin=2*pixels+1;
    if (p.x < -margin || p.y < -margin || p.x > v->w+margin || p.y > v->h+margin) continue;
    // Dust on the small stones comes from the same damp bank.
    float cover = .68f*(1-smooth((radius-.15f)/.55f));
    Vec dust = mul((Vec){.408f,.274f,.169f},1-.57f*v->wet);
    dust.x *= 1+.33f*(1-v->day);
    dust.z *= 1-.30f*(1-v->day);
    Vec pigment = mix(colors[k],dust,cover);
    Stone stone={center,pigment,9/radius,smooth((pixels-12)/32),.68f*smooth((pixels-36)/65)};
    int level=0;
    // Keep the maximum chord error below a fraction of a delivery pixel.
    for (float error=pixels*10/faces; error>.32f && level<4; error*=.25f) level++;
    for (int i=0;i<stride;i+=3) {
      Vertex a[3];
      for (int j=0;j<3;j++) {
        int8_t *n=normals+3*(i+j);
        a[j]=(Vertex){points[i+j],unit((Vec){n[0],n[1],n[2]})};
      }
      worn_face(v,&stone,a[0],a[1],a[2],level);
    }
  }
}

// Damp fines around the seed. One periodic bed of mineral flakes, in mm.
// Bake once per native module. Concurrent shutter samples share read-only relief.
#include <pthread.h>
enum { SAND_N = 1024 };
static Vec sediment[SAND_N][SAND_N];
static pthread_once_t sediment_once = PTHREAD_ONCE_INIT;

static void prepare_sediment(void) {
  for (int y = 0; y < SAND_N; ++y)
    for (int x = 0; x < SAND_N; ++x)
      sediment[y][x] = (Vec){0, 0, .54f + .24f * jitter(y * SAND_N + x)};
  // Scatter successively coarser, flattened grains over the dark interstices.
  for (uint32_t i = 0; i < 91000; i++) {
    uint32_t seed = 7319 + 11 * i;
    int x = jitter(seed) * SAND_N, y = jitter(seed + 1) * SAND_N;
    float radius = (i < 81000 ? 2.1f : 4.5f) * (1 + 1.65f*jitter(seed + 2));
    float aspect = 1 + .86f*jitter(seed + 3);
    float a = 6.283185f*jitter(seed + 4), c = cosf(a), s = sinf(a);
    float tone = .68f + .99f*jitter(seed + 5);
    if (jitter(seed + 6) < .09f) tone *= 1.54f;
    float bevel = .12f + .22f*jitter(seed + 7);
    int reach = (int)ceilf(radius);
    for (int j = -reach; j <= reach; ++j)
      for (int k = -reach; k <= reach; ++k) {
        float u = (k*c+j*s)/radius, v = (j*c-k*s)*aspect/radius;
        float q = u*u+v*v + bevel*u*v*(u-v);
        if (q >= 1) continue;
        float rim = smooth((q-.45f)/.55f);
        Vec *grain = &sediment[(y+j)&(SAND_N-1)][(x+k)&(SAND_N-1)];
        *grain = (Vec){u*c-v*s, u*s+v*c, tone*(1-.45f*rim)};
      }
  }
}

// Prefer the neighbour on the same side of a silhouette. Camera-space
// reciprocal depth is affine across each triangle.
static float sand_slope(const float *z, int stride, int pos, int extent) {
  if (extent == 1) return 0;
  float left = pos ? z[-stride] : 0;
  float right = pos + 1 < extent ? z[stride] : 0;
  if (left <= 0 && right <= 0) return 0;
  if (right <= 0 || (left > 0 && fabsf(left-*z) < fabsf(right-*z)))
    return (*z-left)/left;
  return (right-*z)/right;
}

static Vec bank_normal(View *v, Vec ray, int i, int j) {
  const float *z = v->depth + j*v->w+i;
  float dx = sand_slope(z,1,i,v->w);
  float dy = sand_slope(z,v->w,j,v->h);
  Vec across = add(v->right,mul(ray,v->f*dx));
  Vec down = sub(mul(ray,v->f*dy),v->up);
  return unit(cross(across,down));
}

// Use the same mineral bed and physical grain size in each tangent plane.
static float mineral_tile(float a, float b, float sun_a, float sun_b) {
  float u = (a*.8f+b*.6f)/.0028f, w = (b*.8f-a*.6f)/.0028f;
  int x = (int)floorf(u), y = (int)floorf(w);
  float fx = u-x, fy = w-y;
  int mask = SAND_N-1, l = x&mask, r = (x+1)&mask;
  Vec *row = sediment[y&mask], *next = sediment[(y+1)&mask];
  Vec g = mix(mix(row[l],row[r],fx),mix(next[l],next[r],fx),fy);
  float light = (g.x*.8f-g.y*.6f)*sun_a+(g.x*.6f+g.y*.8f)*sun_b;
  return g.z*(1+.56f*light);
}

// A cohesive matrix with faint compressed strata and occasional inclusions.
static float earth_noise(float a, float b) {
  int x=floorf(a), y=floorf(b);
  uint32_t key=x*73856093u+y*19349663u;
  float u=smooth(a-x), v=smooth(b-y);
  float lo=(1-u)*jitter(key)+u*jitter(key+73856093u);
  key+=19349663u;
  float hi=(1-u)*jitter(key)+u*jitter(key+73856093u);
  return (1-v)*lo+v*hi-.5f;
}

static float packed_earth(float a, float z) {
  float warp=earth_noise(a*6,z*7);
  return .20f*warp + .17f*earth_noise(a*17,z*39+warp*2)
      + .13f*earth_noise(a*95,z*126+warp*5) + .08f*earth_noise(a*303,z*288);
}

static float bank_grit(Vec p, Vec n, Vec sun) {
  // Fade loose sand into vertex-lit earth at the lip. The exposed cut
  // carries a cohesive layer of packed earth, tiled along height and strike.
  float top = smooth((fabsf(n.z)-.56f)/.30f);
  float value = 0;
  if (top > 0)
    value = top*(mineral_tile(p.x,p.y,sun.x,sun.y)-1);
  if (top < 1) {
    float x = smooth((fabsf(n.x)-fabsf(n.y)+.36f)/.72f);
    float wall = 0;
    if (x > 0) wall += x*packed_earth(p.y,p.z);
    if (x < 1) wall += (1-x)*packed_earth(p.x,p.z);
    value += (1-top)*wall;
  }
  return value;
}

// The small variations in the topsoil pigment are sampled on the XY grid.
// Long faces stretch those samples into stripes. Keep a little vertex colour
// for continuity and light the compact subsoil using its height in the bank.
static Vec cut_colour(View *v, Vec base, Vec p, Vec n, float weight) {
  float wall = 1-smooth((fabsf(n.z)-.40f)/.40f);
  if (wall <= 0 || weight <= 0) return base;
  float strata = earth_noise(p.x*2.7f+p.y*1.9f,p.z*4);
  float open = smooth((p.z+.8f+.10f*strata)/1.12f);
  float light = (.34f+.32f*open+.14f*strata)*(1-.57f*v->wet);
  // Keep the warm fill local to the seed, as on the adjoining bank.
  float fill = (1-smooth((hypotf(p.x,p.y)-7)/18))*(1-v->day);
  Vec pigment = {.36f*(1+.33f*fill),.258f,.149f*(1-.30f*fill)};
  return mix(base,mul(pigment,light),.89f*wall*weight);
}

// Depth and mineral tables are immutable here. Each band writes only its
// own RGB rows. Join before drawing the seed or returning the View to Python.
typedef struct {
  View *view;
  float proximity;
  int count;
} SandBands;

static void sand_rows(void *context, size_t index) {
  SandBands *bands = context;
  View *v = bands->view;
  float proximity = bands->proximity;
  int end = v->h*(index+1)/bands->count;
  for (int j=v->h*index/bands->count; j<end; ++j) {
    Vec scan = add(v->front,mul(v->up,(v->h*.5f-j-.5f)/v->f));
    for (int i=0; i<v->w; ++i) {
      int k = j*v->w+i;
      float d = v->depth[k];
      if (d >= 60) continue;
      Vec ray = add(scan,mul(v->right,(i+.5f-v->w*.5f)/v->f));
      Vec p = add(v->eye,mul(ray,d));
      float fade = (1-smooth((d-12)/20))*(1-smooth((p.x*p.x+p.y*p.y-16)/100));
      float cut = proximity*(1-smooth((d-34)/26))*(1-smooth(v->pool));
      if (fade <= 0 && cut <= 0) continue;
      Vec n = bank_normal(v,ray,i,j);
      float pitch = d/v->f/fmaxf(.25f,fabsf(dot(ray,n)));
      v->rgb[k] = cut_colour(v,v->rgb[k],p,n,cut);
      fade *= proximity*(1-smooth((pitch-.003f)/.010f)) * (1-smooth(v->pool));
      // The broad variations in packed earth resolve farther than sand.
      if (fabsf(n.z)<.80f)
        fade += (cut*(1-smooth((pitch-.008f)/.016f))-fade)
                *(1-smooth((fabsf(n.z)-.4f)/.4f));
      if (fade <= 0) continue;
      v->rgb[k] = mul(v->rgb[k],1+fade*bank_grit(p,n,v->sun));
    }
  }
}

static void sand_detail(View *v, int count) {
  float proximity = 1-smooth((dot(v->eye,v->eye)-900)/700);
  if (proximity <= 0) return;
  pthread_once(&sediment_once, prepare_sediment);
#ifdef __APPLE__
  if (count > 1 && count <= 4) {
    SandBands bands = {v, proximity, count};
    dispatch_apply_f(count, dispatch_get_global_queue(0, 0), &bands, sand_rows);
    return;
  }
#endif
  SandBands single = {v, proximity, 1};
  sand_rows(&single, 0);
}

static float fissure(float x, float y, float pitch, float scale, float width) {
  float u = x / scale, v = y / scale;
  float a = u + .42f + .094f * sinf(6 * v) + .026f * sinf(23 * v + 13 * u) +
            .009f * sinf(61 * v - 37 * u);
  float b = v + .54f + .092f * sinf(7 * u) + .024f * sinf(17 * v - 21 * u) +
            .007f * sinf(56 * u + 42 * v);
  int i = floorf(a), j = floorf(b);
  float near = 10, second = 10;
  for (int m = i - 1; m <= i + 1; m++)
    for (int n = j - 1; n <= j + 1; n++) {
      uint32_t h = (uint32_t)m * 73856093u ^ (uint32_t)n * 19349663u;
      float dx = a - m - .13f - .74f * jitter(h + 73),
            dy = b - n - .13f - .74f * jitter(h + 89);
      float d = dx * dx + dy * dy;
      second = fminf(second, fmaxf(d, near));
      near = fminf(near, d);
    }
  float gap = (sqrtf(second) - sqrtf(near)) * scale;
  float w =
      width * (.96f + .33f * sinf(7 * u + 9 * v) + .2f * sinf(27 * u - 14 * v));
  float blur = fmaxf(w, 1.45f * pitch);
  return (1 - smooth(gap / blur)) * w / blur;
}
static void clay_rows(void *context, size_t index) {
  SandBands *bands = context;
  View *v = bands->view;
  float bare = 1 - smooth((v->age - 1) / 5);
  if (bare <= 0)
    return;
  int end = v->h*(index+1)/bands->count;
  for (int j = v->h*index/bands->count; j < end; j++)
    for (int i = 0; i < v->w; i++) {
      int k = j * v->w + i;
      float d = v->depth[k];
      if (d > 90000 || d < 45)
        continue;
      Vec ray = add(v->front, add(mul(v->right, (i + .5f - v->w * .5f) / v->f),
                                  mul(v->up, (v->h * .5f - j - .5f) / v->f)));
      Vec p = add(v->eye, mul(ray, d));
      float pitch = d / v->f / sqrtf(fmaxf(.11f, -ray.z));
      float r = hypotf(p.x, p.y);
      if (v->dry_plain) {
        // Resolve grit in world space even across long triangles on the
        // apron. Drop each band before it can shimmer on the pullback.
        float grain = .31f * earth_noise(p.x*.29f,p.y*.29f);
        if (pitch < 1.2f)
          grain += .40f * (1-smooth(pitch/1.2f)) * earth_noise(p.x*1.3f,p.y*1.3f);
        if (pitch < .21f)
          grain += .43f * (1-smooth(pitch/.21f)) * earth_noise(p.x*8,p.y*8);
        v->rgb[k] = mul(v->rgb[k],1+grain*smooth((d-45)/22)*smooth((r-4)/9)*(1-smooth(pitch/6)));
        if (r < 65) continue;
      }
      float line = fissure(p.x, p.y, pitch, 650, 18) * smooth((r - 65) / 185);
      if (v->dry_plain) line *= .48f;
      if (r > 350)
        line = fmaxf(line, .93f * fissure(p.x, p.y, pitch, 2650, 61) *
                               smooth((r - 350) / 900));
      if (r < 4000)
        line =
            fmaxf(line, .82f * fissure(p.x, p.y, pitch, 155, 4) *
                            smooth((r - 80) / 180) * smooth((4000 - r) / 2200));
      if (v->dry_plain) line *= .62f;
      float exposed = 1 - smooth((v->rgb[k].x - .14f) / .27f);
      v->rgb[k] = mul(v->rgb[k], 1 - .91f * bare * exposed * line *
                                         smooth((90000 - d) / 47000));
    }
}
// Interpolate overlapping air volumes at the blade or stem height.
static Vec airflow(View *v, Vec p, float height) {
  Vec flow = {0};
  if (!v->wind)
    return flow;
  int n = v->cells;
  for (int level = 0; level < 3; level++) {
    float x = p.x / v->scales[level], y = p.y / v->scales[level];
    float edge = fmaxf(fabsf(x), fabsf(y));
    if (edge >= .99999f)
      continue;
    x = (x + 1) * .5f * (n - 1);
    y = (y + 1) * .5f * (n - 1);
    int i = x, j = y;
    float u = x - i, w = y - j, f = sat((height - 6) / 29);
    float *a = v->wind + 2 * (level * 2 * n * n + j * n + i);
    for (int h = 0; h < 2; h++) {
      float weight = (h ? f : 1 - f) * smooth((1 - edge) * 5);
      for (int k = 0; k < 2; k++) {
        float *b = a + 2 * h * n * n + k;
        float speed = weight * ((1 - w) * ((1 - u) * b[0] + u * b[2]) +
                                w * ((1 - u) * b[2 * n] + u * b[2 * n + 2]));
        if (k)
          flow.y += speed;
        else
          flow.x += speed;
      }
    }
  }
  return mul(flow, 1 / sqrtf(1 + dot(flow, flow)));
}
void sample_air(View *v, Vec *location, Vec *result) {
  *result = airflow(v, *location, 35);
}
void terrain_bands(View *v, int nx, int ny, Ground *g, int bands) {
#ifdef WW_GROWTH
  begin_queue(v);
#endif
  Vertex *lines = malloc(2 * nx * sizeof(Vertex));
  for (int j = 0; j < ny; j++) {
    Vertex *row = lines + (j % 2) * nx, *prev = lines + (1 - j % 2) * nx;
    for (int i = 0; i < nx; i++, g++) {
      Vec p = g->p;
      float d = dot(sub(p, v->eye), v->front),
            dist = sqrtf(p.x * p.x + p.y * p.y);
      Vec base = g->rgb;
      float growth = smooth((v->age - 2.3f + 1.85f * g->fertility) / 5.8f) *
                     (.25f + .75f * g->cover);
      float close = smooth((dist - 45) / 1350);
      base = mix(base,
                 mix((Vec){.26, .22, .036}, (Vec){.041, .22, .029},
                     smooth(g->fertility * 1.25f)),
                 growth * (.32f + .68f * close));
      float water = v->wet * g->pool;
      // Diffuse skylight softens the long vertical shading bands on the cut.
      float cut = (1-smooth((fabsf(g->n.z)-.56f)/.30f))*(1-smooth((dist-5)/6));
      float irradiance = .47f + .72f * sat(dot(g->n, v->sun));
      base = mul(base, (irradiance + .55f*cut*(.68f-irradiance)) * (1-.57f*v->wet));
      Vec ray = unit(sub(v->eye, p));
      float sheen = powf(sat(dot(unit(add(ray, v->sun)), g->n)), 24);
      // Porous sand stays dark when damp. Standing water retains its own glint.
      float gloss = smooth((dist - 7) / 18);
      // Retain the dry dust pigment under the blue night grade. Blend in
      // neutral fill around the seed before adding any water reflections.
      float fill = (1 - gloss) * (1 - v->day);
      base.x *= 1 + .33f * fill;
      base.z *= 1 - .30f * fill;
      base = add(base, mul((Vec){.12, .136, .15}, v->wet * sheen * gloss));
      float puddle = water * smooth(v->pool);
      if (puddle > 0) {
        // Warm sky spans a broad arc. Only the tight glint tracks the sun.
        Vec reflected = {-ray.x, -ray.y, ray.z};
        float facing = sat(dot(reflected, v->solar));
        float fresnel = .0204f + .9796f * powf(1 - sat(ray.z), 5);
        float glint = powf(facing, 110);
        Vec sky = mix((Vec){.43, .265, .125}, (Vec){.86, .535, .23}, facing);
        Vec reflection = add(mul(sky, .52f + .66f * fresnel),
                             mul((Vec){1, .82, .49}, glint * .88f));
        reflection = mix((Vec){.103, .145, .194}, reflection,
                         smooth((v->solar.z + .32f) / .52f));
        base = mix(base, reflection, puddle * .81f);
      }
      if (growth > 0 && d > 500 && d < 20000) {
        Vec air = airflow(v, p, 7);
        base = mul(base, 1 + growth * (.32f * air.x - .25f * air.y));
      }
      float haze = .38f * (1 - expf(-fmaxf(0, d - 4500) / 165000)) +
                   .53f * smooth(d / 3500000);
      base = mix(base, (Vec){.36, .43, .52}, haze);
      row[i] = (Vertex){project(v, p), base};
      if (i && j) {
        triangle(v, prev[i - 1], prev[i], row[i - 1]);
        triangle(v, row[i - 1], prev[i], row[i]);
      }
    }
  }
#ifdef WW_GROWTH
  end_queue();
#endif
  free(lines);
  SandBands clay = {v, 0, 1};
#ifdef __APPLE__
  if (v->dry_plain && bands > 1 && bands <= 4) {
    clay.count = bands;
    dispatch_apply_f(bands, dispatch_get_global_queue(0, 0), &clay, clay_rows);
  } else
#endif
    clay_rows(&clay, 0);
  sand_detail(v, bands);
}

void terrain(View *v, int nx, int ny, Ground *g) {
  terrain_bands(v, nx, ny, g, 1);
}

typedef struct {
  Vec base;
  float kind, angle, start, size, fertility, first, count;
} Site;
// Each library instance borrows immutable stem-local samples owned by its
// Python object. Only the view carries shot-specific overrides.
typedef struct { Vec pos, normal, pigment; } BotanicalVertex;
typedef struct {
  float minimum;
  int rows, sides, count;
  const BotanicalVertex *mesh;
} BotanicalLevel;
static BotanicalLevel plants[2][4];

void plant_level(int scarlet,int level,float minimum,int rows,int sides,
                 int count,const BotanicalVertex *mesh) {
  plants[scarlet][level]=(BotanicalLevel){minimum,rows,sides,count,mesh};
}

static int plant_detail(View *v, int scarlet, float radius, float depth) {
  if (v->flower_role) return v->flower_role==3 ? 3 : v->flower_role-1;
  float pixels=v->f*radius/fmaxf(.001f,depth), blur=0;
  if (v->focus>0 && depth>radius) {
    float z=fminf(depth+radius,fmaxf(depth-radius,v->focus));
    blur=.5f*v->f*v->pupil*fabsf(1/v->focus-1/z);
  }
  float detail=pixels/fminf(5,fmaxf(1,blur));
  for(int i=3;i>0;--i) if(detail>=plants[scarlet][i].minimum)return i;
  return 0;
}

static Vec orient(Vec p,Vec x,Vec y,Vec z) {
  return add(add(mul(x,p.x),mul(y,p.y)),mul(z,p.z));
}

static void bloom(View *v, Vec center, float angle, float radius, int scarlet) {
  if(radius<.04f)return;
  Vec p=project(v,center);
  float margin=2*v->f*radius/fmaxf(.001f,p.z)+1;
  if(p.z+radius<=0 || p.x < -margin || p.y < -margin ||
     p.x>v->w+margin || p.y>v->h+margin)return;
  BotanicalLevel level=plants[scarlet][plant_detail(v,scarlet,radius,p.z)];
  Vec z=unit((Vec){.37f*cosf(angle),.37f*sinf(angle)-.26f,1});
  Vec y=unit(cross(z,(Vec){cosf(angle),sinf(angle),0})), x=cross(y,z);
  const BotanicalVertex *src=level.mesh;
  Vec eye=unit(sub(v->eye,center));
  for(int i=0;i<level.count;i++) {
    Vertex pts[3];
    for(int j=0;j<3;++j,++src) {
      Vec q=add(center,mul(orient(src->pos,x,y,z),radius));
      Vec n=orient(src->normal,x,y,z);
      if(dot(eye,n)<0)n=mul(n,-1);
      float light=dot(n,v->sun);
      float shade=.43f+.58f*(sat(light)+.4f*sat(-light))+.09f*n.z;
      pts[j]=(Vertex){project(v,q),mul(src->pigment,shade)};
    }
    triangle(v,pts[0],pts[1],pts[2]);
  }
}

static void stalk(View *v, Vec a, Vec b, float radius, Vec tint, int scarlet) {
  Vec d=unit(sub(b,a));
  float z=dot(sub(mix(a,b,.5f),v->eye),v->front);
  int level=plant_detail(v,scarlet,4*radius,z);
  int sides=plants[scarlet][level].sides;
  if(!sides){
    Vec w=mul(unit(cross(d,v->front)),radius);
    face(v,sub(a,w),add(a,w),sub(b,w),tint,.3f);
    face(v,add(a,w),sub(b,w),add(b,w),tint,.3f);
    return;
  }
  Vec x=unit(cross(d,fabsf(d.x)<.9f?(Vec){1,0,0}:(Vec){0,1,0})),y=cross(d,x);
  Vertex lo={0},hi={0};
  for(int i=0;i<=sides;i++){
    float angle=6.2831853f*i/sides;
    Vec n=add(mul(x,cosf(angle)),mul(y,sinf(angle)));
    Vec w=mul(n,radius),c=mul(tint,.5f+.58f*sat(dot(v->sun,n)));
    Vertex u={project(v,add(a,w)),c},r={project(v,add(b,w)),c};
    if(i){triangle(v,lo,hi,u);triangle(v,u,hi,r);}
    lo=u;hi=r;
  }
}

static void blade(View *v,Vec root,Vec axis,Vec side,float size,Vec green){
  float z=dot(sub(add(root,mul(axis,.5f)),v->eye),v->front);
  int rows=plants[1][plant_detail(v,1,3*size,z)].rows;
  Vertex prev[5]={0};
  int strips=rows>5?4:2;
  for(int j=0;j<=rows;j++){
    float u=.5f-.5f*cosf(3.14159265f*j/rows);
    Vec mid=add(root,mul(axis,u));
    mid.z+=size*(2*u+1.55f*sinf(3.14159265f*u));
    float width=2.1f*size*sqrtf(fmaxf(0,4*u*(1-u)))*(1.2f-.48f*u);
    Vertex left={0},old={0};
    for(int k=0;k<=strips;k++){
      float w=2.f*k/strips-1;
      Vec pos=add(mid,mul(side,w*width));
      pos.z+=width*(.19f*w*w+.07f*w*sinf(5*u));
      float tint=.67f+.29f*u+.11f*w+.13f*(w==0)+.04f*cosf(39*u-5*fabsf(w));
      Vertex cur={project(v,pos),mul(green,tint)};
      if(j&&k){triangle(v,old,prev[k],left);triangle(v,left,prev[k],cur);}
      old=prev[k];prev[k]=cur;left=cur;
    }
  }
}

void wildflowers(View *v,int n,Vec *pairs,int scarlet,float dry){
  float radius=(scarlet?6.f:3.f)*(1-smooth(dry));
  Vec tint=mix((Vec){.068,.16,.021},(Vec){.17,.105,.04},dry);
  for(int i=0;i<n;i++){
    Vec a=pairs[2*i],b=pairs[2*i+1];
    Vec p=project(v,mix(a,b,.5f));
    float margin=v->f*90/fmaxf(.001f,p.z);
    if(p.z < -50 || p.x < -margin || p.x>v->w+margin || p.y < -margin || p.y>v->h+margin)continue;
    stalk(v,a,b,.38f,tint,scarlet);
    bloom(v,b,i*2.399963f,radius,scarlet);
  }
}

static void runner(View *v, Site s, float pixels, Vec green) {
  float growth = smooth((v->age - 16 - s.start) / 85);
  if (growth <= 0 || pixels < 1.4f)
    return;
  float size = growth * s.size;
  Vec air = airflow(v, s.base, 22);
  Vec along = {cosf(s.angle), sinf(s.angle), 0};
  Vec across = {-along.y, along.x, 0};
  Vec m = s.base;
  float delay = 108 + 5 * s.start + 18 * sinf(s.angle * 13) - 11 * s.fertility;
  for (int k = 1; k <= 4; k++) {
    float u = k * .25f;
    Vec node = add(s.base, mul(along, 14 * size * u));
    node.z += size * (7 * u + 11 * u * u);
    node = add(node, mul(air, 2.5f * u * u));
    stalk(v,m,node,.24f*size,green,1);
    m = node;
    Vec axis = k % 2 ? across : along;
    for (int sign = -1; sign <= 1; sign += 2) {
      Vec leaf = mul(axis, sign * size * (8 - .6f * k));
      blade(v,node,leaf,k%2?along:across,size,green);
    }
    if (k == 3 || (k == 4 && cosf(7 * s.angle) > .52f)) {
      float grow = smooth((v->age - delay - 8 * (k - 3) + 12) / 15);
      if (grow <= 0)
        continue;
      Vec tip = add(node, mul(axis, (k == 3 ? -1 : 1) * 8 * size * grow));
      tip.z += size * grow * 8;
      tip = add(tip, mul(air, grow * 1.2f));
      stalk(v,node,tip,.16f*size,green,1);
      float opened = smooth((v->age - delay - 8 * (k - 3)) / 8);
      bloom(v, tip, s.angle + k, 3.65f * size * opened, 1);
    }
  }
}

// Leafless scapes with compact bud clusters above neighbouring rosettes.
static void bolt(View *v, Site s, float pixels) {
  float start = 86 + 19 * sinf(s.angle * 4) + s.start * 2.5f;
  float t = smooth((v->age - start) / 62);
  if (t <= 0 || pixels < 2)
    return;
  float h = t * 46 * s.size;
  Vec air = airflow(v, s.base, h), m = s.base;
  float radius = .15f * s.size * t;
  Vec green = {.095, .161, .028};
  for (int k = 1; k <= 6; k++) {
    float u = k / 6.f;
    Vec tip = add(s.base, mul(air, h * .15f * u * u));
    tip.x += h * u * u * .14f * cosf(s.angle);
    tip.y += h * u * u * .14f * sinf(s.angle);
    tip.z += h * u;
    stalk(v,m,tip,radius,green,0);
    m = tip;
  }
  for (int b = 0; b < 4; b++) {
    float a = b * 2.4f + s.angle;
    Vec bud = add(m, (Vec){t * cosf(a), t * sinf(a), t * (b * .38f - .6f)});
    stalk(v,m,bud,.55f*radius,green,0);
    float open = smooth((v->age - start - 44 - 4 * b) / 7);
    if (open > 0)
      bloom(v, bud, a, 1.8f * open, 0);
    float r = t*(.41f-.23f*open);
    Vec neck=add(bud,(Vec){0,0,-r});
    stalk(v,neck,bud,r,green,0);
    stalk(v,bud,add(bud,(Vec){0,0,r*.8f}),.72f*r,mul(green,1.35f),0);
  }
}
typedef struct {
  float nx, ny, gap, top;
} Rock;

// The crown lies on the outside of every support plane. Pull low vertices
// toward it until they clear every face. Release the tip above the stone.
static Vec drape(Vec point, Site s, Rock *rocks, float segment) {
  Vec d = sub(point, s.base);
  float scale = 1;
  for (int i = 0; i < (int)s.count; i++) {
    Rock r = rocks[i];
    float inward = -r.nx * d.x - r.ny * d.y;
    float free = r.gap - .1f;
    if (inward <= free)
      continue;
    float over = smooth((point.z - r.top - segment) / fmaxf(segment, 1.f));
    scale = fminf(scale, over + (1 - over) * free / inward);
  }
  point.x = s.base.x + d.x * scale;
  point.y = s.base.y + d.y * scale;
  return point;
}

// Vegetative tillers. Dimensions in mm, age in simulated days since emergence.
static Vertex fibre(View *v, Vec p, Vec n, Vec tangent, Vec pigment) {
  Vec view = unit(sub(v->eye, p));
  if (dot(view, n) < 0)
    n = mul(n, -1);
  float light = dot(n, v->sun);
  Vec h = unit(add(view, v->sun));
  float along = dot(h, tangent);
  float shine = powf(sat(dot(n, h)), 12) * expf(-64 * along * along);
  Vec lit =
      mul(pigment, .44f + .74f * (sat(light) + .58f * sat(-light)) + .1f * n.z);
  return (Vertex){
      project(v, p),
      add(lit, mul((Vec){.86f, 1, .81f}, (.085f + .16f * v->wet) * shine))};
}

// Art-directed intervals in days. The field supplies each seed's emergence
// date.
typedef struct {
  float expansion, leafInterval, firstTiller, tillerInterval, fill;
} GrassTiming;
static const GrassTiming silver = {6, 3.4f, 6, 2.5f, 100},
                         blue = {4, 2.3f, 4, 1.65f, 63};

// A local grid of swept blade sections for macro views. Store complete
// blades only, so a growing tip never collides with its own preceding row.
typedef struct {
  Vec p, d;
  float inv, r;
  int next;
} BladeSegment;
typedef struct {
  int heads[65536];
  BladeSegment *items;
  int count, capacity;
} Canopy;
static unsigned cell(int x, int y, int z) {
  return ((unsigned)x * 73856093u ^ (unsigned)y * 19349663u ^
          (unsigned)z * 83492791u) &
         65535u;
}
static void remember(Canopy *c, Vec *path, float *radius, int n) {
  if (c->count + n >= c->capacity) {
    int size = c->capacity ? 2 * c->capacity : 4096;
    BladeSegment *more = realloc(c->items, size * sizeof(*more));
    if (!more)
      return;
    c->items = more;
    c->capacity = size;
  }
  for (int j = 1; j <= n; j++) {
    Vec a = path[j - 1], d = sub(path[j], a), p = add(a, mul(d, .5f));
    unsigned h = cell(floorf(p.x / 4), floorf(p.y / 4), floorf(p.z / 4));
    c->items[++c->count] =
        (BladeSegment){a, d, 1 / (dot(d, d) + 1e-12f),
                       .5f * (radius[j] + radius[j - 1]), c->heads[h]};
    c->heads[h] = c->count;
  }
}
static Vec deflect(Canopy *c, Vec p, float radius, Vec previous, float step) {
  Vec push = {0};
  float weight = 0;
  int x = floorf(p.x / 4), y = floorf(p.y / 4), z = floorf(p.z / 4);
  for (int a = x - 1; a <= x + 1; a++)
    for (int b = y - 1; b <= y + 1; b++)
      for (int d = z - 1; d <= z + 1; d++) {
        for (int i = c->heads[cell(a, b, d)]; i; i = c->items[i].next) {
          BladeSegment s = c->items[i];
          Vec u = sub(p, s.p);
          float t = sat(dot(u, s.d) * s.inv);
          Vec delta = sub(u, mul(s.d, t));
          float r = radius + s.r + .045f, dist2 = dot(delta, delta);
          if (dist2 >= r * r)
            continue;
          float dist = sqrtf(dist2 + 1e-8f);
          Vec prior = sub(previous, s.p);
          prior = sub(prior, mul(s.d, sat(dot(prior, s.d) * s.inv)));
          Vec dir = unit(add(delta, mul(prior, 2.4f)));
          float w = (r - dist) / r;
          push = add(push, mul(dir, w * (r - dot(dir, delta))));
          weight += w;
        }
      }
  return mul(push, 1.f / fmaxf(.16f, fmaxf(weight, sqrtf(dot(push, push)) /
                                                       (step + .0001f))));
}

#ifdef WW_GROWTH
static _Thread_local const float *field_times,*shoot_times;
// Perennial attributes in site order. Only field age changes per sample.
void tuft_bindings(int n,Site *sites,float *out){
  for(int i=0;i<n;i++,out+=12){
    Site s=sites[i];
    GrassTiming timing=s.kind==2?silver:blue;
    out[10]=timing.expansion;
    out[11]=s.kind==2?.40f:1.55f;
    out[0]=s.start;
    out[1]=.83f+.26f*s.fertility+.09f*cosf(3*s.angle);
    for(int b=0;b<8;b++){
      float phase=s.angle+2.39996f*b;
      out[2+b]=b?timing.firstTiller+b*timing.tillerInterval+1.2f*sinf(phase):0;
    }
  }
}
#endif
static void tuft(Canopy *canopy, View *v, Site s, Rock *rocks, Vec air,
                 float pixels, float age, float edge, float pale, int spans) {
  int fine = s.kind == 2;
  GrassTiming timing = fine ? silver : blue;
  float speed = (.83f + .26f * s.fertility + .09f * cosf(3 * s.angle));
  float days = age * speed;
#ifdef WW_GROWTH
  if(shoot_times)days=shoot_times[0];
#endif
  float late = smooth(days / timing.fill);
  float length = s.size * (fine ? 11 : 8.5f) * (1 + .46f * late) *
                 (1 + .54f * edge * late);
  // Contact solving depends on angular size, not the supersampling grid.
  float contactPixels = pixels * 576.f / v->w;
  // Retain extra geometric detail for UHD without promoting every blade
  // in a distant field to the full macro tessellation.
  pixels *= sqrtf(576.f / v->w);
  if (v->grass_role) pixels = v->grass_role==1?3:(v->grass_role==2?46:181);
  int shoots = pixels < 2 ? 1 : pixels < 4 ? 2 : fine ? 8 : 7;
  int rows = pixels > 90 ? 24 : pixels > 30 ? 13 : pixels > 5 ? 6 : 2;
  int strips = pixels > 180  ? (fine ? 6 : 16)
               : pixels > 45 ? (fine ? 3 : 6)
               : pixels > 10 ? 2
                             : 1;
  Vec up = {0, 0, 1};
  Vec green = fine ? (Vec){.079, .186, .046} : (Vec){.145, .295, .044};
  green = mix(green, (Vec){.33, .295, .064}, pale * .75f);
  for (int b = 0; b < shoots; b++) {
    float phase = s.angle + 2.39996f * b;
    float t = days - (b ? timing.firstTiller + b * timing.tillerInterval +
                              1.2f * sinf(phase)
                        : 0);
#ifdef WW_GROWTH
    if(shoot_times)t=shoot_times[b];
#endif
    if (t <= 0)
      continue;
    float growth = smooth(t / timing.expansion);
#ifdef WW_GROWTH
    if(shoot_times)growth=shoot_times[8+b];
#endif
    float span = length * (b ? .79f + .16f * cosf(phase * 3) : 1);
    Vec axis = {cosf(phase), sinf(phase), 0};
    Vec root = s.base;
    if (b)
      root = add(root, mul(axis, span * growth * .026f));
    if (s.count)
      root = drape(root, s, rocks, 64);
    float lean = b ? (fine ? .40f : 1.55f) * growth : .07f;
#ifdef WW_GROWTH
    if(shoot_times && b)lean=shoot_times[16+b];
#endif
    Vec shoot = add(up, add(mul(axis, lean), mul(air, .07f)));
    Vec base =
        mix((fine ? (Vec){.38, .29, .15} : (Vec){.25, .35, .066}),
            (Vec){.29, .041, .034}, fine ? .76f + .22f * sinf(phase) : .06f);
    Vec last = root;
    for (int k = 0; k < 4; k++) {
      float since = t - k * timing.leafInterval;
      if (since <= 0)
        break;
      float leaf = smooth(since / timing.expansion);
      float height = span * (k ? .085f : .09f) * leaf;
      Vec collar = add(last, mul(shoot, height));
      if (s.count)
        collar = drape(collar, s, rocks, 64);
      float a = phase + k * 3.141593f + .18f * sinf(phase + k) + (b ? .78f : 0);
      Vec out = {cosf(a), sinf(a), 0}, side = {-out.y, out.x, 0};
      // The two ranks twist outward as a lateral shoot fans away from the
      // crown.
      if (b)
        out = unit(add(out, mul(axis, (k % 2 ? 1.52f : .1f))));
      side = (Vec){-out.y, out.x, 0};
      float width =
          span * (fine ? .013f : .064f) * (.55f + .45f * leaf) * (1 - .07f * k);
      float len = span * leaf * (.84f + .14f * sinf(phase + 1.7f * k));
      Vec pigment = mul(green, .82f + .14f * cosf(phase + k) + .06f * k);
      pigment = mix(pigment, (Vec){.045, .153, .043},
                    (fine ? .12f : .53f) * (1 - k / 3.f));
      Vec neck = mix(base, pigment, .09f + .22f * k);
      if (pixels > 5) {
        // Flattened sheaths surround the shoot below each collar.
        float radius = span * (fine ? .017f : .031f) * (1 - .10f * k) * growth;
        if (pixels > 45) {
          Vec lo = {0}, hi = {0};
          for (int l = 0; l <= 8; l++) {
            float angle = a + .13f + l * .75f;
            Vec r = mul((Vec){cosf(angle), sinf(angle), 0}, radius);
            Vec x = add(last, r), y = add(collar, mul(r, .94f));
            if (l) {
              Vec tint = mix(neck, pigment, .059f * l);
              face(v, lo, hi, x, tint, .4f);
              face(v, x, hi, y, tint, .4f);
            }
            lo = x;
            hi = y;
          }
        } else {
          Vec w = mul(v->right, radius);
          face(v, sub(last, w), add(last, w), sub(collar, w), neck, .35);
          face(v, add(last, w), add(collar, w), sub(collar, w), neck, .35);
        }
        if (pixels > 70) {
          // Membranous ligule on the inner side of the blade.
          Vec rim = mul(side, width * (fine ? .58f : .44f));
          Vec middle =
              add(collar, mul(shoot, span * leaf * (fine ? .053f : .049f)));
          Vec lip = mix(collar, middle, .72f);
          Vec left = sub(collar, rim), right = add(collar, rim);
          Vec ivory = {.52f, .58f, .31f};
          face(v, left, right, middle, ivory, .8f);
          face(v, left, middle, sub(lip, mul(rim, .78f)), ivory, .8f);
          face(v, middle, right, add(lip, mul(rim, .78f)), ivory, .8f);
        }
      }
      last = collar;
      Vec path[25], offset = {0};
      float radii[25];
      float contact = canopy ? smooth((contactPixels - 38) / 26) : 0;
      Vertex prev[17], cur[17];
      float opening =
          leaf * (1 - .225f * k) * (.92f + .17f * sinf(phase + 2 * k));
      float dry = smooth((t - 36 - 17 * k) / 70) * (.47f + .48f * pale);
      for (int j = 0; j <= rows; j++) {
        float u = (float)j / rows;
        float across = opening * (fine ? .58f : 1.13f) + .23f * edge * late;
        float arch = (fine ? .33f : .68f) * opening - .25f * edge;
        float ripple = (!fine && rows > 10)
                           ? .009f * sinf(45 * u + phase) *
                                 expf(-65 * (u - .52f) * (u - .52f))
                           : 0;
        Vec m = add(collar, mul(out, len * u * across * (.32f + .68f * u)));
        m.z += len * (u * (1 - arch * u) + ripple);
        m = add(m, mul(air, len * u * u * (fine ? .42f : .32f)));
        Vec tangent = unit(add(add(mul(out, across * (.32f + 1.36f * u)),
                                   mul(up, 1 - 2 * arch * u)),
                               mul(air, u * (fine ? .84f : .64f))));
        Vec normal = unit(cross(tangent, side));
        Vec lateral = unit(cross(normal, tangent));
        float twist = .43f * u * sinf(phase * 3 + k);
        lateral = unit(add(lateral, mul(normal, twist)));
        normal = unit(cross(tangent, lateral));
        float boat = fine ? 0 : smooth((u - .87f) / .13f);
        float fold = fine ? .88f : .17f + .72f * boat + .29f * (1 - leaf);
        m.z += boat * .018f * len;
        float half = width * (.53f + .47f * smooth(u * 8)) *
                     (fine ? 1 - .94f * u * u : 1 - .08f * u - .88f * boat);
        if (contact > 0) {
          float segment = 1.5f * len / rows + .1f;
          if (s.count)
            m = drape(m, s, rocks, segment);
          radii[j] = half * (fine ? 1.17f : 1.03f);
          if (j) {
            offset = mul(offset, .95f);
            float force = contact * smooth(u * 9);
            for (int iter = 0; iter < 4; iter++) {
              Vec pushed = add(m, offset);
              Vec correction = deflect(canopy, pushed, radii[j], path[j - 1],
                                       len / rows * .62f);
              offset =
                  add(offset, mul(correction, force * (iter ? .61f : .94f)));
            }
            float pressure = sat(sqrtf(dot(offset, offset)) / (half + .01f));
            half *= 1 - .38f * pressure;
            m = add(m, offset);
            if (s.count)
              m = drape(m, s, rocks, segment);
          }
          path[j] = m;
        }
        Vec col = mix(neck, pigment, smooth(u * 5));
        col = mul(col, .82f + .28f * u);
        col = mix(col, (Vec){.44, .25, .073}, dry * smooth((u - .68f) * 3.2f));
        for (int h = 0; h <= strips; h++) {
          float x = 2.f * h / strips - 1;
          float ridge = fine ? x * x : fabsf(x);
          float groove = (!fine && strips >= 6 &&
                          (h == strips / 2 - 1 || h == strips / 2 + 1))
                             ? 1
                             : 0;
          Vec p = add(m, mul(lateral, x * half));
          p = add(p, mul(normal, half * (fold * ridge - .035f * groove)));
          if (s.count)
            p = drape(p, s, rocks, 1.5f * len / rows + .1f);
          float rib = strips >= 6 ? .13f * sinf(17 * x) : 0;
          Vec n = unit(
              add(normal, mul(lateral, -fold * x * (fine ? 2 : 1.6f) + rib)));
          cur[h] =
              fibre(v, p, n, tangent,
                    mul(col, 1 - .24f * groove + .09f * ridge + rib * .4f));
          if (j && h) {
#ifdef WW_GROWTH
            triangle(v, prev[h - 1], prev[h], cur[h - 1]);
            triangle(v, cur[h - 1], prev[h], cur[h]);
#else
            raster_surface(v, prev[h - 1], prev[h], cur[h - 1], NULL, spans);
            raster_surface(v, cur[h - 1], prev[h], cur[h], NULL, spans);
#endif
          }
        }
        for (int h = 0; h <= strips; h++)
          prev[h] = cur[h];
      }
      if (contact > 0)
        remember(canopy, path, radii, rows);
    }
  }
}

static void draw_meadow(View *v, int n, Site *sites, Rock *rocks, int spans) {
#ifdef WW_GROWTH
  begin_queue(v);
#endif
  Canopy *canopy = calloc(1, sizeof(Canopy));
  for (int i = 0; i < n; i++) {
    Site s = sites[i];
    float age = v->age - s.start;
    if (age <= 0)
      continue;
    float mature = smooth(age / (3.6f + .75f * cosf(3 * s.angle))),
          late = smooth(age / (107 + 19 * cosf(s.angle)));
    int grass = s.kind >= 2;
    float length =
        s.size * (grass ? (s.kind == 2 ? 11 : 8.5f) * (mature + .46f * late)
                        : (6 * mature + late * (s.kind == 0 ? 10 : 6)));
    Vec p = project(v, s.base);
    if (p.z <= 0)
      continue;
    float pixels = v->f * length / p.z;
    float margin = s.kind == 0 ? 2.8f * pixels : pixels;
    if (p.x < -margin || p.y < -margin || p.x > v->w + margin ||
        p.y > v->h + 5 * pixels || pixels < .48)
      continue;
    if (s.kind == 1)
      bolt(v, s, pixels);
    Vec air = airflow(v, s.base, 7);
    float shade = .72 + .21 * sinf(7 * s.angle) + .17 * air.x - .13 * air.y;
    Vec green =
        mul(grass ? (Vec){.134, .263, .028} : (Vec){.061, .215, .026}, shade);
    float pale = (1 - smooth(s.fertility * 1.65f)) * smooth(age / 8);
    green = mix(green, mul((Vec){.36f, .28f, .041f}, shade), .82f * pale);
    if (s.kind == 0)
      runner(v, s, pixels, green);
    int steps = plants[s.kind==0][plant_detail(v,s.kind==0,length*.4f,p.z)].rows;
    if (s.count && pixels > 4)
      steps = steps < 9 ? 9 : steps;
    float edge = 0;
    Rock *nearby = rocks + (int)s.first;
    if (grass)
      for (int k = 0; k < (int)s.count; k++)
        edge = fmaxf(edge, smooth((14 - nearby[k].gap) / 10));
    if (grass) {
#ifdef WW_GROWTH
      shoot_times=field_times?field_times+24*i:NULL;
#endif
      tuft(canopy, v, s, nearby, air, pixels, age, edge, pale, spans);
      continue;
    }
    int blades = pixels < 2 ? 4 : 9;
    for (int b = 0; b < blades; b++) {
      float theta = s.angle + 2.4 * b;
      Vec out = {cosf(theta), sinf(theta), 0}, side = {-out.y, out.x, .05};
      float len = length * (.72 + .28 * cosf(.67 * b + s.angle));
      Vec root = s.base;
      Vec a = root, c = root, ridge = root;
      a.z -= .08;
      c.z -= .08;
      for (int j = 0; j <= steps; j++) {
        float u = (float)j / steps;
        Vec m = add(root, mul(out, len * u));
        m.z += len * u * (.55 - .3 * u) + .025;
        float bend = len * u * u * .12f * (.84f + .16f * cosf(theta));
        m = add(m, mul(air, bend));
        m.z -= bend * .32f * dot(air, air);
        float width = length * .176 * (.015 + sinf(u * 3.14));
        Vec x = add(m, mul(side, width)), y = sub(m, mul(side, width));
        if (s.count) {
          float segment = 1.42f * len / steps + .1f;
          x = drape(x, s, nearby, segment);
          y = drape(y, s, nearby, segment);
        }
        Vec col = mul(green, .5 + .7 * u);
        if (j) {
          if(steps>=5) {
            m.z += .12f*width;
            if(s.count)m=drape(m,s,nearby,1.42f*len/steps+.1f);
            face(v,a,ridge,x,col,.47f);
            face(v,ridge,x,m,col,.47f);
            face(v,ridge,c,m,mul(col,.89f),.47f);
            face(v,c,m,y,mul(col,.89f),.47f);
          } else {
            face(v, a, c, x, col, .47);
            face(v, c, x, y, col, .47);
          }
        }
        ridge = m;
        a = x;
        c = y;
      }
    }
  }
#ifdef WW_GROWTH
  end_queue();
#endif
  if (canopy) {
    free(canopy->items);
    free(canopy);
  }
}

void meadow(View *v, int n, Site *sites, Rock *rocks) {
  draw_meadow(v, n, sites, rocks, 0);
}
#ifndef WW_GROWTH
void meadow_spans(View *v, int n, Site *sites, Rock *rocks) {
  draw_meadow(v, n, sites, rocks, 1);
}
#endif

// Estimate contact shadows along the projected light ray. Limit the search
// to nearby depth layers, so the far ridge cannot shade a nearby leaf.
#ifdef WW_GROWTH
void timed_meadow(View *v,int n,Site *sites,Rock *rocks,const float *times){
  field_times=times;
  meadow(v,n,sites,rocks);
  field_times=shoot_times=NULL;
}
void shadow_pose(View *v,float *p){
  p[0]=v->w;p[1]=v->h;p[2]=v->f;
  p[3]=dot(v->sun,v->right);p[4]=-dot(v->sun,v->up);p[5]=dot(v->sun,v->front);
}
void shadow_rows(View *v,float *mask,int first,int last) {
#else
void shadows(View *v, float *mask) {
#endif
  float sx = dot(v->sun, v->right), sy = -dot(v->sun, v->up),
        sz = dot(v->sun, v->front);
#ifdef WW_GROWTH
  for (int j = first; j < last; j++)
#else
  for (int j = 0; j < v->h; j++)
#endif
    for (int i = 0; i < v->w; i++) {
      int k = j * v->w + i;
      float z = v->depth[k];
      if (z > 1e7)
        continue;
      float shade = 0;
      for (float a = 2; a < 85; a *= 1.37f) {
        float w = 1 + sz * a / v->f;
        int x = i + .5f + (sx - sz * (i - v->w * .5f) / v->f) * a / w;
        int y = j + .5f + (sy - sz * (j - v->h * .5f) / v->f) * a / w;
        if (x < 0 || x >= v->w || y < 0 || y >= v->h)
          break;
        float delta = (z * w - v->depth[y * v->w + x]) / z;
        float amount =
            smooth((delta - .002f) * 130) * smooth((.34f - delta) * 6);
        shade = fmaxf(shade, amount * (1 - a / 96));
      }
      mask[k] = shade;
    }
}

#include "strand_raster.h"
