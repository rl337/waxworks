#include "bench_camera.c"
static Vec shaded(View *v, Vec a, Vec b, Vec c, Vec rgb, float translucency) {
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
  return color;
}
typedef int (*TileSubmit)(int,int,const StrandFace*,const size_t*,const int*);
int tile_pass(View *v, int count, const Vec *points, const Vec *colors,
              const Vec *normals, int grid, float trans, TileSubmit submit) {
  if (grid < 1 || grid > MAX_GRID || count < 0) return -1;
  if (!count) return 0;
  int cols=(v->w+TILE-1)/TILE, rows=(v->h+TILE-1)/TILE;
  int tiles=cols*rows, used=0;
  size_t *offset=calloc(tiles+1,sizeof(size_t));
  StrandFace *faces=malloc(sizeof(StrandFace)*(size_t)count);
  int *ids=NULL;
  if (!offset || !faces) goto fail;
  size_t links=0;
  for(int i=0;i<count;i++,points+=3) {
    Vec a=project(v,points[0]), b=project(v,points[1]), c=project(v,points[2]);
    if (a.z<.001f || b.z<.001f || c.z<.001f) continue;
    float left=fminf(a.x,fminf(b.x,c.x)),right=fmaxf(a.x,fmaxf(b.x,c.x));
    float top=fminf(a.y,fminf(b.y,c.y)),bottom=fmaxf(a.y,fmaxf(b.y,c.y));
    if (right<0 || bottom<0 || left>=v->w || top>=v->h) continue;
    int l=fmaxf(0,left), r=fminf(v->w-1,right);
    int t=fmaxf(0,top), bot=fminf(v->h-1,bottom);
    Vec color;
    if (!normals) {
      color=shaded(v,points[0],points[1],points[2],colors[i],trans);
    } else {
    Vec n=unit(normals[i]),eye=unit(sub(v->eye,points[0]));
    float rim=1-sat(dot(eye,n));
    float diffuse=.42f+.65f*sat((dot(n,v->sun)+.4f)/1.4f)+.13f*n.z+.22f*rim*rim*rim;
    color=mul(colors[i],diffuse);
    }
    faces[used++]=(StrandFace){a,b,c,color,l,r,t,bot};
    for(int y=t/TILE;y<=bot/TILE;y++)
      for(int x=l/TILE;x<=r/TILE;x++) {
        if (++links>32000000) goto fail;
        offset[y*cols+x]++;
      }
  }
  if (links) {
    ids=malloc(links*sizeof(int));
    if (!ids) goto fail;
  }
  // Convert counts to ends, then fill backwards to recover starts.
  for(int i=1;i<=tiles;i++) offset[i]+=offset[i-1];
  for(int i=used-1;i>=0;i--){
    StrandFace f=faces[i];
    for(int y=f.t/TILE;y<=f.bottom/TILE;y++)
      for(int x=f.l/TILE;x<=f.r/TILE;x++)
        ids[--offset[y*cols+x]]=i;
  }
  if (submit && used) {
    int result=submit(used,tiles,faces,offset,ids);
    free(ids); free(faces); free(offset);
    return result;
  }
  free(ids); free(faces); free(offset); return 0;
fail:
  free(ids); free(faces); free(offset); return -1;
}
