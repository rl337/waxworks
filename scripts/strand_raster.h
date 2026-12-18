// Opaque fibre ribbons. Reuse the camera projection and the opaque scene
// beneath each base pixel. Each touched tile gets a private subpixel z-buffer.
enum { TILE = 16, MAX_GRID = 4, TILE_AREA = TILE*TILE };
typedef struct {
  Vec a,b,c,color;
  int l,r,t,bottom;
} StrandFace;

// One writer owns each tile. Both schedules run the exact same ordered
// depth tests and subpixel sum. The scratch buffers belong to this thread.
typedef struct {
  View *v;
  int cols,tiles,grid;
  const size_t *offset;
  const StrandFace *faces;
  const int *ids;
} StrandBatch;

static inline int resolve_tiles(const StrandBatch *batch,int start,int end) {
  View *v=batch->v;
  int grid=batch->grid,cols=batch->cols,touched=0;
  const int *ids=batch->ids;
  const size_t *offset=batch->offset;
  const StrandFace *faces=batch->faces;
  int samples=grid*grid;
  float depth[TILE_AREA*MAX_GRID*MAX_GRID];
  Vec rgb[TILE_AREA*MAX_GRID*MAX_GRID];
  for(int k=start;k<end;k++){
    if(offset[k]==offset[k+1]) continue;
    int x0=k%cols*TILE,y0=k/cols*TILE;
    int width=fminf(TILE,v->w-x0),height=fminf(TILE,v->h-y0);
    touched+=width*height;
#ifdef WW_STRAND_LANES
    // A ribbon behind even the furthest opaque pixel cannot contribute
    // to this tile. Still resolve untouched pixels in the original order.
    float farthest=0;
#endif
    for(int y=0;y<height;y++) for(int x=0;x<width;x++){
      int p=(y+y0)*v->w+x+x0, base=(y*TILE+x)*samples;
#ifdef WW_STRAND_LANES
      farthest=fmaxf(farthest,v->depth[p]);
#endif
      for(int s=0;s<samples;s++){
        depth[base+s]=v->depth[p];
        rgb[base+s]=v->rgb[p];
      }
    }
    for(size_t j=offset[k];j<offset[k+1];j++){
      StrandFace f=faces[ids[j]];
#ifdef WW_STRAND_LANES
      if(f.a.z>=farthest && f.b.z>=farthest && f.c.z>=farthest) continue;
#endif
      Vec a=f.a,b=f.b,c=f.c,u=sub(b,a),w=sub(c,a);
      float det=u.x*w.y-u.y*w.x;
      if(fabsf(det)*samples<1e-6f) continue;
      int l=fmaxf(x0,f.l),r=fminf(x0+width-1,f.r);
      int t=fmaxf(y0,f.t),bot=fminf(y0+height-1,f.bottom);
      float near=fminf(a.z,fminf(b.z,c.z));
#ifdef WW_STRAND_LANES
      // Long diagonal fibres cover little of their bounding rectangle.
      // Bound each signed barycentric numerator over the 4x4 sample square.
      // Its extrema lie 3/8 pixel from the centre along both axes. Include
      // the existing 1e-5 edge tolerance and roundoff in the product scale.
      // Borderline pixels still execute all 16 original depth tests.
      float sign=det<0?-1.f:1.f;
      float pad=.0001f*(1+fabsf(u.x)+fabsf(w.x))*
                       (1+fabsf(u.y)+fabsf(w.y));
      float um=.375f*(fabsf(w.x)+fabsf(w.y))+pad;
      float un=.375f*(fabsf(u.x)+fabsf(u.y))+pad;
      float us=.375f*(fabsf(w.x-u.x)+fabsf(w.y-u.y))+pad+fabsf(det);
      // Reject a whole clipped tile when every centre fails the same
      // edge test. Linear edge extrema occur at rectangle corners.
      if(grid==4 && r-l>=4 && bot-t>=4) {
        float hx=.5f*(r-l),hy=.5f*(bot-t);
        float cx=l-a.x+hx+.5f,cy=t-a.y+hy+.5f;
        float m=sign*(cx*w.y-cy*w.x),n=sign*(cy*u.x-cx*u.y);
        if(m < -um-hx*fabsf(w.y)-hy*fabsf(w.x) ||
           n < -un-hx*fabsf(u.y)-hy*fabsf(u.x) ||
           m+n > us+hx*fabsf(w.y-u.y)+hy*fabsf(w.x-u.x)) continue;
      }
#endif
      for(int y=t;y<=bot;y++) for(int x=l;x<=r;x++){
        if (near>=v->depth[y*v->w+x]) continue;
#ifdef WW_STRAND_LANES
        if(grid==4) {
          float cx=x-a.x+.5f,cy=y-a.y+.5f;
          float m=sign*(cx*w.y-cy*w.x),n=sign*(cy*u.x-cx*u.y);
          if(m < -um || n < -un || m+n > us) continue;
        }
#endif
        int base=((y-y0)*TILE+x-x0)*samples;
        for(int sy=0;sy<grid;sy++) for(int sx=0;sx<grid;sx++){
          float dx=x-a.x+(sx+.5f)/grid,dy=y-a.y+(sy+.5f)/grid;
          float m=(dx*w.y-dy*w.x)/det,n=(dy*u.x-dx*u.y)/det;
          if(m<-.00001f || n<-.00001f || m+n>1.00001f) continue;
          float z=1/((1-m-n)/a.z+m/b.z+n/c.z);
          int idx=base+sy*grid+sx;
          if(z<depth[idx]) { depth[idx]=z; rgb[idx]=f.color; }
        }
      }
    }
    for(int y=0;y<height;y++) for(int x=0;x<width;x++){
      int p=(y+y0)*v->w+x+x0, base=(y*TILE+x)*samples;
      Vec sum={0};
      for(int s=0;s<samples;s++) sum=add(sum,rgb[base+s]);
      v->rgb[p]=mul(sum,1.f/samples);
      v->depth[p]=depth[base+(grid/2)*(grid+1)];
    }
  }
  return touched;
}

#ifdef WW_STRAND_LANES
#include <stdatomic.h>
#include <pthread.h>
typedef struct {
  const StrandBatch *batch;
  atomic_int next,touched;
} StrandQueue;

static void *strand_tiles(void *data) {
  StrandQueue *q=data;
  int touched=0,tiles=q->batch->tiles;
  for(;;) {
    int start=atomic_fetch_add(&q->next,8);
    if(start>=tiles)break;
    touched+=resolve_tiles(q->batch,start,start+8<tiles?start+8:tiles);
  }
  atomic_fetch_add(&q->touched,touched);
  return NULL;
}
#endif

// A long diagonal hair intersects only a narrow strip of its bounding
// box. Clip all three projected edges to a tile row before allocating
// links. Use identical bounds for prefix counts and ordered insertion.
static inline void strand_columns(const StrandFace *f, int row, int *lo, int *hi) {
  *lo=f->l/TILE;
  *hi=f->r/TILE;
  if (*hi-*lo<3 || f->bottom-f->t<TILE) return;
  Vec p[3]={f->a,f->b,f->c};
  float top=row*TILE-1.f, bottom=(row+1)*TILE+1.f;
  float left=f->r, right=f->l;
  for(int k=0;k<3;k++) {
    Vec a=p[k], b=p[(k+1)%3];
    if (a.y>b.y) { Vec tmp=a; a=b; b=tmp; }
    if (a.y>bottom || b.y<top) continue;
    float x=a.x, z=b.x;
    if (b.y-a.y>1.e-5f) {
      if (a.y<top) x=a.x+(b.x-a.x)*((top-a.y)/(b.y-a.y));
      if (b.y>bottom) z=a.x+(b.x-a.x)*((bottom-a.y)/(b.y-a.y));
    }
    left=fminf(left,fminf(x,z));
    right=fmaxf(right,fmaxf(x,z));
  }
  *lo=(int)fmaxf(f->l,left-1.f)/TILE;
  *hi=(int)fminf(f->r,right+1.f)/TILE;
}

int strand_pass(View *v, int count, const Vec *points, const Vec *colors,
                const Vec *normals, int grid) {
  if (grid < 1 || grid > MAX_GRID || count < 0) return -1;
  if (!count) return 0;
  int cols=(v->w+TILE-1)/TILE, rows=(v->h+TILE-1)/TILE;
  int tiles=cols*rows, used=0, touched=0;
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
    Vec n=unit(normals[i]),eye=unit(sub(v->eye,points[0]));
    float rim=1-sat(dot(eye,n));
    float diffuse=.42f+.65f*sat((dot(n,v->sun)+.4f)/1.4f)+.13f*n.z+.22f*rim*rim*rim;
    faces[used++]=(StrandFace){a,b,c,mul(colors[i],diffuse),l,r,t,bot};
    for(int y=t/TILE;y<=bot/TILE;y++) {
      int lo,hi;
      strand_columns(&faces[used-1],y,&lo,&hi);
      for(int x=lo;x<=hi;x++) {
        if (++links>32000000) goto fail;
        offset[y*cols+x]++;
      }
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
    for(int y=f.t/TILE;y<=f.bottom/TILE;y++) {
      int lo,hi;
      strand_columns(&f,y,&lo,&hi);
      for(int x=lo;x<=hi;x++)
        ids[--offset[y*cols+x]]=i;
    }
  }
  StrandBatch batch={v,cols,tiles,grid,offset,faces,ids};
#ifdef WW_STRAND_LANES
  StrandQueue queue={&batch,0,0};
  pthread_t threads[WW_STRAND_LANES-1];
  int started=0;
  while(started<WW_STRAND_LANES-1 && !pthread_create(threads+started,NULL,strand_tiles,&queue))started++;
  strand_tiles(&queue);
  for(int i=0;i<started;i++)pthread_join(threads[i],NULL);
  touched=atomic_load(&queue.touched);
#else
  touched=resolve_tiles(&batch,0,tiles);
#endif
  free(ids); free(faces); free(offset);
  return touched;
fail:
  free(ids); free(faces); free(offset);
  return -1;
}
