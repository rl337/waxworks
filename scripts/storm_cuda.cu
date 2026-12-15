// Bounded single-lattice probe. Keep CUDA setup outside the kernel timer.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include "storm_volume.c"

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
int main(){
    static_assert(sizeof(Storm)==24*sizeof(float));
    constexpr int w=576,h=324,low=w*h/16,bytes=w*h*3+low*4;
    float t;
    int samples,flash;
    if(fread(&t,4,1,stdin)!=1||fread(&samples,4,1,stdin)!=1||fread(&flash,4,1,stdin)!=1||
       (samples!=144&&samples!=432&&samples!=864))return 4;
    Storm *cfg=buffer<Storm>(1);
    auto *node=flash?buffer<float>(36):nullptr;
    auto *lut=buffer<float>(128*128*128);
    auto *grid=buffer<float>(NX*NY*NZ);
    auto *coverage=buffer<uint8_t>(low);
    auto *rgb=buffer<uint8_t>(bytes,false);
    cudaDeviceProp prop;
    check(cudaGetDeviceProperties(&prop,0));
    printf("%s\n",prop.name);
    cudaEvent_t a,b;
    check(cudaEventCreate(&a));check(cudaEventCreate(&b));
    for(int pass=0;pass<5;pass++){
        dim3 block(32,WW_BLOCK_SIZE/32);
        check(cudaEventRecord(a));
        sunset<<<dim3((w+31)/32,(h+block.y-1)/block.y),block>>>(grid,lut,cfg,rgb,w,0,h,t,samples,node);
        check(cudaGetLastError());
        illuminate<<<dim3((w/4+31)/32,(h/4+block.y-1)/block.y),block>>>(grid,lut,cfg,rgb+w*h*3,rgb+w*h*3+low*3,coverage,w/4,0,h/4,t);
        check(cudaGetLastError());
        check(cudaEventRecord(b));check(cudaEventSynchronize(b));
        float ms;
        check(cudaEventElapsedTime(&ms,a,b));
        printf("%.6f\n",ms);
    }
    auto *out=new uint8_t[bytes];
    check(cudaMemcpy(out,rgb,bytes,cudaMemcpyDeviceToHost));
    return fwrite(out,1,bytes,stdout)==bytes?0:5;
}
