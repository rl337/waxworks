// LIVE-08. Kilometres, seconds. Camera looks along +Y, Z is altitude.
#include <math.h>
#include <stdint.h>
#include <string.h>
#ifdef __CUDACC__
#define WW_DEVICE __device__
#define WW_PIXEL_LOOP int i=blockIdx.x*blockDim.x+threadIdx.x, j=blockIdx.y*blockDim.y+threadIdx.y; if(i<w && j<stop)
#define WW_KERNEL __global__
#else
#define WW_DEVICE
#define WW_PIXEL_LOOP for(int j=start;j<stop;j++)for(int i=0;i<w;i++)
#define WW_KERNEL
#endif
static WW_DEVICE inline float blend(float a,float b,float t){return a+(b-a)*t;}
static WW_DEVICE inline float sat(float x){return fminf(1,fmaxf(x,0));}
static WW_DEVICE inline float ease(float x){return x*x*(3-2*x);}
static WW_DEVICE inline float noise(const float *p,float x,float y,float z){
    x+=2048; y+=2048; z+=2048;
    int i=(int)x,j=(int)y,k=(int)z;
    float u=ease(x-i),v=ease(y-j),w=ease(z-k);
    int a=i&127,b=(i+1)&127,c=(j&127)<<7,d=((j+1)&127)<<7;
    const float *s=p+((k&127)<<14),*t=p+(((k+1)&127)<<14);
    return blend(blend(blend(s[c+a],s[c+b],u),blend(s[d+a],s[d+b],u),v),
                 blend(blend(t[c+a],t[c+b],u),blend(t[d+a],t[d+b],u),v),w);
}
static WW_DEVICE inline float lobe(float x,float y,float z,float a,float b,float c,
                         float rx,float ry,float rz){
    x=(x-a)/rx;y=(y-b)/ry;z=(z-c)/rz;
    return (1-x*x-y*y-z*z)*fminf(rx,rz);
}
static WW_DEVICE inline float density(const float *p,float x,float y,float z,float t,int fine){
    if(z<.97f||z>5.7f)return 0;
    // Renew the small eddies instead of stretching their texture coordinates
    // indefinitely. Keep the original short study through second ten.
    float age=fmaxf(0,t-10);
    float shear=t-age+22*age/(22+age);
    float h=z-1, drift=t*.024f+.005f*h*shear;
    x-=drift; y+=.009f*t;
    float q=z-t*.008f-.009f*shear*sat(h);
    float a=noise(p,x*1.3f,y*1.3f,q*1.3f);
    float b=noise(p,2.8f*x+4,2.8f*y,2.8f*q);
    float u=x+.21f*a,v=y+.18f*b,r=z+.14f*b;
    // Extend the ten-second motion test without lifting a detached cap
    // out of the volume. New updrafts grow behind the passing near shelf.
    float build=ease(sat(age/95));
    float clear=ease(sat((age-92)/76));
    float f=lobe(u,v,r,0,6.9f,1.12f,6.4f,2.2f,1.05f);
    f=fmaxf(f,lobe(u,v,r,1.8f,7.4f,2.05f,2.45f,1.74f,1.96f));
    f=fmaxf(f,lobe(u,v,r,1.25f,7.5f,3.12f+.012f*fminf(t,10)+.45f*build,1.14f,1.12f,1.27f));
    f=fmaxf(f,lobe(u,v,r,2.75f,7.2f,2.78f,1.23f,1.31f,1.05f));
    f=fmaxf(f,lobe(u,v,r,-.48f,6.8f,2.13f,1.08f,1.08f,1.22f));
    f=fmaxf(f,lobe(u,v,r,-3.85f,6.25f,1.51f,2.26f,1.55f,1.3f));
    f=fmaxf(f,lobe(u,v,r,-2.94f,3.85f,1.12f,2.72f,1.1f,1.06f));
    f=fmaxf(f,lobe(u,v,r,3.65f,4.4f,1.09f,2.1f,1.05f,.95f));
    if(age>0){
        f-=ease(sat(age/150))*(.35f+1.25f*sat(6-v));
        float pulse=build*(1-.77f*clear);
        float tower=lobe(u,v,r,-3.9f,8.6f,1.22f+1.32f*pulse,
                         1.82f,1.42f,.78f+1.52f*pulse);
        float side=lobe(u,v,r,-5.4f,8.35f,1.35f+1.08f*pulse,
                        1.52f,1.25f,.61f+.94f*pulse);
        float bank=lobe(u,v,r,-6.8f,8.6f,1.26f,3.4f,1.75f,1.22f);
        f=fmaxf(f,fmaxf(tower,fmaxf(side,bank))-2.1f*(1-ease(sat(age/54)))-.64f*clear);
        f-=clear*(.72f+.38f*sat(u+4));
        // A younger, upwind cell takes over as the mature one dissolves.
        float young=ease(sat((age-83)/84));
        float cap=lobe(u,v,r,-7.72f,8.5f,1.2f+1.45f*young,
                       1.25f,1.22f,.72f+1.03f*young);
        float foot=lobe(u,v,r,-7.25f,8.25f,1.19f,2.86f,1.67f,1.08f);
        float flank=lobe(u,v,r,-6.42f,8.17f,1.06f+young,1.16f,1.1f,1.26f);
        f=fmaxf(f,fmaxf(foot,fmaxf(cap,flank))-2.3f*(1-ease(sat((age-70)/67))));
    }
    f+=.44f*a+.29f*b;
    if(f<-.53f)return 0;
    float base=h+.019f*b+.022f*a;
    if(base<0)return 0;
    f+=.213f*noise(p,5.7f*x,5.7f*y,5.7f*q)+.118f*noise(p,11.8f*x,11.8f*y,11.8f*q);
    if(fine){
        f+=.071f*noise(p,24*x,24*y,24*q)+.053f*noise(p,49*x,49*y,49*q)+.027f*noise(p,95*x,95*y,95*q);
    }
    return sat(f*2.2f)*sat(base*12)*(.79f+.21f*a);
}
static WW_DEVICE inline float light(const float *p,float x,float y,float z,float t){
    float depth=0,ds=.085f;
    for(int i=0;i<7;i++){
        x-=ds*.79f;y+=ds*.18f;z+=ds*.59f;
        depth+=density(p,x,y,z,t,0)*ds;
        ds*=1.52f;
    }
    return expf(-3.9f*depth);
}
#ifndef __CUDACC__
void sky(const float *p,uint8_t *rgb,int w,int start,int stop,float t,int samples){
    for(int j=start;j<stop;j++)for(int i=0;i<w;i++){
        float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)*16/(9*w))*.91125f;
        float warm=expf(-4*(u+.39f)*(u+.39f)-12*v*v);
        float R=76+118*warm+68*(1-v),G=105+76*warm+62*(1-v),B=151+22*warm+39*(1-v);
        float tr=1,r=0,g=0,b=0;
        float step=7.8f/samples;
        float jitter=p[(j*8191+i)&2097151]*.45f+.5f;
        for(float y=fmaxf(2.2f,.97f/v)+step*jitter;y<10.2f&&tr>.008f;y+=step){
            float x=y*u,z=v*y;
            if(z>5.7f)break;
            float d=density(p,x,y,z,t,1);
            if(d<=0)continue;
            float alpha=tr*(1-expf(-d*step*6.3f));
            float sun=light(p,x,y,z,t);
            float ambient=24+49*sat((z-1)*.42f)+4*y;
            // Faint variations in diffuse skylight across the lower deck.
            float underside = 1-sat((z-1)*2.5f);
            float pockets = noise(p,3*(x-.024f*t),3*(y+.009f*t),z)
                          + .45f*noise(p,8*(x-.024f*t),8*(y+.009f*t),z);
            float br=ambient+sun*181+underside*(6+13*pockets);
            r+=alpha*br;g+=alpha*(br+7-11*sun);b+=alpha*(br+20-36*sun);
            tr-=alpha;
        }
        int idx=3*(j*w+i);
        rgb[idx]=255*sat((r+tr*R)/255);
        rgb[idx+1]=255*sat((g+tr*G)/255);
        rgb[idx+2]=255*sat((b+tr*B)/255);
    }
}

#endif
// Projected direction of the setting sun. The observer looks into the light.
typedef struct {
    float base_km,depth_km,radius_km,center_km,distance_km;
    float drift_m_s,rise_m_s,tilt,rotation_rad_s,shelf_km;
    float anvil_km,flare_km,texture,bands,band_spacing_km;
    float background,opacity,rain,rain_offset_km,sun_x,sun_z,haze,billows,sun_strength;
    float mist_density,dust_density;
} Storm;
static WW_DEVICE inline float extent(const Storm *cfg){
    return fmaxf(10.2f,cfg->distance_km+fmaxf(cfg->shelf_km,cfg->radius_km)+1);
}
static WW_DEVICE inline float ceiling_km(const Storm *cfg){
    return fmaxf(5.7f,cfg->base_km+cfg->depth_km*1.13f+1);
}
// A frame-local density lattice, shared read-only by the camera and light rays.
// Coordinates are storm-relative km. The lower 24 slices hold precipitation.
enum { NX=256, NY=128, NZ=144, NZRAIN=24, PLANE=NX*NY };
size_t field_size(void){return (size_t)PLANE*NZ;}
static WW_DEVICE inline float sample_field(const float *grid,float x,float y,float z,int rain){
    x=x*7+120; y=y*7+64; z=z*7+NZRAIN;
    if(x<0||x>=NX-1||y<0||y>=NY-1||z<(rain?0:NZRAIN)||z>=(rain?NZRAIN-1:NZ-1))return 0;
    int i=(int)x,j=(int)y,k=(int)z;
    const float *a=grid+k*PLANE+j*NX+i,*b=a+PLANE;
    return blend(blend(blend(a[0],a[1],x-i),blend(a[NX],a[NX+1],x-i),y-j),
                 blend(blend(b[0],b[1],x-i),blend(b[NX],b[NX+1],x-i),y-j),z-k);
}
#ifndef __CUDACC__
static void deposit(float *grid,float x,float y,float z,float r,float rz,float weight,int rain){
    x=x*7+120;y=y*7+64;z=z*7+NZRAIN;
    r*=7;rz*=7;
    int lo=rain?(int)z:(int)fmaxf(NZRAIN,z-rz);
    int hi=rain?lo:(int)fminf(NZ-1,z+rz);
    for(int k=lo;k<=hi;k++){
        float dz=rain?0:(k-z)/rz;
        for(int j=(int)fmaxf(0,y-r);j<=fminf(NY-1,y+r);j++){
            float dy=(j-y)/r,remain=1-dz*dz-dy*dy;
            if(remain<=0)continue;
            for(int i=(int)fmaxf(0,x-r);i<=fminf(NX-1,x+r);i++){
                float dx=(i-x)/r,d=fmaxf(0,remain-dx*dx);
                grid[k*PLANE+j*NX+i]+=weight*d*d;
            }
        }
    }
}
// Each particle occupies a seeded subinterval of a path. Absolute time
// makes seeking independent of frame order, including rain already in flight.
static void paths(const float *p,const Storm *cfg,float *grid,float t,int slice,int lane_id,int opening,float *charges){
    float screen=t/40;
    float scale=cfg->radius_km/3.25f;
    int rain=slice<NZRAIN;
    // The side cells share the main storm's translating coordinate frame.
    // Keep the same condensation altitude and vary lateral speed and age.
    int wide=lane_id==-2;
    float size=wide?.74f:lane_id<0?.69f:lane_id>0?.82f:1;
    float ox=wide?-14.2f+.0035f*t:lane_id<0?-13.05f+.0056f*t:lane_id>0?10.6f-.0025f*t:0;
    float oy=wide?-.6f:lane_id<0?1.6f:lane_id>0?-1.2f:0;
    if(opening){
        // Converge before the main cell breaks up. Leave one flank in view.
        if(lane_id<0)ox=-14.3f+.0058f*t;
        if(lane_id>0)ox=11.8f-.0056f*t;
        ox+=8*ease(sat((screen-26)/11));
    }
    if(lane_id){
        p+=lane_id<0?370019:798023;
        t+=lane_id<0?190:-100;
    }
    for(int i=0;i<(rain?64:2240);i++){
        const float *s=p+16*i;
        float period=440+120*s[0],clock=t/period+.5f*(1+s[1]);
        int cycle=(int)floorf(clock);
        const float *q=p+65536+16*i+((unsigned)cycle&31)*32768;
        float u=clock-cycle,start=.35f*fmaxf(0,q[0]),end=1-.32f*fmaxf(0,q[1]);
        if(u<=start||u>=end)continue;
        float age=(u-start)/(end-start);
        float alpha=ease(sat(age*4))*ease(sat((1-age)*3));
        float x,y,z,r,rz,w;
        float onset=lane_id<0?8:lane_id>0?12:1;
        float end_time=lane_id<0?32:lane_id>0?36.5f:34;
        if(opening && i<64){
            alpha*=ease(sat((screen-onset-5-q[7])/3))*ease(sat((end_time-5.4f-screen-q[8])/3));
        }
        if(i<64){
            // Rain-bearing parcels move across the lower inflow.
            x=cfg->rain_offset_km+scale*(1.75f*q[2]+1.8f*(u-.5f));
            y=scale*(1.46f*q[3]+.6f*sinf(4*u+q[4]));
            z=.22f;r=.54f+.19f*q[5];rz=.48f;w=.65f;
            if(opening && lane_id==0 && i%3!=0){
                // Leading precipitation sweeps the bench as the cell arrives.
                float advance=ease(sat((screen-13)/10));
                y-=6.65f*advance;
                x-=1.43f*advance;
                r*=1+.4f*advance;
            }
            if(rain){
                float fall=(NZRAIN-slice)/7.f;
                if(fall<=cfg->base_km+.3f)
                    deposit(grid,ox+size*x+(.26f+.08f*q[6])*fall,oy+size*y,slice/7.f-NZRAIN/7.f+.01f,
                            size*r*.71f,1,alpha*.86f,1);
                continue;
            }
        }else if(i<920){
            int band=i%3;
            float a=-1.62f+q[2]*2.55f+(u-.5f)*period*cfg->rotation_rad_s*(1.8f-.34f*band);
            float radius=cfg->shelf_km*(.84f-.091f*band+.085f*q[3]+.04f*sinf(3*a+band));
            z=cfg->band_spacing_km*(.32f+.84f*band+.35f*(u-.5f)+.19f*q[4]+.25f*sinf(2*a+band)+.13f*sinf(5*a-band));
            x=radius*cosf(a)-.64f+cfg->tilt*z;
            y=.86f*radius*sinf(a);
            r=1.04f+.31f*q[5];rz=.55f+.14f*q[6];w=.34f*cfg->bands;
        }else if(i<1330){
            // Three overlapping generations. Each rising head entrains
            // its neighbours as it approaches the main column.
            int lane=i%3;
            float age=(t+200-215*lane)/670;
            float mature=ease(sat(age*1.6f));
            float life=ease(sat(5*age))*ease(sat(4*(1-age)));
            float top=cfg->depth_km*(.26f+.69f*mature);
            z=(1.24f*u-.12f)*top;
            float offset=lane==1?5.3f:-6.5f+lane*.64f;
            float angle=q[2]*3.14f+period*u*cfg->rotation_rad_s;
            float radius=cfg->radius_km*(.43f+.31f*q[3]);
            x=cfg->tilt*z+offset*(1-.72f*mature)+radius*cosf(angle)
                +.6f*sinf(z*.92f+lane);
            y=radius*sinf(angle)-1.6f+.58f*lane;
            r=1.48f+.55f*q[5];rz=r;w=.62f*life*cfg->billows;
        }else if(i<1840){
            // Rising, twisting columns with shorter paths on the inflow side.
            float flank=i%4==0?.5f*(1+q[2]):0;
            z=cfg->depth_km*(1.38f*u-.19f)*(1-.78f*flank);
            float a=3.14f*q[3]+cfg->rotation_rad_s*period*u;
            float radius=cfg->radius_km*(.49f+.39f*q[4]);
            x=cfg->tilt*z+radius*cosf(a)-flank*cfg->shelf_km*1.38f;
            y=radius*sinf(a)+.38f*sinf(z+q[6]);
            r=1.58f+.53f*q[5];rz=r;w=.38f;
        }else if(i<2070){
            z=cfg->depth_km+.28f*q[2]+.22f*sinf(3*u);
            x=cfg->tilt*z+cfg->flare_km+cfg->anvil_km*(q[3]*.81f+.58f*(u-.5f));
            y=2*q[4];r=1.65f+.54f*q[5];rz=.47f;w=.38f;
        }else{
            x=15*q[2]+3*u;y=4*q[3];z=.32f+1.8f*u+.52f*q[4];
            r=1.13f+.45f*q[5];rz=.68f;w=.32f*cfg->billows;
        }
        if(opening && i>=64){
            // Growing condensation front, then staggered parcel loss.
            float birth=onset+.68f*fmaxf(0,z)+1.3f*s[7];
            if(i>=2070)birth+=7;
            float death=end_time-2.4f*(1+s[8])-.17f*fmaxf(0,z);
            if(i>=2070)death=36.4f+s[8];
            alpha*=ease(sat((screen-birth)/2.5f))*ease(sat((death-screen)/3.2f));
            if(alpha==0)continue;
        }
        if(lane_id && i>=2070)continue;
        if(lane_id)alpha*=ease(sat((16.8f-fabsf(ox+size*(x-.5f*z)))*.45f));
        if(lane_id<0)x-=.32f*z;
        if(lane_id>0)x-=.76f*z;
        if(charges){
            // Proxy for a lower positive pocket, negative middle and
            // positive upper layer. Most parcels only transport density.
            if(i>=64 && i<2070 && s[10]>.18f && alpha*w>0){
                float *out=charges+5*i;
                out[0]=ox+size*x; out[1]=oy+size*y; out[2]=size*z;
                float sign=z>cfg->depth_km*.60f?1:z>1.6f?-1:.47f;
                out[3]=sign*alpha*(.6f+.4f*q[11])*sat(w*3);
                out[4]=cycle;
            }
            continue;
        }
        deposit(grid,ox+size*x,oy+size*y,size*z,size*r,size*rz,alpha*w,0);
    }
}
void charged_particles(const float *p,const Storm *cfg,float *charges,float t){
    memset(charges,0,3*2240*5*sizeof(float));
    for(int side=-1;side<=1;side++){
        paths(p,cfg,NULL,t,NZRAIN,side<0?-2:side,1,charges+(side+1)*2240*5);
    }
}
void prepare_field(const float *p,const Storm *cfg,float *grid,float t){
    memset(grid,0,field_size()*sizeof(float));
    paths(p,cfg,grid,t,NZRAIN,0,0,NULL);
    for(int k=0;k<NZRAIN;k++)paths(p,cfg,grid,t-(NZRAIN-k)/.056f,k,0,0,NULL);
}
void prepare_cluster(const float *p,const Storm *cfg,float *grid,float t,int wide){
    int opening=wide==2;
    memset(grid,0,field_size()*sizeof(float));
    for(int side=-1;side<=1;side++){
        int lane=(wide && side<0)?-2:side;
        paths(p,cfg,grid,t,NZRAIN,lane,opening,NULL);
        for(int k=0;k<NZRAIN;k++)paths(p,cfg,grid,t-(NZRAIN-k)/.056f,k,lane,opening,NULL);
    }
}
// Rebuild just the two precipitation slices bracketing ground level
// for skipped frames. Use the same delayed parcel paths as the curtain.
static void ground_slices(const float *p,const Storm *cfg,float *grid,float t){
    int first=(int)(NZRAIN-7*cfg->base_km);
    for(int k=first;k<=first+1;k++){
        memset(grid+k*PLANE,0,PLANE*sizeof(float));
        for(int side=-1;side<=1;side++)
            paths(p,cfg,grid,t-(NZRAIN-k)/.056f,k,side<0?-2:side,1,NULL);
    }
}

static float arrival(const Storm *cfg,const float *grid,float x,float y,float t){
    float mass=sample_field(grid,x-cfg->center_km-.001f*cfg->drift_m_s*t,
                            y-cfg->distance_km,-cfg->base_km,1);
    return cfg->rain*mass/58;
}

// The seed is below the wide crop. Accumulate its world-space catchment
// directly from the same ground slices, independent of camera resolution.
void rain_patch(const float *p,const Storm *cfg,float *grid,float *total,
                float y0,float t){
    ground_slices(p,cfg,grid,t);
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)
        total[(j+1)*3+i+1]+=arrival(cfg,grid,i*.000048f,y0+j*.000048f,t);
}

void rain_contact(const float *p,const Storm *cfg,float *grid,float *water,
                  int w,int h,int top,float t,int rebuild){
    if(rebuild)ground_slices(p,cfg,grid,t);
    for(int j=top;j<h;j++){
        float v=(.72f-(j+.5f)/h)*.91125f;
        float y=.12f+12.88f*expf(-35*fmaxf(0,-v));
        for(int i=0;i<w;i++){
            float x=((i+.5f)/w-.5f)*1.62f*y;
            water[(j-top)*w+i]=arrival(cfg,grid,x,y,t);
        }
    }
}
#endif
static WW_DEVICE float bank(const float *grid,const float *p,const Storm *cfg,float x,float y,float z,float t,int fine){
    if(z<cfg->base_km-.08f||z>ceiling_km(cfg))return 0;
    // The tower persists on the upwind side of the rain core. Swirl
    // around a tilted axis, spread downwind under the upper lid.
    float h=z-cfg->base_km, cx=cfg->center_km+.001f*cfg->drift_m_s*t+cfg->tilt*h;
    float dx=x-cx,dy=y-cfg->distance_km;
    if(cfg->background==0){
        float local=dx+cfg->tilt*h;
        float mass=sample_field(grid,local,dy,fmaxf(0,h),0);
        if(mass<=0)return 0;
        float lift=h-.001f*cfg->rise_m_s*t;
        float curl=noise(p,local*2-.005f*t,dy*2,lift*2);
        float wisps=noise(p,local*6,dy*6,lift*5);
        return cfg->opacity*sat(mass*(1+cfg->texture*(.78f*curl+.42f*wisps))-.072f)
               *sat((h+.06f)*14);
    }
    float turn=cfg->rotation_rad_s*t+.18f*h;
    float c=cosf(turn),s=sinf(turn);
    float ax=c*dx+s*dy,ay=c*dy-s*dx;
    float swirl=noise(p,ax*1.8f,ay*1.8f,z*1.6f-.0016f*cfg->rise_m_s*t);
    float curl=noise(p,ax*4.1f,ay*4.1f,z*3.7f-.00325f*cfg->rise_m_s*t);
    float ripple=cfg->texture*(.28f*swirl+.12f*curl);
    float radius=cfg->radius_km;
    if(cfg->bands>0){
        float phase=6.2831853f*h/cfg->band_spacing_km+atan2f(ay,ax);
        float rolls=sinf(phase)+.23f*sinf(2*phase);
        radius*=1+cfg->bands*.105f*rolls*sat(1-h/cfg->depth_km);
    }
    float scale=cfg->depth_km/2.98f;
    float tower=lobe(dx,dy,h,0,0,1.16f*scale,radius,radius*1.01274f,2.14f*scale)+ripple;
    float top=cfg->depth_km+.21f*ease(sat(t/96));
    float lid=lobe(dx,dy,h,cfg->flare_km,.22f,top,cfg->anvil_km,1.72f,.45f)+.48f*ripple;
    float lip=lobe(dx,dy,h,0,0,.25f,cfg->shelf_km,cfg->shelf_km*.97541f,.41f)+.26f*ripple;
    if(cfg->billows>0){
        // Stagger smaller rising turrets around the core. Roughness
        // increases with height so the lower bands remain readable.
        float growth=cfg->billows;
        float turbulent=noise(p,ax*6,ay*6,h*4-.004f*cfg->rise_m_s*t)
                       +.48f*noise(p,ax*14,ay*14,h*11-.009f*cfg->rise_m_s*t);
        float side=lobe(dx,dy,h,-.91f*radius,.15f,1.68f*scale,
                        radius*.75f,1.13f,1.33f*scale);
        float front=lobe(dx,dy,h,.64f*radius,-.8f,1.61f*scale,
                         radius*.74f,1.18f,1.41f*scale);
        tower=fmaxf(tower,fmaxf(front,side)+ripple-.7f*(1-growth));
        tower+=growth*(.25f*turbulent+.25f*swirl)*sat(h/(2*scale));
        lip+=growth*(.12f*turbulent+.17f*swirl);
        lid+=growth*(.105f*turbulent+.13f*swirl);
    }
    float core=sat(3.4f*fmaxf(lip,fmaxf(tower,lid)))*sat((h+.06f)*14);

    float notch=(x+2.75f-.023f*t+.25f*(z-2))*.94f;
    float gap=ease(sat((z-1.56f)*1.6f+.52f*swirl))*ease(sat(1.08f-.68f*notch*notch+.2f*curl));
    return cfg->opacity*fmaxf(core,cfg->background*density(p,x,y,h+1,t,fine)*(1-gap));
}

static WW_DEVICE float beam(const float *grid,const float *p,const Storm *cfg,float x,float y,float z,float t){
#ifdef MORNING
    float depth=0;
    for(float d=.09f;d<18 && depth<2;d+=.18f)
        depth+=.18f*bank(grid,p,cfg,x+d*cfg->sun_x,y-d,z+d*cfg->sun_z,t,0);
    return expf(-3.65f*depth);
#else
    float depth=0,ds=.075f;
    if(cfg->background==0){
        float skip=fmaxf(0,cfg->distance_km-fmaxf(cfg->shelf_km,cfg->radius_km)-1-y);
        x+=skip*cfg->sun_x;y+=skip;z+=skip*cfg->sun_z;
    }
    for(int k=0;k<10;k++){
        x+=cfg->sun_x*ds;y+=ds;z+=cfg->sun_z*ds;
        if(y>extent(cfg))break;
        depth+=bank(grid,p,cfg,x,y,z,t,0)*ds;
        ds*=1.55f;
    }
    return expf(-3.65f*depth);
#endif
}

#ifdef WW_HDR_SKY
typedef float SkySample;
#else
typedef uint8_t SkySample;
#endif
WW_KERNEL void sunset(const float *grid,const float *p,const Storm *cfg,SkySample *rgb,int w,int start,int stop,float t,int samples,const float *flash){
    WW_PIXEL_LOOP {
        float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)*16/(9*w))*.91125f;
        float d2=(u-cfg->sun_x)*(u-cfg->sun_x)+(v-cfg->sun_z)*(v-cfg->sun_z);
        float glow=1/(1+24*d2), disc=1-ease(sat((sqrtf(d2)-.007f)/.003f));
        float haze=sat(1.1f-v*1.72f);
        float high=noise(p,u*3-t*.008f,v*6,t*.004f);
        float R=98+148*haze+high*10,G=151+45*haze+high*10,B=203-70*haze+high*8;
        // Approximate forward scattering from the actual view/sun angle.
        float mu=(1+u*cfg->sun_x+v*cfg->sun_z)/
            sqrtf((1+u*u+v*v)*(1+cfg->sun_x*cfg->sun_x+cfg->sun_z*cfg->sun_z));
#ifdef MORNING
        mu=(-1+u*cfg->sun_x+v*cfg->sun_z)/sqrtf((1+u*u+v*v)*(1+cfg->sun_x*cfg->sun_x+cfg->sun_z*cfg->sun_z));
        glow=disc=0;
        R=67+93*haze;G=110+77*haze;B=155+63*haze;
#endif
        float phase=1/(1+34*(1-sat(mu)));
        float tr=1,r=0,g=0,b=0;
        float near=cfg->background==0?fmaxf(.1f,2*cfg->distance_km-extent(cfg)):2.2f;
        float step=(extent(cfg)-near)/samples;
        float jitter=p[(j*8191+i)&2097151]*.45f+.5f;
        for(float y=fmaxf(near,(cfg->base_km-.08f)/v)+step*jitter;y<extent(cfg)&&tr>.004f;y+=step){
            float x=y*u,z=v*y;
            if(z>ceiling_km(cfg))break;
            float d=bank(grid,p,cfg,x,y,z,t,1);
            if(d<=0)continue;
            float alpha=tr*(1-expf(-d*step*5.4f));
            float sun=beam(grid,p,cfg,x,y,z,t);
            if(cfg->background==0){
                // Probe sky visibility above and towards the sunlit flank.
                float cover=0;
                for(int k=0;k<3;k++){
                    float ds=.18f*(1<<k);
                    cover+=ds*(bank(grid,p,cfg,x,y-.24f*ds,z+ds,t,0)
                        +bank(grid,p,cfg,x-.86f*ds,y-.38f*ds,z+.46f*ds,t,0));
                }
                float sky=expf(-1.38f*cover)*sat(.42f+(z-cfg->base_km)*.45f);
                float rim=cfg->sun_strength*(sun*(76+405*phase)+
                    sqrtf(sun)*(29+89*phase));
                // Two quadrature directions for a second scattering event.
                // Incoming sunlight scatters at a neighbour, then travels
                // through the intervening cloud to this view sample.
                float bounce=0;
                for(int k=0;k<2;k++){
                    float sx=x+(k?.38f:-.58f),sy=y+.19f,sz=z+(k?.51f:.25f);
                    float neighbour=bank(grid,p,cfg,sx,sy,sz,t,0);
                    if(neighbour>.01f){
                        float mid=bank(grid,p,cfg,(x+sx)*.5f,(y+sy)*.5f,(z+sz)*.5f,t,0);
                        bounce+=beam(grid,p,cfg,sx,sy,sz,t)*expf(-2.4f*mid)*(1-expf(-3*neighbour));
                    }
                }
                rim+=cfg->sun_strength*(124+165*phase)*bounce;
                float air=1-expf(-.014f*y);
                r+=alpha*blend(30+80*sky+rim,R,.75f*air);
                g+=alpha*blend(32+86*sky+.76f*rim,G,.75f*air);
                b+=alpha*blend(41+100*sky+.50f*rim,B,.75f*air);
            }else{
                float edge=cfg->sun_strength*sun*(100+315*glow);
                float ambient=22+34*sat((z-1)*.56f)+2*y+
                    9*noise(p,3*(x-.024f*t),3*(y+.009f*t),z);
                r+=alpha*(ambient+edge+glow*39);
                g+=alpha*(ambient+edge*.77f+glow*24+5);
                b+=alpha*(ambient+edge*.53f+glow*8+17);
            }
            if(flash && flash[3]<0){
                // Lighting samples travel along the hidden channel. Integrate
                // cloud extinction both towards it and back to the lens.
                float sum=0;
                for(int n=0;n<8;n++){
                    const float *node=flash+4+4*n;
                    if(node[3]<=0)continue;
                    float dx=node[0]-x,dy=node[1]-y,dz=node[2]-z;
                    float d2=dx*dx+dy*dy+dz*dz;
                    if(d2>36)continue;
                    float depth=0;
                    for(int k=0;k<4;k++){
                        float u=(k+.5f)*.25f;
                        depth+=bank(grid,p,cfg,x+u*dx,y+u*dy,z+u*dz,t,0);
                    }
                    sum+=node[3]*expf(-.15f*sqrtf(d2)*depth)/(1+.68f*d2);
                }
                float light=alpha*(-flash[3])*sum*165;
                r+=.72f*light;g+=.79f*light;b+=light;
            }else if(flash){
                float dx=x-flash[0],dy=y-flash[1],dz=z-flash[2];
                // Embedded discharges spread laterally through the bank.
                float scatter=alpha*flash[3]*(flash[2]>cfg->base_km+.3f
                    ?185/(1+.18f*dx*dx+.42f*dy*dy+.88f*dz*dz)
                    :310/(1+.76f*(dx*dx+dy*dy+dz*dz)));
                r+=.72f*scatter;g+=.79f*scatter;b+=scatter;
            }
            tr-=alpha;
        }
        float direct=cfg->sun_strength*tr*(62*glow+70*glow*glow*glow+1200*disc);
        r+=tr*R+direct;g+=tr*G+direct*.91f;b+=tr*B+direct*.69f;
        int idx=3*(j*w+i);
#ifdef WW_HDR_SKY
        rgb[idx]=r; rgb[idx+1]=g; rgb[idx+2]=b;
#else
        rgb[idx]=255*sat(r/255);
        rgb[idx+1]=255*sat(g/255);
        rgb[idx+2]=255*sat(b/255);
#endif
    }
}

// Approximate the bench and distant ridge in the painted landscape.
// The fractional silhouette masks only samples beyond the terrain.
static WW_DEVICE inline float visible(float y,float ground,float land){
    return 1-land*ease(sat(.5f+(y-ground)*1.6f));
}

// Integrate light scattered by suspended droplets in the cloud envelope
// and precipitation zone. Stop at the opaque core or the landscape.
static WW_DEVICE float mist_light(const float *grid,const float *p,const Storm *cfg,
                        float u,float v,float ground,float land,float t){
    float total=0,tr=1,center=cfg->center_km+.001f*cfg->drift_m_s*t;
    float ds=.30f;
    for(float y=fmaxf(.1f,cfg->distance_km-cfg->shelf_km-12);y<extent(cfg)&&tr>.015f;y+=ds){
        float vis=visible(y,ground,land);
        if(vis<=0)break;
        float x=u*y,z=v*y,dy=y-cfg->distance_km;
        float h=z-cfg->base_km,dx=x-center;
        float cloud=bank(grid,p,cfg,x,y,z,t,0);
        tr*=expf(-5.4f*ds*cloud);
        float lateral=(dx-cfg->tilt*fmaxf(0,h))/cfg->shelf_km;
        float envelope=sat(1-.46f*lateral*lateral-.005f*dy*dy-.095f*h*h);
        float wet=dx-cfg->rain_offset_km;
        float spray=sat(1-.047f*wet*wet-.035f*dy*dy-.26f*z*z);
        float fringe=expf(-.24f*(dy+5)*(dy+5));
        float mist=((.24f+3.6f*fringe)*envelope*envelope+.55f*cfg->rain*spray)*ease(sat((z+.14f)*5));
        // Shot-specific low aerosol layer ahead of the advancing rain.
        // Concentrate scatter below the base so gaps cast long shadows.
        float front=expf(-.38f*(dy+6.8f)*(dy+6.8f));
        float dust=front*sat(1-.006f*dx*dx)*ease(sat(1.5f-z*.64f))
                    *ease(sat((z+.16f)*5));
        mist=cfg->mist_density*mist+4.8f*cfg->dust_density*dust;
        if(mist<.001f)continue;
        mist*=1+.24f*noise(p,dx*.64f,dy*.54f,z*.8f+.002f*t);
        float optical=0;
        for(float d=.14f;y+d<extent(cfg)&&optical<1.8f;d+=.32f)
            optical+=.32f*bank(grid,p,cfg,x+cfg->sun_x*d,y+d,z+cfg->sun_z*d,t,0);
        total+=vis*tr*mist*ds*expf(-5.6f*optical);
        tr*=expf(-.07f*cfg->haze*mist*ds);
    }
    return total;
}
// Project column shadows over the distant bench and sample a sloping
// curtain of rain in front of the hills. Fixed world samples, no frame RNG.
WW_KERNEL void illuminate(const float *grid,const float *p,const Storm *cfg,uint8_t *rgb,uint8_t *shafts,const uint8_t *coverage,int w,int start,int stop,float t){
    WW_PIXEL_LOOP {
        float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)*16/(9*w))*.91125f;
        float range=cfg->distance_km-0.72f*cfg->shelf_km;
        range=fmaxf(.2f,range);
        float x=u*range,z=v*range;
        float h=sat((.08f-v)*5);
        float ground=2.8f-2.5f*h;
        float land=coverage[j*w+i]/255.f;
        float shadow;
        if(cfg->background==0){
            // Approximate depth of the painted foothills. Integrate the
            // solar ray in short segments so thin passing gaps stay legible.
            ground=.12f+12.88f*expf(-35*fmaxf(0,-v));
            float depth=0;
            float begin=fmaxf(ground,cfg->distance_km-cfg->shelf_km-1);
            for(float y=begin+.12f;y<extent(cfg)&&depth<2;y+=.24f){
                float d=y-ground;
                depth+=.24f*bank(grid,p,cfg,u*ground+d*cfg->sun_x,y,d*cfg->sun_z,t,0);
            }
            shadow=expf(-3.65f*depth);
        }else shadow=beam(grid,p,cfg,u*ground,ground,0,t);
        float m=x-.001f*cfg->drift_m_s*t+.22f*z;
        float rain,lit;
        if(cfg->background==0){
            // Integrate wind-sheared precipitation along the line of sight.
            // Average illumination over the shaft rather than tracing a hard
            // shadow from a single depth through every visible drop.
            float tau=0,litMass=0;
            for(int k=0;k<36;k++){
                float dy=-8.9f+.36f*k;
                float depth=cfg->distance_km+dy;
                if(depth<=0)continue;
                float altitude=fmaxf(0,v*depth);
                float fall=cfg->base_km-altitude;
                if(fall<-.08f)continue;
                float local=u*depth-cfg->center_km-.001f*cfg->drift_m_s*t;
                float mass=sample_field(grid,local,dy,-fmaxf(.15f,fall),1);
                float streak=noise(p,(local-.26f*fall)*9,dy,fall-.008f*t);
                float parcel=visible(depth,ground,land)*mass*sat(depth*.45f)*(1+.65f*streak)*ease(sat((fall+.08f)*4));
                tau+=parcel;
#ifdef MORNING
                if(parcel>0)litMass+=parcel*beam(grid,p,cfg,u*depth,depth,altitude,t);
#endif
            }
            rain=1-expf(-cfg->rain*tau*.38f);
            lit=.08f+.48f*cfg->sun_strength*expf(-6*(u-cfg->sun_x)*(u-cfg->sun_x))
                *sat(1-v*3);
#ifdef MORNING
            lit=.08f+.55f*cfg->sun_strength*litMass/fmaxf(tau,1e-6f);
#endif
        }else{
            float streak=noise(p,m*11,z*.8f+t*.024f,m*.6f);
            float rag=noise(p,m*2.4f,t*.036f+z*.55f,z*.44f);
            float source=0;
            for(int k=0;k<6;k++){
                float y=range-.4f+.43f*k;
                source+=bank(grid,p,cfg,u*y-.16f*(1-z),y,cfg->base_km+.16f,t,0);
            }
            float under=ease(sat((cfg->base_km+.07f-z)*4.1f));
            float veil=expf(-.76f*(m-(cfg->center_km+cfg->rain_offset_km))*(m-(cfg->center_km+cfg->rain_offset_km)));
            rain=cfg->rain*under*ease(sat((z+.38f)*1.8f))*veil*
                sat(source*.47f)*sat(.70f+.16f*streak+.21f*rag);
            lit=beam(grid,p,cfg,x,range,fmaxf(z,.1f),t);
            lit=sat(lit+.31f*expf(-1.6f*m*m))*sat(.94f-.62f*z);
        }
        // Integrate sun visibility through foreground haze along each ray.
        float rays=0;
        if(cfg->background==0)rays=mist_light(grid,p,cfg,u,v,ground,land,t);
        else for(int k=0;k<10;k++){
            float y=.24f+.36f*k;
            rays+=beam(grid,p,cfg,u*y,y,v*y,t);
        }
        float glow=1/(1+9*((u-cfg->sun_x)*(u-cfg->sun_x)+(v-cfg->sun_z)*(v-cfg->sun_z)));
        float shaft=cfg->background==0?255*(1-expf(-rays*sqrtf(glow)*.62f*cfg->haze*cfg->sun_strength))
            :rays*glow*9*ease(sat((v+.06f)*5))*cfg->haze*cfg->sun_strength;
        int idx=3*(j*w+i);
#ifdef MORNING
        shaft=0;
        shadow=beam(grid,p,cfg,u*ground,ground,0,t);
#endif
        shafts[j*w+i]=fminf(255,shaft);
        rgb[idx]=255*sat(cfg->background==0?shadow:(.58f+.75f*shadow)/2);
        rgb[idx+1]=255*sat(rain);
        rgb[idx+2]=255*sat(lit);
    }
}
