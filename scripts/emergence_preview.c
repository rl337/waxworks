// Orthographic Z-buffer for the cutaway. Inputs are the ray packet's XYZ triples.
#include <math.h>
#include <stdint.h>
static float sat(float x){return fmaxf(0,fminf(1,x));}
void preview(int w,int h,int n,const float *xyz,const float *rgb,float *depth,uint8_t *out){
    float scale=w/.008f;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int k=y*w+x;
        float u=(float)x/w-.3f,v=(float)y/h;
        float l=sat(.92f-u*u-.83f*v);
        depth[k]=1;
        out[k*3]=14+27*l;out[k*3+1]=28+48*l;out[k*3+2]=31+42*l;
        if(y>h*.77f){out[k*3]=42;out[k*3+1]=26;out[k*3+2]=21;}
    }
    for(int i=0;i<n;i++,xyz+=9,rgb+=3){
        float x[3],y[3];
        for(int j=0;j<3;j++){
            x[j]=w*.5f+scale*xyz[j*3];
            y[j]=h*.77f-scale*xyz[j*3+2];
        }
        float a=x[1]-x[0],b=x[2]-x[0],c=y[1]-y[0],d=y[2]-y[0];
        float det=a*d-b*c;
        if(fabsf(det)<.000001f)continue;
        float e=(xyz[4]-xyz[1])*scale,f=(xyz[7]-xyz[1])*scale;
        float nx=c*f-e*d,ny=det,nz=a*f-b*e;
        float inv=(ny>0?-1:1)/sqrtf(nx*nx+ny*ny+nz*nz);
        nx*=inv;ny*=inv;nz*=inv;
        float light=.13f+1.23f*sat(-.52f*nx-.47f*ny+.71f*nz)+.12f*sat(nz);
        float highlight=powf(sat(-.31f*nx-.84f*ny+.44f*nz),24)*.15f;
        int l=fmaxf(0,fminf(x[0],fminf(x[1],x[2])));
        int r=fminf(w-1,fmaxf(x[0],fmaxf(x[1],x[2])));
        int top=fmaxf(0,fminf(y[0],fminf(y[1],y[2])));
        int bot=fminf(h-1,fmaxf(y[0],fmaxf(y[1],y[2])));
        for(int j=top;j<=bot;j++)for(int k=l;k<=r;k++){
            float p=k+.5f-x[0],q=j+.5f-y[0];
            float u=(p*d-b*q)/det,v=(q*a-c*p)/det;
            if(u<0||v<0||u+v>1)continue;
            float z=xyz[1]+(u*e+v*f)/scale;
            int idx=j*w+k;
            if(z>=depth[idx])continue;
            depth[idx]=z;
            float ao=.56f+.44f*sat(-z*4500);
            for(int m=0;m<3;m++)
                out[3*idx+m]=255*sqrtf(sat(ao*(light*rgb[m]+highlight)));
        }
    }
}
