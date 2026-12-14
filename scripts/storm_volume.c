// LIVE-08. Kilometres, seconds. Camera looks along +Y, Z is altitude.
#include <math.h>
#include <stdint.h>
static inline float blend(float a,float b,float t){return a+(b-a)*t;}
static inline float sat(float x){return fminf(1,fmaxf(x,0));}
static inline float ease(float x){return x*x*(3-2*x);}
static inline float noise(const float *p,float x,float y,float z){
    x+=2048; y+=2048; z+=2048;
    int i=(int)x,j=(int)y,k=(int)z;
    float u=ease(x-i),v=ease(y-j),w=ease(z-k);
    int a=i&127,b=(i+1)&127,c=(j&127)<<7,d=((j+1)&127)<<7;
    const float *s=p+((k&127)<<14),*t=p+(((k+1)&127)<<14);
    return blend(blend(blend(s[c+a],s[c+b],u),blend(s[d+a],s[d+b],u),v),
                 blend(blend(t[c+a],t[c+b],u),blend(t[d+a],t[d+b],u),v),w);
}
static inline float lobe(float x,float y,float z,float a,float b,float c,
                         float rx,float ry,float rz){
    x=(x-a)/rx;y=(y-b)/ry;z=(z-c)/rz;
    return (1-x*x-y*y-z*z)*fminf(rx,rz);
}
static inline float density(const float *p,float x,float y,float z,float t,int fine){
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
static inline float light(const float *p,float x,float y,float z,float t){
    float depth=0,ds=.085f;
    for(int i=0;i<7;i++){
        x-=ds*.79f;y+=ds*.18f;z+=ds*.59f;
        depth+=density(p,x,y,z,t,0)*ds;
        ds*=1.52f;
    }
    return expf(-3.9f*depth);
}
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

// Projected direction of the setting sun. The observer looks into the light.
typedef struct {
    float base_km,depth_km,radius_km,center_km,distance_km;
    float drift_m_s,rise_m_s,tilt,rotation_rad_s,shelf_km;
    float anvil_km,flare_km,texture,bands,band_spacing_km;
    float background,opacity,rain,rain_offset_km,sun_x,sun_z,haze,billows,sun_strength;
} Storm;
static inline float extent(const Storm *cfg){
    return fmaxf(10.2f,cfg->distance_km+fmaxf(cfg->shelf_km,cfg->radius_km)+1);
}
static inline float ceiling_km(const Storm *cfg){
    return fmaxf(5.7f,cfg->base_km+cfg->depth_km*1.13f+1);
}
static float bank(const float *p,const Storm *cfg,float x,float y,float z,float t,int fine){
    if(z<cfg->base_km-.08f||z>ceiling_km(cfg))return 0;
    // The tower persists on the upwind side of the rain core. Swirl
    // around a tilted axis, spread downwind under the upper lid.
    float h=z-cfg->base_km, cx=cfg->center_km+.001f*cfg->drift_m_s*t+cfg->tilt*h;
    float dx=x-cx,dy=y-cfg->distance_km;
    if(cfg->background==0 && fabsf(dy)>fmaxf(cfg->shelf_km,cfg->radius_km)+1)return 0;
    float turn=cfg->rotation_rad_s*t+.18f*h;
    // Faster rotation near the updraft, with outflow sheared downwind.
    float height=sat(h/cfg->depth_km);
    if(cfg->background==0){
        float r2=(dx*dx+dy*dy)/(cfg->radius_km*cfg->radius_km);
        turn=cfg->rotation_rad_s*t*(1-.79f*height)/(1+.85f*r2)+.07f*h;
    }
    if(cfg->background==0){
        float eddy=noise(p,dx*.38f,dy*.4f,h*.72f-.003f*t);
        turn+=cfg->rotation_rad_s*155*eddy;
    }
    float c=cosf(turn),s=sinf(turn);
    float local=dx+(cfg->background==0?.78f*cfg->tilt*h:0);
    float ax=c*local+s*dy,ay=c*dy-s*local;
    float swirl=noise(p,ax*1.8f,ay*1.8f,z*1.6f-.0016f*cfg->rise_m_s*t);
    float curl=noise(p,ax*4.1f,ay*4.1f,z*3.7f-.00325f*cfg->rise_m_s*t);
    float ripple=cfg->texture*(.28f*swirl+.12f*curl);
    float radius=cfg->radius_km;
    if(cfg->bands>0 && cfg->background!=0){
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
    if(cfg->background==0 && cfg->billows>0){
        float lift=.001f*cfg->rise_m_s*t;
        float plume=noise(p,ax*.64f,ay*.7f,(h-lift)*.58f);
        float shear=local-(.003f+.006f*height)*t;
        float wisps=noise(p,shear*1.16f,dy*1.32f+.002f*t,h*2.1f-.44f*lift);
        float detail=cfg->billows*(.68f*plume+.34f*wisps+.19f*curl);
        tower+=detail;
        lip+=.37f*detail;
        lid+=.33f*detail;
        if(cfg->bands>0){
            // Leaning convection and a train of progressively lower turrets
            // on the inflow side. Their tops pulse out of phase.
            float pulse=noise(p,dx*.36f,dy*.28f,t*.005f);
            float flank=lobe(dx,dy,h,-1.35f*radius,.35f,scale,
                             1.05f*radius,2.2f,scale*(1.15f+.28f*pulse));
            float tail=lobe(dx,dy,h,-2.08f*radius,.1f,.52f*scale,
                            .86f*radius,1.6f,scale*(.76f-.23f*pulse));
            tower=fmaxf(tower,fmaxf(flank,tail)+detail+ripple);
            // Overlapping shallow shelves wrap partway around the updraft.
            // Different widths, slopes and advection rates break symmetry.
            float bh=h/cfg->band_spacing_km;
            float warp=.17f*plume+.085f*wisps+.08f*pulse;
            float drift=noise(p,ax*.46f+.0014f*t,ay*.44f,.004f*t);
            float curlback=noise(p,ax*.38f+9,ay*.51f-.0026f*t,.003f*t);
            float a=lobe(dx,dy,bh+warp+.056f*dx,-.64f,-.75f+.76f*drift,.42f,
                         cfg->shelf_km,4.46f,.55f);
            float b=lobe(dx,dy,bh+warp-.042f*dx+.14f*pulse,-1.32f,-1+1.24f*curlback,1.19f,
                         cfg->shelf_km*.85f,3.95f,.49f);
            float capping=lobe(dx,dy,bh+warp+.08f*ax,.45f,-.92f-1.12f*drift,2.13f,
                               cfg->shelf_km*.78f,3.37f,.66f);
            float rolls=fmaxf(a,fmaxf(b,capping))+.115f*detail+.055f*swirl;
            float strength=sat(cfg->bands)*ease(sat((3.4f-bh)*1.5f));
            tower-=strength*(.56f+.58f*drift);
            lip=blend(lip,rolls,strength);
        }
        // Shallow patches advect across the inflow and evaporate independently.
        float layer=h-.82f-.42f*plume-1.4f*sat(2-fabsf(dx)/radius);
        float patches=noise(p,shear*.39f,dy*.53f+.003f*t,h*.58f+.001f*t);
        float fringe=patches+.48f*wisps+.22f*swirl+.1f*curl-.52f
                    -.16f*layer*layer-.21f*fmaxf(0,fabsf(dy)-4);
        lip=fmaxf(lip,fringe*.48f*cfg->billows);
    }
    float core=sat(3.4f*fmaxf(lip,fmaxf(tower,lid)))*sat((h+.06f)*14);
    if(cfg->background==0)return cfg->opacity*core;
    float notch=(x+2.75f-.023f*t+.25f*(z-2))*.94f;
    float gap=ease(sat((z-1.56f)*1.6f+.52f*swirl))*ease(sat(1.08f-.68f*notch*notch+.2f*curl));
    return cfg->opacity*fmaxf(core,cfg->background*density(p,x,y,h+1,t,fine)*(1-gap));
}

static float beam(const float *p,const Storm *cfg,float x,float y,float z,float t){
    float depth=0,ds=.075f;
    if(cfg->background==0){
        float skip=fmaxf(0,cfg->distance_km-fmaxf(cfg->shelf_km,cfg->radius_km)-1-y);
        x+=skip*cfg->sun_x;y+=skip;z+=skip*cfg->sun_z;
    }
    for(int k=0;k<10;k++){
        x+=cfg->sun_x*ds;y+=ds;z+=cfg->sun_z*ds;
        if(y>extent(cfg))break;
        depth+=bank(p,cfg,x,y,z,t,0)*ds;
        ds*=1.55f;
    }
    return expf(-3.65f*depth);
}

void sunset(const float *p,const Storm *cfg,uint8_t *rgb,int w,int start,int stop,float t,int samples){
    for(int j=start;j<stop;j++)for(int i=0;i<w;i++){
        float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)*16/(9*w))*.91125f;
        float d2=(u-cfg->sun_x)*(u-cfg->sun_x)+(v-cfg->sun_z)*(v-cfg->sun_z);
        float glow=1/(1+24*d2), disc=1-ease(sat((sqrtf(d2)-.007f)/.003f));
        float haze=sat(1.1f-v*1.72f);
        float high=noise(p,u*3-t*.008f,v*6,t*.004f);
        float R=44+194*haze+high*19,G=60+109*haze+high*17,B=87+26*haze+high*12;
        float tr=1,r=0,g=0,b=0;
        float near=cfg->background==0?fmaxf(.1f,2*cfg->distance_km-extent(cfg)):2.2f;
        float step=(extent(cfg)-near)/samples;
        float jitter=p[(j*8191+i)&2097151]*.45f+.5f;
        for(float y=fmaxf(near,(cfg->base_km-.08f)/v)+step*jitter;y<extent(cfg)&&tr>.004f;y+=step){
            float x=y*u,z=v*y;
            if(z>ceiling_km(cfg))break;
            float d=bank(p,cfg,x,y,z,t,1);
            if(d<=0)continue;
            float alpha=tr*(1-expf(-d*step*5.4f));
            float sun=beam(p,cfg,x,y,z,t);
            float edge=cfg->sun_strength*sun*(100+315*glow);
            float ambient=22+34*sat((z-1)*.56f)+2*y+
                9*noise(p,3*(x-.024f*t),3*(y+.009f*t),z);
            if(cfg->background==0 && cfg->bands>0){
                float above=bank(p,cfg,x-.12f,y-.24f,z+.34f,t,0);
                ambient+=sat(cfg->bands)*(19-34*above);
            }
            r+=alpha*(ambient+edge+glow*39);
            g+=alpha*(ambient+edge*.77f+glow*24+5);
            b+=alpha*(ambient+edge*.53f+glow*8+17);
            tr-=alpha;
        }
        float direct=cfg->sun_strength*tr*(200*glow+125*glow*glow+1200*disc);
        r+=tr*R+direct;g+=tr*G+direct*.76f;b+=tr*B+direct*.49f;
        int idx=3*(j*w+i);
        rgb[idx]=255*sat(r/255);
        rgb[idx+1]=255*sat(g/255);
        rgb[idx+2]=255*sat(b/255);
    }
}

// Project column shadows over the distant bench and sample a sloping
// curtain of rain in front of the hills. Fixed world samples, no frame RNG.
void illuminate(const float *p,const Storm *cfg,uint8_t *rgb,uint8_t *shafts,int w,int start,int stop,float t){
    for(int j=start;j<stop;j++)for(int i=0;i<w;i++){
        float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)*16/(9*w))*.91125f;
        float range=cfg->distance_km-0.72f*cfg->shelf_km;
        range=fmaxf(.2f,range);
        float x=u*range,z=v*range;
        float h=sat((.08f-v)*5);
        float shadow=beam(p,cfg,u*(2.8f-2.5f*h),2.8f-2.5f*h,0,t);
        float m=x-.001f*cfg->drift_m_s*t+.22f*z;
        float rain,lit;
        if(cfg->background==0){
            // Integrate wind-sheared precipitation along the line of sight.
            // Average illumination over the shaft rather than tracing a hard
            // shadow from a single depth through every visible drop.
            float tau=0;
            for(int k=0;k<16;k++){
                float dy=cfg->radius_km*((k+.5f)/8-1);
                float depth=cfg->distance_km+dy;
                float altitude=v*depth;
                float fall=cfg->base_km-altitude;
                if(fall<-.08f)continue;
                float axis=u*depth-cfg->center_km-.001f*cfg->drift_m_s*t
                           -cfg->rain_offset_km-.18f*fall;
                float q=axis+.28f*dy-.001f*t;
                float broad=noise(p,q*.86f,dy*.78f+.003f*t,altitude*.58f+t*.005f);
                float fine=noise(p,q*5.2f,dy*2.2f,altitude*1.3f+t*.012f);
                float weight=expf(-.38f*axis*axis-.46f*dy*dy);
                tau+=weight*(1+.68f*broad+.23f*fine)*ease(sat((fall+.08f)*4));
            }
            // Coherent shafts share the drift of the rain core. Vary
            // their slant and let finer detail travel down each streak.
            float fall=cfg->base_km-v*cfg->distance_km;
            float cross=u*cfg->distance_km-cfg->center_km-.001f*cfg->drift_m_s*t
                       -cfg->rain_offset_km;
            float slant=cross-fall*(.26f+.09f*noise(p,cross,.002f*t,2));
            float shaft=noise(p,slant*2.6f,.006f*t,fall*.43f-.003f*t);
            float streak=noise(p,slant*9,.008f*t,fall*.85f-.006f*t);
            float modulation=fmaxf(.09f,1+1.2f*shaft+.44f*streak);
            rain=1-expf(-cfg->rain*tau*.165f*modulation);
            lit=.08f+.48f*cfg->sun_strength*expf(-6*(u-cfg->sun_x)*(u-cfg->sun_x))
                *sat(1-v*3);
        }else{
            float streak=noise(p,m*11,z*.8f+t*.024f,m*.6f);
            float rag=noise(p,m*2.4f,t*.036f+z*.55f,z*.44f);
            float source=0;
            for(int k=0;k<6;k++){
                float y=range-.4f+.43f*k;
                source+=bank(p,cfg,u*y-.16f*(1-z),y,cfg->base_km+.16f,t,0);
            }
            float under=ease(sat((cfg->base_km+.07f-z)*4.1f));
            float veil=expf(-.76f*(m-(cfg->center_km+cfg->rain_offset_km))*(m-(cfg->center_km+cfg->rain_offset_km)));
            rain=cfg->rain*under*ease(sat((z+.38f)*1.8f))*veil*
                sat(source*.47f)*sat(.70f+.16f*streak+.21f*rag);
            lit=beam(p,cfg,x,range,fmaxf(z,.1f),t);
            lit=sat(lit+.31f*expf(-1.6f*m*m))*sat(.94f-.62f*z);
        }
        // Integrate sun visibility through foreground haze along each ray.
        float rays=0;
        for(int k=0;k<10;k++){
            float y=.24f+.36f*k;
            rays+=beam(p,cfg,u*y,y,v*y,t);
        }
        float glow=1/(1+9*((u-cfg->sun_x)*(u-cfg->sun_x)+(v-cfg->sun_z)*(v-cfg->sun_z)));
        float shaft=rays*glow*9*ease(sat((v+.06f)*5));
        int idx=3*(j*w+i);
        shafts[j*w+i]=fminf(255,shaft*cfg->haze*cfg->sun_strength);
        rgb[idx]=255*sat((.58f+.75f*shadow)/2);
        rgb[idx+1]=255*sat(rain);
        rgb[idx+2]=255*sat(lit);
    }
}
