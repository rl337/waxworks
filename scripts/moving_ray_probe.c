// Native traversal for the CPU motion study. All lengths in metres.
#include <math.h>
#include <stdint.h>
typedef struct {float x,y,z;} V;
typedef struct {float lo[3],hi[3]; uint32_t next,start,count;} Node;
typedef struct {const Node *tree; const uint32_t *order; const V *tri;} Scene;
static V sub(V a,V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};}
static V add(V a,V b){return (V){a.x+b.x,a.y+b.y,a.z+b.z};}
static V mul(V v,float s){return (V){v.x*s,v.y*s,v.z*s};}
static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V cross(V a,V b){return (V){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static V unit(V a){return mul(a,1/sqrtf(dot(a,a)));}
// Near edge-on facets lose depth precision when the triple products cancel.
typedef struct {double x,y,z;} D;
static D delta(V a,V b){return (D){(double)a.x-b.x,(double)a.y-b.y,(double)a.z-b.z};}
static D dcross(D a,D b){return (D){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static double ddot(D a,D b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static int trace(Scene s,V o,V d,float *limit,int brute){
    float origin[]={o.x,o.y,o.z},dir[]={d.x,d.y,d.z};
    int hit=-1;
    uint32_t cursor=0;
    while(cursor<s.tree->next){
        const Node *n=s.tree+cursor;
        float near=0,far=*limit;
        for(int a=0;a<3&&!brute;a++){
            float low=n->lo[a]-origin[a],high=n->hi[a]-origin[a];
            if(dir[a]==0){if(low>0||high<0)far=-1;continue;}
            low/=dir[a];high/=dir[a];
            near=fmaxf(near,fminf(low,high));far=fminf(far,fmaxf(low,high));
        }
        if(far+1e-9f<near){cursor=n->next;continue;}
        cursor++;
        for(uint32_t j=0;j<n->count;j++){
            int id=s.order[n->start+j];
            const V *v=s.tri+3*id;
            D direction={d.x,d.y,d.z};
            D a=delta(v[1],v[0]),b=delta(v[2],v[0]),p=dcross(direction,b);
            double det=ddot(a,p);
            if(fabs(det)<1e-16)continue;
            D t=delta(o,*v),q=dcross(t,a);
            double u=ddot(t,p)/det,w=ddot(direction,q)/det;
            if(u<0||w<0||u+w>1)continue;
            float dist=(float)(ddot(b,q)/det);
            if(dist>1e-7f&&(dist<*limit||(dist==*limit&&id<hit))){*limit=dist;hit=id;}
        }
    }
    return hit;
}
void probes(const Node *n,const uint32_t *order,const V *v,const V *rays,int count,int brute,float *out){
    for(int i=0;i<count;i++){
        float t=1;
        int id=trace((Scene){n,order,v},rays[2*i],rays[2*i+1],&t,brute);
        out[2*i]=id;out[2*i+1]=t;
    }
}
static float clamp(float x){return fmaxf(0,fminf(1,x));}
void render(const Node *n,const uint32_t *order,const V *v,const V *colors,int width,int height,uint8_t *pixels){
    Scene s={n,order,v};
    V light=unit((V){-.56f,-1,.68f});
    V mirror=unit((V){-2.4f,-1,0});
    for(int j=0;j<height;j++)for(int i=0;i<width;i++){
        float x=(i+.5f)*.014f/width-.0055f,z=.00545f-(j+.5f)*.014f/width;
        V o={x,-.022f,z},d={0,1,0};
        int reflected=x>.00255f;
        if(reflected){
            o.y=-.003f-2.4f*(x-.003f);
            d=sub(d,mul(mirror,2*dot(mirror,d)));
        }
        float t=(.0023f-o.y)/d.y;
        int hit=trace(s,o,d,&t,0);
        V p=add(o,mul(d,t)),normal={0,-1,0},color={.115,.235,.226};
        if(hit>=0){
            const V *a=v+3*hit;
            normal=unit(cross(sub(a[1],a[0]),sub(a[2],a[0])));
            if(dot(normal,d)>0)normal=mul(normal,-1);
            color=colors[hit];
        }else if(z<-.0001f)color=(V){.07,.038,.018};
        float shadow=.05f;
        int blocked=trace(s,add(p,mul(normal,1e-6f)),light,&shadow,0)>=0;
        float illumination=.22f+.1f*normal.z+(blocked?0:1.15f*clamp(dot(normal,light)));
        color=mul(color,illumination);
        if(reflected)color=add(mul(color,.69f),(V){.005f,.012f,.023f});
        if(fabsf(x-.00255f)<.000025f)color=(V){.67f,.45f,.2f};
        *pixels++=255*sqrtf(clamp(color.x));
        *pixels++=255*sqrtf(clamp(color.y));
        *pixels++=255*sqrtf(clamp(color.z));
    }
}
