// CPU study only. Coordinates in millimetres, linear RGB accumulated before display.
#include <math.h>
#include <stdint.h>
typedef struct {float r,g,b;} RGB;
static RGB mul(RGB a,float f){return (RGB){a.r*f,a.g*f,a.b*f};}
static RGB add(RGB a,RGB b){return (RGB){a.r+b.r,a.g+b.g,a.b+b.b};}
static float sat(float x){return fminf(1,fmaxf(0,x));}
static float sq(float x){return x*x;}
static float repeat(float x,float pitch){return x-pitch*floorf(x/pitch+.5f);}
static RGB shade(float x,float y,float z,float dx,float dz,float h,float blade){
    // +Y is forward. A graduation plate behind the falling copper sphere.
    float d=9-y, u=x+dx*d, v=z+dz*d;
    float light=.32f+.72f*sat(.6f-.021f*u+.006f*v);
    RGB col=mul((RGB){.019,.072,.080},light);
    float grid=fabsf(repeat(v,5));
    if(grid<.024f || fabsf(repeat(u,5))<.024f)col=mul((RGB){.07,.16,.16},light);
    float r=hypotf(u,v-40.65f);
    if(fabsf(r-2.6f)<.045f || fabsf(r-3.1f)<.015f)col=(RGB){.78,.41,.12};
    if(sq(repeat(u-4,10))+sq(repeat(v-2,10))<.09f)col=(RGB){3.2,1.6,.39};
    if (dz<0 && z+dz*d<0){
        d=-z/dz; float a=x+d*dx,b=y+d;
        float ao=1-.85f*expf(-2*(a*a+b*b)/(1+h*h));
        col=mul((RGB){.15,.24,.23},ao*(.7f+.3f*sat(.5f-.06f*a)));
    }
    // Satin measuring strip with millimetre divisions at the subject depth.
    float t=-y, a=x+t*dx,b=z+t*dz;
    if(t<d && a>-6.5f && a<-4.1f){
        col=(RGB){.04,.13,.13};
        if(a<-6.25f || a> -4.19f)col=(RGB){.7,.4,.12};
        if(fabsf(repeat(b,1))<.045f && (a>-4.9f || fabsf(repeat(b,5))<.05f))
            col=(RGB){1,.79,.46};
    }
    float q=1+dx*dx+dz*dz;
    float mid=-(x*dx+y+(z-h)*dz)/q;
    float disc=(.65f*.65f-sq(x+mid*dx)-sq(y+mid)-sq(z-h+mid*dz))/q;
    if(disc>0 && mid-sqrtf(disc)<d){
        t=mid-sqrtf(disc);
        float nx=(x+t*dx)/.65f,ny=(y+t)/.65f,nz=(z-h+t*dz)/.65f;
        float diffuse=sat(-.52f*nx-.48f*ny+.70f*nz);
        float gloss=powf(sat(-.30f*nx-.86f*ny+.41f*nz),55);
        float rim=powf(sat(1+ny),3);
        col=add(mul((RGB){1.2,.29,.057},.15f+.98f*diffuse),
                add(mul((RGB){2,1.6,1.1},gloss),mul((RGB){.98,.60,.16},rim)));
    }
    // Foreground striped blade crosses in parallax during the focus pull.
    t=-7-y; a=x+t*dx; b=z+t*dz;
    if(t<d && b>30 && fabsf(a-blade+.12f*(b-40))<.41f)
        col=fabsf(repeat(b, .55f))<.09f?(RGB){1.5,.82,.25}:(RGB){.18,.34,.31};
    return col;
}
static uint8_t encode(float x){return (uint8_t)(255*sqrtf(x/(.78f+x))+.5f);}
void frame(int w,int h,int n,const float *samples,uint8_t *out){
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
        RGB c={0};
        // Rotate the aperture pattern per pixel to avoid repeating lens ghosts.
        uint32_t hash=(uint32_t)(j*w+i)*2654435761u;
        hash=(hash^(hash>>16))*2246822519u;
        float rot=(hash>>8)*3.7450703e-7f;
        float co=cosf(rot),si=sinf(rot);
        for(int k=0;k<n;k++){
            const float *p=samples+11*k;
            float ax=co*p[4]-si*p[5], az=si*p[4]+co*p[5];
            float dx=(i+p[7]-.5f*w)*p[3]-ax/p[6];
            float dz=(.5f*h-j-p[8])*p[3]-az/p[6];
            c=add(c,shade(p[0]+ax,p[1],p[2]+az,dx,dz,p[9],p[10]));
        }
        *out++=encode(c.r/n); *out++=encode(c.g/n); *out++=encode(c.b/n);
    }
}
