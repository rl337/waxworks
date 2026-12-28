// Reuse the noise lattice and terrain coverage across the batch. Keep CUDA setup outside the kernel timer.
#include <cuda_runtime.h>
#ifdef WW_HDR_SKY
#include <cuda_fp16.h>
#endif
#include <cstdio>
#include <unistd.h>
#include <cstdlib>
#include "storm_volume.c"
#ifdef MIST
#include "storm_air.cuh"
#endif

#ifdef MORNING
__global__ void rainbow(const float *grid,const float *p,const Storm *cfg,uint8_t *out,
                       const float *table,const uint8_t *mask,float t,int w,int h){
    int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y;
    if(i>=w||j>=h)return;
    float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)/h)*.91125f;
    float cosine=(1-u*cfg->sun_x-v*cfg->sun_z)/
        sqrtf((1+u*u+v*v)*(1+cfg->sun_x*cfg->sun_x+cfg->sun_z*cfg->sun_z));
    int bin=(int)(acosf(sat(cosine))*2291.83118f);
    float tr=1,light=0;
    if(bin<1800 && cfg->sun_z>0){
        float ground=.12f+12.88f*expf(-35*fmaxf(0,-v));
        float land=mask[(j/4)*(w/4)+i/4]/255.f;
        for(float y=.05f;y<cfg->distance_km+9 && tr>.005f;y+=.1f){
            float z=fmaxf(0,v*y);
            if(z>cfg->base_km)break;
            float mass=sample_field(grid,u*y-cfg->center_km-.001f*cfg->drift_m_s*t,
                y-cfg->distance_km,-fmaxf(.15f,cfg->base_km-z),1);
            if(mass<=0)continue;
            float alpha=1-expf(-.106f*mass*cfg->rain);
            light+=tr*alpha*visible(y,ground,land)*incident(grid,p,cfg,u*y,y,z,t,.85f,-1);
            tr*=1-alpha;
        }
    }
    for(int c=0;c<3;c++)out[(j*w+i)*3+c]=bin<1800?
        255*sat(1.42f*cfg->sun_strength*light*table[3*bin+c]):0;
}
#endif

static void check(cudaError_t e){
    if(e!=cudaSuccess){fprintf(stderr,"%s\n",cudaGetErrorString(e));exit(2);}
}
template<class T> T *buffer(size_t n,bool upload=true){
    T *device;
    check(cudaMalloc(&device,n*sizeof(T)));
    if(upload){
        T *host=new T[n];
        if(fread(host,sizeof(T),n,stdin)!=n)exit(3);
        check(cudaMemcpy(device,host,n*sizeof(T),cudaMemcpyHostToDevice));
        delete[] host;
    }
    return device;
}
#ifdef UHD
#ifndef WW_SKY_WIDTH
#define WW_SKY_WIDTH 3840
#define WW_SKY_HEIGHT 2160
#endif
__global__ void resolve(const SkySample* src,uint8_t* dst){
    int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y;
    if(i>=WW_SKY_WIDTH||j>=WW_SKY_HEIGHT)return;
    for(int c=0;c<3;c++){
        int k=(2*j*2*WW_SKY_WIDTH+2*i)*3+c;
#ifdef WW_HDR_SKY
        float sum=src[k]+src[k+3]+src[k+6*WW_SKY_WIDTH]+src[k+6*WW_SKY_WIDTH+3];
        reinterpret_cast<__half*>(dst)[(j*WW_SKY_WIDTH+i)*3+c]=__float2half_rn(sum*.25f);
#else
        int sum=src[k]+src[k+3]+src[k+6*WW_SKY_WIDTH]+src[k+6*WW_SKY_WIDTH+3];
        dst[(j*WW_SKY_WIDTH+i)*3+c]=(sum+2)/4;
#endif
    }
}
#endif
int main(){
    static_assert(sizeof(Storm)==26*sizeof(float));
#ifdef UHD
    constexpr int w=WW_SKY_WIDTH,h=WW_SKY_HEIGHT,passes=1,limit=8;
    auto *sky=buffer<SkySample>(w*h*12,false);
#else
    constexpr int w=576,h=324,passes=5,limit=12;
#endif
    #ifdef WW_HDR_SKY
    constexpr int sky_bytes=w*h*6;
#else
    constexpr int sky_bytes=w*h*3;
#endif
    constexpr int low=w*h/16,bytes=sky_bytes+low*4;
    int count;
    if(fread(&count,4,1,stdin)!=1||count<1||count>limit)return 4;
    auto *lut=buffer<float>(128*128*128);
    auto *coverage=buffer<uint8_t>(low);
#ifdef MORNING
    auto *table=buffer<float>(6000);
    constexpr int base=bytes+w*h*3;
#else
    constexpr int base=bytes;
#endif
#ifdef MIST
    constexpr int size=base+w*h;
#else
    constexpr int size=base;
#endif
    auto *rgb=buffer<uint8_t>(size,false);
    cudaDeviceProp prop;
    check(cudaGetDeviceProperties(&prop,0));
    printf("%s\n",prop.name);
    cudaEvent_t a,b;
    check(cudaEventCreate(&a));check(cudaEventCreate(&b));
    auto *out=new uint8_t[size];
#ifdef WW_STREAM
    if(fflush(stdout))return 5;
    for(;;){

#endif
    for(int frame=0;frame<count;frame++){
#ifdef UHD
        // Keep LUTs, CUDA context and output buffers for up to four pairs.
        // A competing GPU job invalidates the entire unverified session.
        #ifdef WW_STREAM
        if(frame%2==0){
#else
        if(frame && frame%2==0){
#endif
            char guard[64];
            snprintf(guard,sizeof guard,"bash guard %d",int(getpid()));
            if(system(guard)!=0)return 8;
        }
#endif
        float t;
        int samples,flash;
        if(fread(&t,4,1,stdin)!=1||fread(&samples,4,1,stdin)!=1||fread(&flash,4,1,stdin)!=1||
           (samples!=144&&samples!=432&&samples!=864))return 4;
#ifdef WW_STREAM
        // Bound a stalled sample, never a whole batch or the host's idle time.
        alarm(300);
#endif
        int stage=-1;
#ifdef AIR_STUDY
        stage=(int)roundf(t*24/40);
        t=0;
#endif
        Storm *cfg=buffer<Storm>(1);
        auto *node=flash?buffer<float>(36):nullptr;
        auto *grid=buffer<float>(NX*NY*NZ);
        for(int pass=0;pass<passes;pass++){
            dim3 block(32,WW_BLOCK_SIZE/32);
            check(cudaEventRecord(a));
#ifdef UHD
            sunset<<<dim3((2*w+31)/32,(2*h+block.y-1)/block.y),block>>>(grid,lut,cfg,sky,2*w,0,2*h,t,samples,node);
            check(cudaGetLastError());
            resolve<<<dim3((w+31)/32,(h+block.y-1)/block.y),block>>>(sky,rgb);
#else
            sunset<<<dim3((w+31)/32,(h+block.y-1)/block.y),block>>>(grid,lut,cfg,rgb,w,0,h,t,samples,node);
#endif
            check(cudaGetLastError());
            illuminate<<<dim3((w/4+31)/32,(h/4+block.y-1)/block.y),block>>>(grid,lut,cfg,rgb+sky_bytes,rgb+sky_bytes+low*3,coverage,w/4,0,h/4,t);
            check(cudaGetLastError());
#ifdef MORNING
            rainbow<<<dim3((w+31)/32,(h+block.y-1)/block.y),block>>>(grid,lut,cfg,rgb+bytes,table,coverage,t,w,h);
            check(cudaGetLastError());
#endif
#ifdef MIST
            air<<<dim3((w/2+31)/32,(h/2+block.y-1)/block.y),block>>>(grid,lut,cfg,rgb+base,coverage,t,stage,w/2,h/2);
            check(cudaGetLastError());
#endif
            check(cudaEventRecord(b));check(cudaEventSynchronize(b));
            float ms;
            check(cudaEventElapsedTime(&ms,a,b));
            printf("%.6f\n",ms);
        }

        check(cudaMemcpy(out,rgb,size,cudaMemcpyDeviceToHost));
        if(fwrite(out,1,size,stdout)!=size)return 5;
        check(cudaFree(grid));
        if(node)check(cudaFree(node));
        check(cudaFree(cfg));
#ifdef WW_STREAM
        if(fflush(stdout))return 5;
        alarm(0);
#endif
    }
#ifdef WW_STREAM
        if(fread(&count,4,1,stdin)!=1)return feof(stdin)?0:4;
        if(count<1||count>limit)return 4;
    }
#else
    return 0;
#endif
}
