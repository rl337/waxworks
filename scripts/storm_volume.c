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
