// A serial producer retains the original growth, contact and triangle order.
// Each worker consumes an ordered list for disjoint scanlines. Batches bound
// memory and finish before a new one can reuse the buffers.
#include <pthread.h>
#include <stdatomic.h>
enum { BAND=48, LANES=8, LIMIT=131072, LINKS=LIMIT*3 };
typedef struct {Vertex a,b,c;} Tri;
typedef struct {int next,id;} Link;
typedef struct {
  Tri *tris; Link *links;
  int *head,*tail,bands,used,count;
  atomic_int next;
  View *view;
} Queue;
static _Thread_local Queue *active;
static _Thread_local int low,high;
static void raster(View*,Vertex,Vertex,Vertex);
static void *consume(void *arg){
  Queue *q=arg;
  for(;;){
    int k=atomic_fetch_add(&q->next,1);
    if(k>=q->bands)break;
    low=k*BAND;high=low+BAND;
    for(int j=q->head[k];j;j=q->links[j].next){
      Tri *p=q->tris+q->links[j].id;
      raster(q->view,p->a,p->b,p->c);
    }
    q->head[k]=q->tail[k]=0;
  }
  low=high=0;
  return NULL;
}
static void flush_queue(Queue *q){
  if(!q->count)return;
  atomic_store(&q->next,0);
  pthread_t threads[LANES-1];
  int n=0;
  if(q->count>512)
    while(n<LANES-1 && !pthread_create(threads+n,NULL,consume,q))n++;
  consume(q);
  for(int i=0;i<n;i++)pthread_join(threads[i],NULL);
  q->used=q->count=0;
}
static void release_queue(Queue *q){
  free(q->tris);free(q->links);free(q->head);free(q->tail);free(q);
}
static void begin_queue(View *v){
  Queue *q=calloc(1,sizeof(Queue));
  if(!q)return;
  atomic_init(&q->next,0);
  q->view=v;
  q->bands=(v->h+BAND-1)/BAND;
  q->head=calloc(q->bands,sizeof(int));q->tail=calloc(q->bands,sizeof(int));
  q->tris=malloc(sizeof(Tri)*LIMIT);q->links=malloc(sizeof(Link)*(LINKS+1));
  if(!q->tris||!q->links||!q->head||!q->tail){release_queue(q);return;}
  active=q;
}
static void end_queue(void){
  if(active){flush_queue(active);release_queue(active);active=NULL;}
}
static void triangle(View *v, Vertex a,Vertex b,Vertex c){
  Queue *q=active;
  if(!q){raster(v,a,b,c);return;}
  if(a.p.z<.001f||b.p.z<.001f||c.p.z<.001f)return;
  if(fminf(a.p.x,fminf(b.p.x,c.p.x))>=v->w||
     fmaxf(a.p.x,fmaxf(b.p.x,c.p.x))<=-1)return;
  if(fminf(a.p.y,fminf(b.p.y,c.p.y))>=v->h||fmaxf(a.p.y,fmaxf(b.p.y,c.p.y))<=-1)return;
  int top=fmaxf(0,fminf(a.p.y,fminf(b.p.y,c.p.y)));
  int bot=fminf(v->h-1,fmaxf(a.p.y,fmaxf(b.p.y,c.p.y)));
  if(top>bot)return;
  top/=BAND;bot/=BAND;
  if(q->count==LIMIT||q->used+bot-top+1>LINKS)flush_queue(q);
  int id=q->count++;
  q->tris[id]=(Tri){a,b,c};
  for(int i=top;i<=bot;i++){
    int j=++q->used;
    q->links[j]=(Link){0,id};
    if(q->tail[i])q->links[q->tail[i]].next=j;
    else q->head[i]=j;
    q->tail[i]=j;
  }
}
void depth2(const float *p,float *out,int w,int first,int last){
  for(int j=first;j<last;j++){
    const float *r=p+j*4*w;
    for(int i=0;i<w;i++,r+=2)
      out[j*w+i]=fminf(fminf(r[0],r[1]),fminf(r[2*w],r[2*w+1]));
  }
}
