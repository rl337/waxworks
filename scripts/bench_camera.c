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
  Vec rock_center, rock_radius;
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

// Independent signed pyramids leave a hard one-pixel contour where two
// blurred surfaces meet. Reconstruct fractional coverage only at depth
// jumps. Keep focused samples and continuous depth ramps unchanged.
void lens_edges(int w,int h,const float *sigma,Vec *image,Vec *rows) {
  if (w<3 || h<3) return;
  for (int y=0;y<h;y++) {
    Vec *out=rows+w*(y%2);
    for (int x=0;x<w;x++) {
      int k=y*w+x;
      Vec c=image[k];
      float s=sigma[k];
      if (fabsf(s)>.35f && x>0 && x<w-1 && y>0 && y<h-1) {
        const int offsets[4]={-1,1,-w,w};
        Vec delta={0};
        for(int a=0;a<4;a++) {
          int j=k+offsets[a];
          float t=sigma[j];
          float coverage=smooth((fminf(fabsf(s),fabsf(t))-.35f)/.85f);
          float jump=smooth((fabsf(s-t)-.5f)/1.5f);
          delta=add(delta,mul(sub(image[j],c),.16f*coverage*jump));
        }
        c=add(c,delta);
      }
      out[x]=c;
    }
    if(y) for(int x=0;x<w;x++) image[(y-1)*w+x]=rows[((y-1)%2)*w+x];
  }
  for(int x=0;x<w;x++) image[(h-1)*w+x]=rows[((h-1)%2)*w+x];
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
  float scale, detail, fine, clarity, depth_ratio;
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

// Same triangles, depth test and perspective interpolation as terrain_bands.
// The stationary storm camera needs just the retention channel, once per view.
void basin_pass(View *v, int nx, int ny, const Ground *g) {
  Vertex *lines = malloc(2 * nx * sizeof(Vertex));
  for (int j = 0; j < ny; j++) {
    Vertex *row = lines + (j % 2) * nx, *prev = lines + (1 - j % 2) * nx;
    for (int i = 0; i < nx; i++, g++) {
      row[i] = (Vertex){project(v, g->p), {g->pool, 0, 0}};
      if (i && j) {
        triangle(v, prev[i - 1], prev[i], row[i - 1]);
        triangle(v, row[i - 1], prev[i], row[i]);
      }
    }
  }
  free(lines);
}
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

// Thin-grain approximation in mm. Redistribute a bounded fraction of the
// directional term into a broad lobe and attenuate backlight along the
// local chord. Effective coefficients are artistic estimates for quartz.
// Shared response anchors for lithic, stained and milky grains. Pale
// fraction is a proxy inferred separately from each representation.
// Stable grain keys travel with the mesh through culling and deformation.
// Split the bed palette's 19% warm and 5% pale populations from opaque grit.
// Keys 0..2 are explicit reference specimens. Generated keys start at 3.
typedef struct { float clarity, depth_ratio, value; } Mineral;
static Mineral mineral(uint32_t key) {
  float u=jitter(key);
  if(key<3) return (Mineral){(float[]){0,.24f,.78f}[key],.82f,1};
  int kind=u<.76f ? 0 : (u<.95f ? 1 : 2);
  float wear=.65f+.35f*jitter(key+7919u);
  return (Mineral){(float[]){0,.24f,.78f}[kind],wear,(float[]){.95f,1.08f,1.46f}[kind]};
}

static float optical_path(float diameter, float cosine, float ratio) {
  return diameter*fmaxf(.07f,fabsf(cosine))*ratio;
}

float soil_reflectance(float wet) {
  // Normalised water coverage, pinned to the established wet and dry values.
  wet=sat(wet);
  return 1-.57f*wet*(1.35f-.35f*wet);
}

float mineral_scatter(float incident, float thickness, float clarity, float exposed) {
  float amount=sat(clarity)*sat(exposed);
  float attenuation=expf(-fmaxf(0,thickness)/.105f);
  float diffuse=sat(incident);
  float wrapped=sat((incident+.38f)/1.38f);
  return amount*attenuation*(.48f*(wrapped-diffuse)+.78f*sat(-incident));
}

// Continuous stone-local mineral inclusions. Shear the cavity lattice
// without changing the optical chord or moving the contact silhouette.
static float earth_noise(float a, float b);
static float stone_matrix(Vec local, float weight, float fine, Vec *n) {
  float a=earth_noise(local.x*.83f+local.z*.51f,local.y*.75f);
  float b=earth_noise(local.y*.96f+local.x*.32f,local.z*.87f);
  float c=earth_noise(local.z*1.2f-local.y*.36f,local.x*1.17f);
  Vec warped=add(local,(Vec){b,c,a});
  float shade=cavities(warped,.62f*weight,n);
  if(fine>0) {
    Vec chip=add(mul(warped,2.7f),(Vec){9,5,3});
    shade*=cavities(chip,.69f*fine,n);
    float x=earth_noise(chip.y,chip.z+chip.x*.61f);
    float y=earth_noise(chip.z,chip.x-chip.y*.42f);
    float z=earth_noise(chip.x,chip.y+chip.z*.38f);
    *n=add(*n,mul((Vec){x,y,z},.32f*fine));
    shade*=1+fine*(.23f*x+.14f*y+.09f*z);
  }
  *n=add(*n,mul((Vec){a,b,c},.17f*weight));
  return shade*(1+weight*(.18f*a+.12f*b+.09f*c));
}

static Vec stone_light(View *v, const Stone *stone, Vec n, int i, int j, float d) {
  Vec ray = add(v->front, add(mul(v->right,(i+.5f-v->w*.5f)/v->f),
                               mul(v->up,(v->h*.5f-j-.5f)/v->f)));
  n = unit(n);
  // Optical thickness follows the smooth body, independent of surface pits.
  float chord=optical_path(18.f/stone->scale,dot(n,unit(ray)),stone->depth_ratio);
  float shade = 1;
  if (stone->detail > 0) {
    Vec local = mul(add(sub(v->eye,stone->center),mul(ray,d)),stone->scale);
    shade = stone_matrix(local,stone->detail,stone->fine,&n);
    n = unit(n);
  }
  float incident=dot(n,v->sun);
  // Local optical chord in millimetres, independent of pigment.
  float clarity=stone->clarity;
  float exposed=smooth((n.z+.1f)/.55f)*smooth((v->sun.z+.05f)/.35f);
  float scatter=mineral_scatter(incident,chord,clarity,exposed);
  float diffuse = .54f + .57f*(sat(incident)+scatter) + .12f*n.z;
  // At the fine end of the distribution lose light into the same
  // contact band as the painted grains. Fade out before larger stones.
  float fine=1-smooth((9.f/stone->scale-.035f)/.065f);
  diffuse *= 1-fine*(.079f+.18f*(1-smooth((n.z-.36f)/.64f)));
  float satin = powf(sat(dot(n,unit(sub(v->sun,unit(ray))))),7);
  Vec glint = mul((Vec){1,.94f,.86f}, (.001f+.004f*v->wet)*satin);
  // A continuous surface film survives on exposed rock. Dust-sized chips
  // retain their satin response. Use the damp bed's half vector and sky tint.
  float film = smooth((9.f/stone->scale-1.f)/3.f)*sat(v->wet)*exposed;
  if (film > 0) {
    float facing = sat(dot(n,unit(sub(v->sun,unit(ray)))));
    float sheen = powf(facing,24);
    float grazing = powf(1-sat(-dot(n,unit(ray))),5);
    glint = add(glint,mul((Vec){.12f,.136f,.15f},film*(sheen+.24f*grazing)));
  }
  return mul(add(mul(stone->rgb,diffuse),glint),shade);
}

// Project the edge midpoint towards both endpoint tangent planes. Adjacent
// triangles agree exactly and the collision cage stays unchanged.
static Vertex worn_mid(Vertex a, Vertex b, float blend) {
  Vec edge = sub(b.p,a.p);
  Vec bend = sub(mul(b.c,dot(edge,b.c)),mul(a.c,dot(edge,a.c)));
  Vec normal=mul(add(a.c,b.c),.5f);
  return (Vertex){add(mul(add(a.p,b.p),.5f),mul(bend,.125f*blend)),
                  mix(normal,unit(normal),blend)};
}

static void worn_face(View *v, Stone *stone, Vertex a, Vertex b, Vertex c, int level, float blend) {
  if (level) {
    float amount=level==1 ? blend : 1.f;
    Vertex x=worn_mid(a,b,amount), y=worn_mid(b,c,amount), z=worn_mid(c,a,amount);
    worn_face(v,stone,a,x,z,level-1,blend);
    worn_face(v,stone,x,b,y,level-1,blend);
    worn_face(v,stone,z,y,c,level-1,blend);
    worn_face(v,stone,x,y,z,level-1,blend);
    return;
  }
  a.p=project(v,a.p);
  b.p=project(v,b.p);
  c.p=project(v,c.p);
  raster_surface(v,a,b,c,stone,0);
}

void pebbles(View *v, int count, int faces, Vec *points, int8_t *normals, Vec *colors, const uint32_t *keys) {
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
    float bare=smooth((radius-.15f)/.55f);
    float cover=.68f*(1-bare);
    Vec dust = mul((Vec){.408f,.274f,.169f},soil_reflectance(v->wet));
    dust.x *= 1+.33f*(1-v->day);
    dust.z *= 1-.30f*(1-v->day);
    // Choose the material before lighting, wetting or dust coverage.
    Mineral m=mineral(keys[k]);
    // At the painted grain scale the damp matrix dominates both paths.
    // Larger exposed rock retains more of its dry reflectance.
    float factor=(1-bare)*soil_reflectance(v->wet)+bare*(1-.23f*v->wet);
    Vec pigment = mix(mul(colors[k],m.value*factor),dust,cover);
    // Cull against the unblurred silhouette. Use the nearest focused
    // part of the depth interval for mineral texture and chord refinement.
    if (v->focus>0 && p.z>radius) {
      float z=fminf(p.z+radius,fmaxf(p.z-radius,v->focus));
      pixels/=fmaxf(1,.5f*v->f*v->pupil*fabsf(1/v->focus-1/z));
    }
    // Sub-100 micron chips cannot carry a scaled copy of every pit
    // on a larger pebble. Preserve the optical chord independently.
    float erosion=.18f+.82f*smooth((radius-.025f)/.10f);
    Stone stone={center,pigment,9/radius,erosion*smooth((pixels-12)/32),
                 .68f*erosion*smooth((pixels-36)/65),m.clarity,m.depth_ratio};
    int level=0;
    float blend=0;
    for (float error=pixels*10/faces; error>.32f && level<4; error*=.25f) {
      blend=smooth((error-.32f)/.32f);
      level++;
    }
    for (int i=0;i<stride;i+=3) {
      Vertex a[3];
      for (int j=0;j<3;j++) {
        int8_t *n=normals+3*(i+j);
        a[j]=(Vertex){points[i+j],unit((Vec){n[0],n[1],n[2]})};
      }
      worn_face(v,&stone,a[0],a[1],a[2],level,blend);
    }
  }
}

// Damp fines around the seed. One periodic bed of mineral flakes, in mm.
// Bake once per native module. Concurrent shutter samples share read-only relief.
#include <pthread.h>
enum { SAND_N = 1024 };
static Vec sediment[SAND_N][SAND_N];
// Preserve material identity per painted grain. The response is evaluated
// before bilinear reconstruction so light does not cross a grain boundary.
static struct GrainOptics { float thickness, clarity; } optics[SAND_N][SAND_N];
static pthread_once_t sediment_once = PTHREAD_ONCE_INIT;

typedef struct {
  int x,y;
  float radius,aspect,c,s,tone,bevel;
  Mineral material;
} PaintedChip;

static PaintedChip painted_chip(uint32_t i) {
    uint32_t seed = 7319 + 11 * i;
    int x = jitter(seed) * SAND_N, y = jitter(seed + 1) * SAND_N;
    float radius = (i < 81000 ? 2.1f : 4.5f) * (1 + 1.65f*jitter(seed + 2));
    // The five scree templates have two narrow and three broad plans.
    // Keep the fine sand population distinct from painted chips.
    float aspect = 1 + .86f*jitter(seed + 3);
    if (i >= 81000) {
      float minor = (i % 5 == 1 || i % 5 == 2) ? .38f : .87f;
      aspect = 1.f / (minor + .04f*jitter(seed + 3));
    }
    float a = 6.283185f*jitter(seed + 4), c = cosf(a), s = sinf(a);
    float tone = .68f + .99f*jitter(seed + 5);
    Mineral m=mineral(seed+6);
    tone *= m.value;
    float bevel = .12f + .22f*jitter(seed + 7);
    return (PaintedChip){x,y,radius,aspect,c,s,tone,bevel,m};
}

// A review mesh can use the exact painted footprint, orientation and key.
// Undo the tile rotation and choose the repeat nearest the origin.
void chip_frame(uint32_t i, float *out) {
  PaintedChip g=painted_chip(i);
  float x=g.x>SAND_N/2 ? g.x-SAND_N : g.x;
  float y=g.y>SAND_N/2 ? g.y-SAND_N : g.y;
  out[0]=.0028f*(.8f*x-.6f*y);
  out[1]=.0028f*(.6f*x+.8f*y);
  out[2]=.0028f*g.radius;
  out[3]=g.aspect;
  out[4]=.8f*g.c-.6f*g.s;
  out[5]=.6f*g.c+.8f*g.s;
  out[6]=g.bevel;
  out[7]=g.tone;
  out[8]=7319+11*i+6;
}

static void prepare_sediment(void) {
  for (int y = 0; y < SAND_N; ++y)
    for (int x = 0; x < SAND_N; ++x)
      sediment[y][x] = (Vec){0, 0, .54f + .24f * jitter(y * SAND_N + x)};
  // Scatter successively coarser, flattened grains over the dark interstices.
  for (uint32_t i = 0; i < 91000; i++) {
    PaintedChip chip=painted_chip(i);
    int x=chip.x, y=chip.y;
    float radius=chip.radius, aspect=chip.aspect, c=chip.c, s=chip.s;
    float tone=chip.tone, bevel=chip.bevel;
    Mineral m=chip.material;
    int reach = (int)ceilf(radius*1.2f+1);
    for (int j = -reach; j <= reach; ++j)
      for (int k = -reach; k <= reach; ++k) {
        float u = (k*c+j*s)/radius, v = (j*c-k*s)*aspect/radius;
        float q = u*u+v*v + bevel*u*v*(u-v);
        // Filter the signed edge in texel units before compositing
        // onto the grains below. Thin chips need wider minor-axis support.
        float width=sqrtf(u*u+v*v*aspect*aspect)/radius;
        if (q >= 1+width) continue;
        float coverage=smooth(.5f+.5f*(1-q)/fmaxf(width,.001f));
        float rim = smooth((q-.45f)/.55f);
        Vec *grain = &sediment[(y+j)&(SAND_N-1)][(x+k)&(SAND_N-1)];
        Vec layer={u*c-v*s, u*s+v*c, tone*(1-.45f*rim)};
        *grain=mix(*grain,layer,coverage);
        if(coverage<.5f)continue;
        optics[(y+j)&(SAND_N-1)][(x+k)&(SAND_N-1)] = (struct GrainOptics){
          optical_path(.0056f*radius,sqrtf(sat(1-q)),m.depth_ratio), m.clarity
        };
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
static float grain_light(int x,int y,float sx,float sy,float scale) {
  Vec g=sediment[y][x];
  float incident=g.x*sx+g.y*sy;
  struct GrainOptics m=optics[y][x];
  float scatter=m.clarity>0 ? mineral_scatter(incident,m.thickness*scale,m.clarity,.62f) : 0;
  return g.z*(1+.56f*(incident+scatter));
}

static float mineral_layer(float a, float b, float sun_a, float sun_b, float scale) {
  float u = (a*.8f+b*.6f)/.0028f, w = (b*.8f-a*.6f)/.0028f;
  int x = (int)floorf(u), y = (int)floorf(w);
  float fx = u-x, fy = w-y;
  int mask = SAND_N-1, l = x&mask, r = (x+1)&mask;
  int top=y&mask, bottom=(y+1)&mask;
  float sx=.8f*sun_a+.6f*sun_b, sy=.8f*sun_b-.6f*sun_a;
  return (1-fy)*((1-fx)*grain_light(l,top,sx,sy,scale)+fx*grain_light(r,top,sx,sy,scale))
       + fy*((1-fx)*grain_light(l,bottom,sx,sy,scale)+fx*grain_light(r,bottom,sx,sy,scale));
}

static float mineral_tile(float a, float b, float sun_a, float sun_b) {
  return mineral_layer(a,b,sun_a,sun_b,1);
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

// Thin patches of exposed grit between cohesive fines on the outer bank.
// Sampling in bed millimetres keeps the pigment fixed as triangles subdivide.
// Rotate the second population a quarter turn, including the tangent light.
static float shoulder_grit(Vec p, Vec sun, float wet, float pitch) {
  float aggregate=earth_noise(p.x*4,p.y*4);
  float patch=smooth((aggregate+.23f)/.52f);
  float coarse=mineral_layer(p.y/3,-p.x/3,sun.y,-sun.x,3)-1;
  float pores=earth_noise(p.x*24,p.y*24);
  float relief=(.15f+.48f*patch)*coarse+.21f*aggregate+.34f*pores;
  // Fines settle into hollows. Keep the highlights of exposed chips.
  float cover=wet*(1-patch);
  return relief*(1-.32f*cover)*(1-smooth((pitch-.009f)/.021f));
}

// The small variations in the topsoil pigment are sampled on the XY grid.
// Long faces stretch those samples into stripes. Keep a little vertex colour
// for continuity and light the compact subsoil using its height in the bank.
static Vec cut_colour(View *v, Vec base, Vec p, Vec n, float weight) {
  float wall = 1-smooth((fabsf(n.z)-.40f)/.40f);
  if (wall <= 0 || weight <= 0) return base;
  float strata = earth_noise(p.x*2.7f+p.y*1.9f,p.z*4);
  float open = smooth((p.z+.8f+.10f*strata)/1.12f);
  float light = (.49f+.17f*open+.08f*strata)*(soil_reflectance(v->wet));
  // Keep the warm fill local to the seed, as on the adjoining bank.
  float fill = (1-smooth((hypotf(p.x,p.y)-7)/18))*(1-v->day);
  Vec pigment = {.408f*(1+.33f*fill),.274f,.169f*(1-.30f*fill)};
  return mix(base,mul(pigment,light),.89f*wall*weight);
}

// Depth and mineral tables are immutable here. Each band writes only its
// own RGB rows. Join before drawing the seed or returning the View to Python.
typedef struct {
  View *view;
  float proximity;
  int count;
  View *selector;
  const Vec *grains;
} SandBands;

// The fork tile stores differential slope and pigment, never baked lighting.
// Coordinates match fork_grains in reed_terrain, in millimetres.
static float fork_grit(const Vec *tile, Vec p, Vec sun, float *weight) {
  float x=(p.x-4)*80, y=(p.y-5.8f)*80;
  float edge=fminf(fminf(x,y),512-fmaxf(x,y));
  *weight=smooth(edge/64);
  if(edge<=0)return 0;
  int i=(int)x,j=(int)y;
  const Vec *a=tile+j*513+i;
  Vec grain=mix(mix(a[0],a[1],x-i),mix(a[513],a[514],x-i),y-j);
  Vec n=unit((Vec){grain.x,grain.y,1});
  float light=(.47f+.72f*sat(dot(n,sun)))/(.47f+.72f*sat(sun.z));
  return (1+grain.z)*light-1;
}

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
      float r2=p.x*p.x+p.y*p.y;
      float fade = (1-smooth((d-12)/20))*(1-smooth((r2-16)/100));
      float cut = proximity*(1-smooth((d-34)/26))*(1-smooth(v->pool));
      if (fade <= 0 && cut <= 0) continue;
      Vec n = bank_normal(v,ray,i,j);
      // Average the slope over one mineral sample to keep the boundary
      // between packed and loose material off individual triangle edges.
      float span=fminf(48,.0125f*v->f/d);
      if (r2>16 && r2<400 && span>6 && i>span+1 && j>span+1 &&
          i+span+2<v->w && j+span+2<v->h) {
        int m=(int)span;
        float u=span-m;
        const float *z=v->depth+k;
        float dx=(1-u)*(z[m]-z[-m])+u*(z[m+1]-z[-m-1]);
        float dy=(1-u)*(z[m*v->w]-z[-m*v->w])+u*(z[(m+1)*v->w]-z[-(m+1)*v->w]);
        float gain=v->f/(2*span*d);
        Vec wide=unit(cross(add(v->right,mul(ray,dx*gain)),sub(mul(ray,dy*gain),v->up)));
        float support=smooth((span-6)/6)*(1-smooth((fmaxf(fabsf(dx),fabsf(dy))-.45f)/.25f));
        float border=fminf(fminf(i,v->w-1-i),fminf(j,v->h-1-j));
        support*=smooth((border-span-2)/span)*smooth((r2-16)/20)*(1-smooth((r2-225)/175));
        n=unit(mix(n,wide,.94f*support));
      }
      // Project the blur radius back onto the ground in mm. The
      // sampling grid and the aperture bound the smallest visible grain.
      float blur=v->focus>0 ? .5f*v->pupil*fabsf(1-d/v->focus) : 0;
      float pitch = fmaxf(d/v->f,blur)/fmaxf(.25f,fabsf(dot(ray,n)));
      v->rgb[k] = cut_colour(v,v->rgb[k],p,n,cut);
      fade *= proximity*(1-smooth((pitch-.003f)/.010f)) * (1-smooth(v->pool));
      // The broad variations in packed earth resolve farther than sand.
      if (fabsf(n.z)<.80f)
        fade += (cut*(1-smooth((pitch-.008f)/.016f))-fade)
                *(1-smooth((fabsf(n.z)-.4f)/.4f));
      float value=fade>0 ? fade*bank_grit(p,n,v->sun) : 0;
      if (fade>0 && fabsf(n.z)<.80f) {
        // Occasional embedded chips along the compact vertical face.
        float compact=1-smooth((fabsf(n.z)-.4f)/.4f);
        float along=.53f*p.x+.85f*p.y+.026f*earth_noise(p.x*21+p.y*14,p.z*17);
        float seam=earth_noise(along*13,p.z*8);
        value+=fade*compact*.25f*seam;
        if(seam>.19f) {
          float chip=mineral_layer(along/4,p.z/4,.53f*v->sun.x+.85f*v->sun.y,v->sun.z,4);
          value+=fade*compact*.62f*smooth((seam-.19f)/.17f)*(chip-1);
        }
      }
      // Paired review freezes the new layer's selection at the previous
      // lens while shading the live point, normal, illumination and water.
      // The fine bed is sampled at 2.8 microns. Attenuate its contrast
      // before a camera sample spans an entire texel, even in focus.
      float spacing=d/v->f;
      float outer_cut=cut;
      if (bands->selector && r2>16 && r2<400) {
        View *held=bands->selector;
        Vec u=sub(p,held->eye);
        float z=fmaxf(.001f,dot(u,held->front));
        float blur=held->focus>0 ? .5f*held->pupil*fabsf(1-z/held->focus) : 0;
        spacing=z/held->f;
        pitch=fmaxf(spacing,blur)/fmaxf(.25f,fabsf(dot(u,n)/z));
        outer_cut=(1-smooth((dot(held->eye,held->eye)-900)/700))
                  *(1-smooth((z-34)/26))*(1-smooth(v->pool));
      }
      outer_cut*=1-smooth((spacing-.00065f)/.00095f);
      if (pitch<.030f && r2>16 && r2<400 && outer_cut>0 && fabsf(n.z)>.56f) {
        float top=smooth((fabsf(n.z)-.56f)/.30f);
        float outer=.58f*outer_cut*top*smooth((r2-16)/100)*(1-smooth((r2-225)/175));
        float fine=1-smooth((pitch-.003f)/.010f);
        float grit=shoulder_grit(p,v->sun,v->wet,pitch);
        if (fine>0) grit+=.48f*fine*(mineral_tile(p.x,p.y,v->sun.x,v->sun.y)-1);
        if (bands->grains) {
          float weight;
          float resolved=fork_grit(bands->grains,p,v->sun,&weight);
          weight*=1-smooth((pitch-.006f)/.018f);
          grit+=weight*(1.72f*resolved-.85f*grit);
        }
        value+=outer*grit;
      }
      if (value!=0) v->rgb[k]=mul(v->rgb[k],fmaxf(.12f,1+value));
    }
  }
}

static void sand_selection(View *v, int count, View *selector, const Vec *grains) {
  float proximity = 1-smooth((dot(v->eye,v->eye)-900)/700);
  if (proximity <= 0) return;
  pthread_once(&sediment_once, prepare_sediment);
#ifdef __APPLE__
  if (count > 1 && count <= 4) {
    SandBands bands = {v, proximity, count, selector, grains};
    dispatch_apply_f(count, dispatch_get_global_queue(0, 0), &bands, sand_rows);
    return;
  }
#endif
  SandBands single = {v, proximity, 1, selector, grains};
  sand_rows(&single, 0);
}

static void sand_detail(View *v, int count) {
  sand_selection(v,count,NULL,NULL);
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
      if (d > 90000 || d < (v->dry_plain ? 6 : 45))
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
        v->rgb[k] = mul(v->rgb[k],1+grain*(.28f+.72f*smooth((r-2)/21))*(1-smooth(pitch/6)));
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
// Shared corners use identical lens weights, including across crop boundaries.
static float bank_weight(View *lens, Vec p, float ss) {
  Vec q = project(lens,p);
  if(q.z<=0) return 0;
  float f=lens->f/ss;
  float blur=lens->focus>0 ? .5f*f*lens->pupil*fabsf(1/lens->focus-1/q.z) : 0;
  // Smallest lateral jag in Grassland.fracture, in millimetres.
  float pixels=.034f*f/(q.z*fmaxf(1,blur));
  // Pad by a parent cell in world space. At high magnification a
  // visible triangle may have all of its corners outside the crop.
  float pad=.35f*lens->f/q.z;
  float edge=fmaxf((fabsf(q.x-.5f*lens->w)-pad)/lens->w,
                   (fabsf(q.y-.5f*lens->h)-pad)/lens->h);
  return smooth((pixels-1.5f)/3.5f)*smooth((.7f-edge)/.15f);
}

static Vec bank_mix(Vec a, Vec b, Vec c, Vec d, float u, float t, float h) {
  return add(add(mul(a,1-u-t+h),mul(b,u-h)),add(mul(c,t-h),mul(d,h)));
}

static int bank_cell(View *v, View *lens, float ss, const float *dz,
                     Ground *g, int nx, Vec a, Vec b, Vec c, Vec d) {
  Vec p=g[-nx-1].p,q=g[-nx].p,r=g[-1].p,s=g->p;
  float A=bank_weight(lens,p,ss),B=bank_weight(lens,q,ss),
        C=bank_weight(lens,r,ss),D=bank_weight(lens,s,ss);
  if(A+B+C+D==0) return 0;
  Vertex lines[2][9];
  for(int j=0;j<=8;j++){
    Vertex *row=lines[j%2], *prev=lines[1-j%2];
    for(int i=0;i<=8;i++){
      float t=j*.125f,u=i*.125f,h=fmaxf(0,u+t-1);
      Vec pos=bank_mix(p,q,r,s,u,t,h);
      pos.z+=dz[j*9+i]*(A*(1-u-t+h)+B*(u-h)+C*(t-h)+D*h);
      row[i]=(Vertex){project(v,pos),bank_mix(a,b,c,d,u,t,h)};
      if(i&&j){
        triangle(v,prev[i-1],prev[i],row[i-1]);
        triangle(v,row[i-1],prev[i],row[i]);
      }
    }
  }
  return 1;
}

// Trace from the receiving point towards the key through a fitted ellipsoid.
// Use local bed coordinates on both visits. No pigment or depth is modified.
static float landmark_visibility(const View *v, Vec p) {
  Vec r=v->rock_radius, d=sub(p,v->rock_center);
  if (r.x<=0 || r.y<=0 || r.z<=0 || v->sun.z<=0 || d.z>r.z) return 1;
  Vec a={d.x/r.x,d.y/r.y,d.z/r.z};
  Vec b={v->sun.x/r.x,v->sun.y/r.y,v->sun.z/r.z};
  float t=fmaxf(0,-dot(a,b)/dot(b,b));
  Vec closest=add(a,mul(b,t));
  float edge=.12f+.018f*t;
  float blocked=1-smooth((dot(closest,closest)-1+edge)/(2*edge));
  return 1-.46f*blocked*smooth(v->sun.z/.25f);
}

// Aerial perspective in linear RGB before the common sky tint and exposure.
// Retain local luminance under moonlight so distance cannot light the ridge.
static Vec terrain_air(Vec surface, float depth_mm, float day) {
  if (depth_mm <= 4500) return surface;
  float distance = .38f * (1 - expf(-(depth_mm - 4500) / 165000)) +
                   .53f * smooth((depth_mm - 4500) / 3500000);
  float luma = dot(surface, (Vec){.2126f, .7152f, .0722f});
  Vec night = mul((Vec){.81f, 1.f, 1.38f}, luma);
  Vec daylight = {.36f, .43f, .52f};
  Vec air = mix(night, daylight, day * day);
  return mix(surface, air, distance * (.44f + .42f * day));
}

int terrain_refined(View *v, int nx, int ny, Ground *g, int bands,
                    const int *lookup, const float *delta, float ss, View *selector, const Vec *grains) {
  int count=0;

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
      base = mul(base, (irradiance + .55f*cut*(.68f-irradiance)) * (soil_reflectance(v->wet)));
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
      // Retained films follow the rough ground normal, never the flat
      // water plane. Dampen the diffuse lobe and keep small grazing glints.
      float film=water*smooth((v->wet-.70f)/.30f)*(1-smooth(v->pool));
      if(film>0){
        float grazing=1-sat(dot(g->n,ray));
        float fresnel=.02f+.98f*grazing*grazing*grazing*grazing*grazing;
        base=mul(base,1-.21f*film);
        base=add(base,mul((Vec){.76f,.84f,1.f},
                         film*(.17f*sheen*sheen+.12f*fresnel)));
      }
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
      base = mul(base, landmark_visibility(v,p));
      if (growth > 0 && d > 500 && d < 20000) {
        Vec air = airflow(v, p, 7);
        base = mul(base, 1 + growth * (.32f * air.x - .25f * air.y));
      }
      base = terrain_air(base, d, v->day);
      row[i] = (Vertex){project(v, p), base};
      if (i && j) {
        int id=lookup ? lookup[(j-1)*nx+i-1] : 0;
        if(id && bank_cell(v,selector ? selector : v,ss,delta+81*(id-1),g,nx,
                           prev[i-1].c,prev[i].c,row[i-1].c,row[i].c)){
          count++;
          continue;
        }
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
  if (selector || grains) sand_selection(v,bands,selector,grains);
  else sand_detail(v, bands);
  return count;
}
void terrain_bands(View *v, int nx, int ny, Ground *g, int bands) {
  terrain_refined(v,nx,ny,g,bands,NULL,NULL,1,NULL,NULL);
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

static float resolved_radius(View *v, float radius, float depth) {
  float pixels=v->f*radius/fmaxf(.001f,depth), blur=0;
  if (v->focus>0 && depth>radius) {
    float z=fminf(depth+radius,fmaxf(depth-radius,v->focus));
    blur=.5f*v->f*v->pupil*fabsf(1/v->focus-1/z);
  }
  return pixels/fminf(5,fmaxf(1,blur));
}

static int plant_detail(View *v, int scarlet, float radius, float depth) {
  if (v->flower_role) return v->flower_role==3 ? 3 : v->flower_role-1;
  float detail=resolved_radius(v,radius,depth);
  for(int i=3;i>0;--i) if(detail>=plants[scarlet][i].minimum)return i;
  return 0;
}

static Vec orient(Vec p,Vec x,Vec y,Vec z) {
  return add(add(mul(x,p.x),mul(y,p.y)),mul(z,p.z));
}

static void draw_corolla(View *v, Vec center, float angle, float radius, BotanicalLevel level) {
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

typedef void (*BloomDepth)(int,int,int,int,const void *,float);
static void bloom_layers(View *v, Vec center, float angle, float radius, int scarlet, BloomDepth capture) {
  if(radius<.04f)return;
  Vec p=project(v,center);
  float margin=2*v->f*radius/fmaxf(.001f,p.z)+1;
  if(p.z+radius<=0 || p.x < -margin || p.y < -margin ||
     p.x>v->w+margin || p.y>v->h+margin)return;
  BotanicalLevel *levels=plants[scarlet];
  int level=plant_detail(v,scarlet,radius,p.z);
  float resolved=resolved_radius(v,radius,p.z);
  // The visit lens can carry both depths over a wider fade. Use the same occluders
  // for both samples and retain the dominant sample's depth for the lens.
  float width=capture ? .36f : .12f;
  if (!scarlet || v->flower_role || level==3 || resolved<=(1-width)*levels[level+1].minimum) {
    draw_corolla(v,center,angle,radius,levels[level]);
    return;
  }
  float weight=smooth((resolved/levels[level+1].minimum-(1-width))/width);
  int l=fmaxf(0,floorf(p.x-margin)), r=fminf(v->w,ceilf(p.x+margin));
  int t=fmaxf(0,floorf(p.y-margin)), b=fminf(v->h,ceilf(p.y+margin));
#ifdef WW_GROWTH
  if(high){if(t<low)t=low;if(b>high)b=high;}
#endif
  if(l>=r || t>=b)return;
  typedef struct { Vec color; float depth; } Sample;
  Sample *patch=malloc((size_t)(r-l)*(b-t)*sizeof(Sample));
  if(!patch){draw_corolla(v,center,angle,radius,levels[level]);return;}
  for(int pass=0; pass<2; pass++) {
    Sample *s=patch;
    for(int y=t;y<b;y++)for(int x=l;x<r;x++,s++) {
      int i=y*v->w+x;
      Sample here={v->rgb[i],v->depth[i]};
      if(pass){v->rgb[i]=s->color; v->depth[i]=s->depth;}
      *s=here;
    }
    draw_corolla(v,center,angle,radius,levels[level+pass]);
  }
  // Hand off the two depths while the coarse samples are still alive.
  if(capture && levels[level+1].minimum>=42 && v->pupil>0)
    capture(l,t,r,b,patch,weight);
  Sample *s=patch;
  for(int y=t;y<b;y++)for(int x=l;x<r;x++,s++) {
    int i=y*v->w+x;
    v->rgb[i]=mix(s->color,v->rgb[i],weight);
    if(weight<.5f)v->depth[i]=s->depth;
  }
  free(patch);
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
    mid.z+=size*(1.35f*u+1.05f*sinf(3.14159265f*u));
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

static void bloom(View *v, Vec center, float angle, float radius, int scarlet) {
  bloom_layers(v,center,angle,radius,scarlet,NULL);
}

void wildflowers_lens(View *v,int n,Vec *pairs,int scarlet,float dry,BloomDepth capture){
  Vec tint=mix((Vec){.068,.16,.021},(Vec){.17,.105,.04},dry);
  for(int i=0;i<n;i++){
    Vec a=pairs[2*i],b=pairs[2*i+1];
    float phase = smooth((dry - .22f*(1+sinf(i*2.4f)))/.56f);
    float radius=(scarlet?6.f:3.f)*(1-phase);
    // The visit board holds t=0 throughout the handoff. Start the
    // travelling gust at rest so neither position nor velocity jumps.
    float breeze=smooth(v->time*.5f)*sinf(1.7f*v->time-.017f*a.x+.003f*a.y);
    if(scarlet){
      b.x += .65f*breeze;
      b.y += .12f*breeze;
    }
    b.x += 6*phase*cosf(i*2.4f);
    b.z -= .26f*phase*(b.z-a.z);
    Vec p=project(v,mix(a,b,.5f));
    float margin=v->f*90/fmaxf(.001f,p.z);
    if(p.z < -50 || p.x < -margin || p.x>v->w+margin || p.y < -margin || p.y>v->h+margin)continue;
    if(scarlet && margin>18.f){
      // Keep the flower target unchanged. The pedicel leaves a paired node.
      float angle=i*2.399963f;
      Vec side={cosf(angle),sinf(angle),0}, across={-side.y,side.x,0};
      float reveal=smooth((margin-18.f)/24.f);
      Vec node=add(mix(a,b,.65f),mul(side,6.f*reveal));
      stalk(v,a,node,.38f-.06f*reveal,tint,1);
      stalk(v,node,b,.38f-.17f*reveal,tint,1);
      float size=reveal*(1-.38f*phase);
      for(int sign=-1;sign<=1;sign+=2)
        blade(v,node,mul(across,sign*7*size),side,size,tint);
    }else stalk(v,a,b,.38f,tint,scarlet);
    if (radius > .001f) bloom_layers(v,b,i*2.399963f,radius,scarlet,capture);
  }
}
void wildflowers(View *v,int n,Vec *pairs,int scarlet,float dry){
  wildflowers_lens(v,n,pairs,scarlet,dry,NULL);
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
    // Rotate opposite pairs away from the runner and leave the axil
    // clear for the pedicel. The leaf's initial slope stays below it.
    Vec leaf_axis = add(mul(axis, .906308f), mul(k%2 ? along : across, .422618f));
    Vec side = {-leaf_axis.y, leaf_axis.x, 0};
    for (int sign = -1; sign <= 1; sign += 2) {
      Vec leaf = mul(leaf_axis, sign * size * (8 - .6f * k));
      blade(v,node,leaf,side,size,green);
    }
    if (k == 3 || (k == 4 && cosf(7 * s.angle) > .52f)) {
      float grow = smooth((v->age - delay - 8 * (k - 3) + 12) / 15);
      if (grow <= 0)
        continue;
      Vec tip = add(node, mul(axis, (k == 3 ? -8 : 4.6f) * size * grow));
      tip.z += size * grow * 10;
      tip = add(tip, mul(air, grow * size * .8f));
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
                 float pixels, float age, float edge, float pale, int spans,
                 float contact, int visible) {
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
  // The support geometry is independent of the lens, wind and raster grid.
  // Angular size fades the solved displacement, never the neighbour forces.
  float influence = contact * smooth((pixels * 576.f / v->w - 14) / 32);
  // Retain extra geometric detail for UHD without promoting every blade
  // in a distant field to the full macro tessellation.
  pixels *= sqrtf(576.f / v->w);
  if (v->grass_role) pixels = v->grass_role==1?3:(v->grass_role==2?46:181);
  int shoots = pixels < 2 ? 1 : pixels < 4 ? 2 : fine ? 8 : 7;
  int rows = pixels > 90 ? 24 : pixels > 30 ? 13 : pixels > 5 ? 6 : 2;
  if (contact > 0) {
    rows = 24;
    shoots = fine ? 8 : 7;
  }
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
    Vec last = root, rest = root;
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
          (fine ? fminf(.25f,fmaxf(.15f,span*.013f))
                : fminf(.89f,fmaxf(.49f,span*.064f))) *
          (.55f + .45f * leaf) * (1 - .07f * k);
      float len = span * leaf * (.84f + .14f * sinf(phase + 1.7f * k));
      Vec pigment = mul(green, .82f + .14f * cosf(phase + k) + .06f * k);
      pigment = mix(pigment, (Vec){.045, .153, .043},
                    (fine ? .12f : .53f) * (1 - k / 3.f));
      Vec neck = mix(base, pigment, .09f + .22f * k);
      if (visible && pixels > 5) {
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
              add(collar, mul(unit(shoot), leaf * (fine ? span*.053f :
                  fminf(3.f,fmaxf(1.f,span*.049f)))));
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
      if (contact > 0) {
        rest = add(rest, mul(add(up, mul(axis, lean)), height));
        if (s.count) rest = drape(rest, s, rocks, 64);
      }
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
        Vec m = add(contact > 0 ? rest : collar,
                    mul(out, len * u * across * (.32f + .68f * u)));
        m.z += len * (u * (1 - arch * u) + ripple);
        Vec wind = mul(air, len * u * u * (fine ? .42f : .32f));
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
            float force = smooth(u * 9);
            for (int iter = 0; iter < 4; iter++) {
              Vec pushed = add(m, offset);
              Vec correction = deflect(canopy, pushed, radii[j], path[j - 1],
                                       len / rows * .62f);
              offset =
                  add(offset, mul(correction, force * (iter ? .61f : .94f)));
            }
            float pressure = sat(sqrtf(dot(offset, offset)) / (half + .01f));
            half *= 1 - .38f * pressure * influence;
            m = add(m, offset);
            if (s.count)
              m = drape(m, s, rocks, segment);
          }
          path[j] = m;
          if (!visible) continue;
          m = add(m, sub(collar, rest));
          m = sub(m, mul(offset, 1 - influence));
        }
        m = add(m, wind);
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
    // All sites are sorted by radius from the seed. Include hidden neighbours
    // in the contact patch around both macro subjects, even on random seeks.
    float radius = grass ? hypotf(s.base.x, s.base.y) : 0;
    float contact = grass && canopy ? smooth((140 - radius) / 35) : 0;
    float pixels = v->f * length / fmaxf(.001f, p.z);
    float margin = s.kind == 0 ? 2.8f * pixels : pixels;
    int visible = p.z > 0 && p.x >= -margin && p.y >= -margin &&
                  p.x <= v->w + margin && p.y <= v->h + 5 * pixels && pixels >= .48;
    if (!visible && !contact) continue;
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
      tuft(canopy, v, s, nearby, air, pixels, age, edge, pale, spans,
           contact, visible);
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

// Continue the contact search along the sun ray for visible stones. The
// caster buffer contains axial depth only where rock displaced terrain.
// Never re-darken the contact band, or cast onto a later foreground layer.
void rock_shadows(View *v, float *mask, const float *caster, const float *bed) {
  float sx=dot(v->sun,v->right), sy=-dot(v->sun,v->up), sz=dot(v->sun,v->front);
  for(int j=0;j<v->h;j++) for(int i=0;i<v->w;i++) {
    int k=j*v->w+i;
    float z=v->depth[k];
    if(z!=bed[k] || z<=0 || z>=40) continue;
    float scale=v->f/z;
    float weight=smooth((scale-60)/140)*(1-smooth((z-24)/16));
    if(weight<=0) continue;
    float dx=sx-sz*(i+.5f-v->w*.5f)/v->f;
    float dy=sy-sz*(j+.5f-v->h*.5f)/v->f;
    float limit=1.3f*scale;
    for(float a=3;a<limit;a+=2+.065f*a) {
      float w=1+sz*a/v->f;
      if(w<=0) break;
      int x=floorf(i+.5f+dx*a/w),y=floorf(j+.5f+dy*a/w);
      if(x<0||y<0||x>=v->w||y>=v->h) break;
      float rock=caster[y*v->w+x];
      if(rock<=0)continue;
      float delta=z*w-rock;
      float shade=weight*smooth((delta-.004f)/.022f)*(1-smooth((a/limit-.7f)/.3f));
      mask[k]=fmaxf(mask[k],shade);
      if(shade>=weight)break;
    }
  }
}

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
