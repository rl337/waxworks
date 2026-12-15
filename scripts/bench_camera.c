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
  float *wind;
  int cells;
  float scales[3];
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
void terrain(View *v, int nx, int ny, Ground *g) {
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
  free(lines);
  clay_detail(v);
}

typedef struct {
  Vec base;
  float kind, angle, start, size, fertility, first, count;
} Site;
// A low-detail corolla for neighbouring plants. Each notched draba petal
// shares its base, whereas pimpernel has five broad, overlapping lobes.
static void bloom(View *v, Vec center, float angle, float radius, int scarlet) {
  if (radius < .04f)
    return;
  Vec normal = unit((Vec){.37f * cosf(angle), .37f * sinf(angle) - .26f, 1});
  Vec x = unit(cross((Vec){0, 1, 0}, normal)), y = cross(normal, x);
  Vec pigment = scarlet ? (Vec){.92f, .074f, .016f} : (Vec){.84f, .86f, .78f};
  Vec heart = scarlet ? (Vec){.14f, .014f, .047f} : (Vec){.24f, .33f, .024f};
  int count = scarlet ? 5 : 8;
  for (int i = 0; i < count; i++) {
    float a =
        angle + i * 6.2831853f / count + (scarlet ? 0 : (i % 2 ? -.18f : .18f));
    Vec dir = add(mul(x, cosf(a)), mul(y, sinf(a)));
    Vec axis = cross(normal, dir);
    Vec inner = add(center, mul(dir, radius * .22f));
    Vec outer = add(center, mul(add(dir, mul(normal, .22f)), radius));
    Vec mid = add(center, mul(add(dir, mul(normal, .1f)), radius * .68f));
    Vec width = mul(axis, radius * (scarlet ? .45f : .19f));
    Vec a1 = add(mid, width), a2 = sub(mid, width);
    Vec b1 = add(outer, mul(width, .48f)), b2 = sub(outer, mul(width, .48f));
    Vec c1 = add(inner, mul(width, .31f)), c2 = sub(inner, mul(width, .31f));
    face(v, center, c1, c2, heart, .25f);
    face(v, c1, c2, a1, pigment, .36f);
    face(v, c2, a1, a2, pigment, .36f);
    face(v, a1, a2, b1, pigment, .36f);
    face(v, b1, b2, a2, pigment, .36f);
    Vec stamen = add(inner, mul(normal, radius * .24f));
    face(v, stamen, add(stamen, mul(axis, radius * .09f)),
         add(center, mul(normal, radius * .17f)), (Vec){1, .61f, .038f}, .2f);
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
  Vec m = s.base, side = mul(v->right, .24f * size);
  float delay = 108 + 5 * s.start + 18 * sinf(s.angle * 13) - 11 * s.fertility;
  for (int k = 1; k <= 4; k++) {
    float u = k * .25f;
    Vec node = add(s.base, mul(along, 14 * size * u));
    node.z += size * (7 * u + 11 * u * u);
    node = add(node, mul(air, 2.5f * u * u));
    face(v, sub(m, side), add(m, side), sub(node, side), green, .3f);
    face(v, add(m, side), add(node, side), sub(node, side), green, .3f);
    m = node;
    Vec axis = k % 2 ? across : along;
    for (int sign = -1; sign <= 1; sign += 2) {
      Vec leaf = mul(axis, sign * size * (8 - .6f * k));
      Vec tip = add(add(node, leaf), (Vec){0, 0, 2 * size});
      Vec mid = add(add(node, mul(leaf, .45f)), (Vec){0, 0, 2.6f * size});
      Vec w = mul(k % 2 ? along : across, 2.1f * size);
      face(v, node, add(mid, w), tip, green, .38f);
      face(v, node, sub(mid, w), tip, mul(green, .83f), .38f);
    }
    if (k == 3 || (k == 4 && cosf(7 * s.angle) > .52f)) {
      float grow = smooth((v->age - delay - 8 * (k - 3) + 12) / 15);
      if (grow <= 0)
        continue;
      Vec tip = add(node, mul(axis, (k == 3 ? -1 : 1) * 8 * size * grow));
      tip.z += size * grow * 8;
      tip = add(tip, mul(air, grow * 1.2f));
      face(v, sub(node, side), add(node, side), sub(tip, side), green, .3f);
      face(v, add(node, side), sub(tip, side), add(tip, side), green, .3f);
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
  Vec side = mul(v->right, .15f * s.size * t);
  Vec green = {.095, .161, .028};
  for (int k = 1; k <= 6; k++) {
    float u = k / 6.f;
    Vec tip = add(s.base, mul(air, h * .15f * u * u));
    tip.x += h * u * u * .14f * cosf(s.angle);
    tip.y += h * u * u * .14f * sinf(s.angle);
    tip.z += h * u;
    face(v, sub(m, side), add(m, side), sub(tip, side), green, .3f);
    face(v, add(m, side), add(tip, side), sub(tip, side), green, .3f);
    m = tip;
  }
  for (int b = 0; b < 4; b++) {
    float a = b * 2.4f + s.angle;
    Vec bud = add(m, (Vec){t * cosf(a), t * sinf(a), t * (b * .38f - .6f)});
    face(v, sub(m, side), add(m, side), bud, green, .3f);
    float open = smooth((v->age - start - 44 - 4 * b) / 7);
    if (open > 0)
      bloom(v, bud, a, 1.8f * open, 0);
    Vec up = mul(v->up, t * .83f), r = mul(v->right, t * .59f);
    face(v, sub(bud, up), add(bud, r), sub(bud, r), green, .3f);
    face(v, add(bud, up), add(bud, r), sub(bud, r), mul(green, 1.6f), .3f);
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

static void tuft(Canopy *canopy, View *v, Site s, Rock *rocks, Vec air,
                 float pixels, float age, float edge, float pale) {
  int fine = s.kind == 2;
  GrassTiming timing = fine ? silver : blue;
  float speed = (.83f + .26f * s.fertility + .09f * cosf(3 * s.angle));
  float days = age * speed;
  float late = smooth(days / timing.fill);
  float length = s.size * (fine ? 11 : 8.5f) * (1 + .46f * late) *
                 (1 + .54f * edge * late);
  // Contact solving depends on angular size, not the supersampling grid.
  float contactPixels = pixels * 576.f / v->w;
  // Retain extra geometric detail for UHD without promoting every blade
  // in a distant field to the full macro tessellation.
  pixels *= sqrtf(576.f / v->w);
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
    if (t <= 0)
      continue;
    float growth = smooth(t / timing.expansion);
    float span = length * (b ? .79f + .16f * cosf(phase * 3) : 1);
    Vec axis = {cosf(phase), sinf(phase), 0};
    Vec root = s.base;
    if (b)
      root = add(root, mul(axis, span * growth * .026f));
    if (s.count)
      root = drape(root, s, rocks, 64);
    float lean = b ? (fine ? .40f : 1.55f) * growth : .07f;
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
            triangle(v, prev[h - 1], prev[h], cur[h - 1]);
            triangle(v, cur[h - 1], prev[h], cur[h]);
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

void meadow(View *v, int n, Site *sites, Rock *rocks) {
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
    int steps = pixels > 35 ? 7 : pixels > 5 ? 4 : 2;
    if (s.count && pixels > 4)
      steps = 9;
    float edge = 0;
    Rock *nearby = rocks + (int)s.first;
    if (grass)
      for (int k = 0; k < (int)s.count; k++)
        edge = fmaxf(edge, smooth((14 - nearby[k].gap) / 10));
    if (grass) {
      tuft(canopy, v, s, nearby, air, pixels, age, edge, pale);
      continue;
    }
    int blades = pixels < 2 ? 4 : 9;
    for (int b = 0; b < blades; b++) {
      float theta = s.angle + 2.4 * b;
      Vec out = {cosf(theta), sinf(theta), 0}, side = {-out.y, out.x, .05};
      float len = length * (.72 + .28 * cosf(.67 * b + s.angle));
      Vec root = s.base;
      Vec a = root, c = root;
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
          face(v, a, c, x, col, .47);
          face(v, c, x, y, col, .47);
        }
        a = x;
        c = y;
      }
    }
  }
  if (canopy) {
    free(canopy->items);
    free(canopy);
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
