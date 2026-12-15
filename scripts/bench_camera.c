// Perspective inspection pass for Reed Bed. Camera-space depth and scene units
// in mm.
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
static Vec project(View *v, Vec p) {
  Vec u = sub(p, v->eye);
  float d = dot(u, v->front), s = v->f / fmaxf(d, .001f);
  return (Vec){v->w * .5f + s * dot(u, v->right),
               v->h * .5f - s * dot(u, v->up), d};
}
static void triangle(View *v, Vertex a, Vertex b, Vertex c) {
  if (a.p.z < .001f || b.p.z < .001f || c.p.z < .001f)
    return;
  int l = fmaxf(0, fminf(a.p.x, fminf(b.p.x, c.p.x))),
      r = fminf(v->w - 1, fmaxf(a.p.x, fmaxf(b.p.x, c.p.x)));
  int t = fmaxf(0, fminf(a.p.y, fminf(b.p.y, c.p.y))),
      bot = fminf(v->h - 1, fmaxf(a.p.y, fmaxf(b.p.y, c.p.y)));
  if (l > r || t > bot)
    return;
  Vec u = sub(b.p, a.p), w = sub(c.p, a.p);
  float det = u.x * w.y - u.y * w.x;
  if (fabsf(det) < 1e-6f)
    return;
  for (int j = t; j <= bot; j++)
    for (int i = l; i <= r; i++) {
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
      v->rgb[k] = mul(add(add(mul(a.c, p), mul(b.c, q)), mul(c.c, s)), z);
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
typedef struct {
  Vec p, rgb, n;
  float cover, pool;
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
static void clay_detail(View *v) {
  float bare = 1 - smooth((v->age - 1) / 5);
  if (bare <= 0)
    return;
  for (int j = 0; j < v->h; j++)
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
      float line = fissure(p.x, p.y, pitch, 650, 18) * smooth((r - 65) / 185);
      if (r > 350)
        line = fmaxf(line, .93f * fissure(p.x, p.y, pitch, 2650, 61) *
                               smooth((r - 350) / 900));
      if (r < 4000)
        line =
            fmaxf(line, .82f * fissure(p.x, p.y, pitch, 155, 4) *
                            smooth((r - 80) / 180) * smooth((4000 - r) / 2200));
      float exposed = 1 - smooth((v->rgb[k].x - .14f) / .27f);
      v->rgb[k] = mul(v->rgb[k], 1 - .91f * bare * exposed * line *
                                         smooth((90000 - d) / 47000));
    }
}
void terrain(View *v, int nx, int ny, Ground *g) {
  Vertex *lines = malloc(2 * nx * sizeof(Vertex));
  for (int j = 0; j < ny; j++) {
    Vertex *row = lines + (j % 2) * nx, *prev = lines + (1 - j % 2) * nx;
    for (int i = 0; i < nx; i++, g++) {
      Vec p = g->p;
      float d = dot(sub(p, v->eye), v->front),
            dist = sqrtf(p.x * p.x + p.y * p.y);
      Vec base = g->rgb;
      float growth = smooth((v->age - 1.3f) / 5.8f) * (.25f + .75f * g->cover);
      float close = smooth((dist - 190) / 3400);
      base =
          mix(base, (Vec){.106f, .206f, .035f}, growth * (.24f + .76f * close));
      float water = v->wet * g->pool;
      base = mul(base,
                 (.47f + .72f * sat(dot(g->n, v->sun))) * (1 - .57f * v->wet));
      Vec ray = unit(sub(v->eye, p));
      float sheen = powf(sat(dot(unit(add(ray, v->sun)), g->n)), 24);
      base = add(base, mul((Vec){.12, .136, .15}, v->wet * sheen));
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
      if (d > 500) {
        float drift =
            (38 + (v->time - 38) * smooth((v->time - 40.4f) / 1.6f)) * .94f;
        float patch = sinf(.0012f * p.x + .00086f * p.y + drift) +
                      .64f * cosf(.0032f * p.x - .0013f * p.y + drift);
        base = mul(base, 1 + smooth((d - 500) / 3500) * .115f * patch);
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
  free(lines);
  clay_detail(v);
}

typedef struct {
  Vec base;
  float kind, angle, start, size;
} Site;
void meadow(View *v, int n, Site *sites) {
  for (int i = 0; i < n; i++) {
    Site s = sites[i];
    float age = v->age - s.start;
    if (age <= 0)
      continue;
    float mature = smooth(age / 6), late = smooth(age / 105);
    int grass = s.kind >= 2;
    float length = s.size * (grass ? (s.kind == 2 ? 31 : 24) : 6) *
                   (mature + late * 1.24f);
    Vec p = project(v, s.base);
    if (p.z <= 0)
      continue;
    float pixels = v->f * length / p.z;
    if (p.x < -pixels || p.y < -pixels || p.x > v->w + pixels ||
        p.y > v->h + pixels || pixels < .48)
      continue;
    float dt = fmaxf(0, v->time - 104);
    float wind = v->time - .84f * (dt - 2 * (1 - expf(-dt / 2)));
    float wave = sinf(.012 * s.base.x + .008 * s.base.y + wind * 3.2f) +
                 .43 * sinf(wind * 5.1 + .02 * s.base.x);
    float shade = .66 + .23 * sinf(7 * s.angle) + .18 * wave;
    Vec green =
        mul(grass ? (Vec){.134, .263, .028} : (Vec){.061, .215, .026}, shade);
    int steps = pixels > 35 ? 7 : pixels > 5 ? 4 : 2;
    int blades = grass ? 8 : 9;
    for (int b = 0; b < blades; b++) {
      float theta = s.angle + 2.4 * b;
      Vec out = {cosf(theta), sinf(theta), 0}, side = {-out.y, out.x, .05};
      float len = length * (.72 + .28 * cosf(.67 * b + s.angle));
      Vec a = s.base, c = s.base;
      a.z -= .08;
      c.z -= .08;
      for (int j = 0; j <= steps; j++) {
        float u = (float)j / steps;
        Vec m = add(s.base, mul(out, len * u * (grass ? .11 + .52 * u : 1)));
        m.z += len * u * (grass ? 1.15 - .44 * u : .55 - .3 * u) + .025;
        m.x += len * u * u * wave * (grass ? .19 : .025);
        float width = length * (grass ? .033 * (1.01 - u * u)
                                      : .176 * (.015 + sinf(u * 3.14)));

        Vec x = add(m, mul(side, width)), y = sub(m, mul(side, width));
        Vec col = mul(green, .5 + .7 * u);
        if (j) {
          face(v, a, c, x, col, .47);
          face(v, c, x, y, col, .47);
        }
        a = x;
        c = y;
      }
    }
  }
}

// Estimate contact shadows along the projected light ray. Limit the search
// to nearby depth layers, so the far ridge cannot shade a nearby leaf.
void shadows(View *v, float *mask) {
  float sx = dot(v->sun, v->right), sy = -dot(v->sun, v->up),
        sz = dot(v->sun, v->front);
  for (int j = 0; j < v->h; j++)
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
