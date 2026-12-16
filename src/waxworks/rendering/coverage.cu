// Stable ordered 16x16 tiles. CPU prepares projected vertices and shading.
// Each thread owns one pixel. No racing depth writes or reordered equal hits.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstdint>
struct Face { float3 a,b,c,color; int l,r,t,bottom; };
struct Tile { int x,y,first,last; };
static_assert(sizeof(Face)==64 && sizeof(Tile)==16);
static void check(cudaError_t e) {
    if(e!=cudaSuccess){fprintf(stderr,"%s\n",cudaGetErrorString(e));exit(2);}
}
template<typename T> T *readArray(int n){
    T *p;
    check(cudaMallocManaged(&p,sizeof(T)*n));
    if(fread(p,sizeof(T),n,stdin)!=size_t(n)) exit(3);
    return p;
}
__device__ float channel(float c,float p,float q,float s,float z){
    return ((c*p+c*q)+c*s)*z;
}
template<int G,bool Fur>
__global__ void raster(const Face* faces,const Tile* tiles,const int* ids,float4* pixels){
    Tile tile=tiles[blockIdx.x];
    int i=threadIdx.x, x=tile.x+i%16, y=tile.y+i/16;
    int index=blockIdx.x*256+i;
    float4 orig=pixels[index], sample[G*G];
    for(int k=0;k<G*G;k++) sample[k]=orig;
    for(int j=tile.first;j<tile.last;j++){
        const Face &f=faces[ids[j]];
        if(x<f.l || x>f.r || y<f.t || y>f.bottom)continue;
        float3 a=f.a,b=f.b,c=f.c;
        if(Fur && fminf(a.z,fminf(b.z,c.z))>=orig.w)continue;
        float ux=b.x-a.x,uy=b.y-a.y,wx=c.x-a.x,wy=c.y-a.y;
        float det=ux*wy-uy*wx;
        if(fabsf(det)*G*G<1e-6f)continue;
        for(int k=0;k<G*G;k++){
            float dx=Fur ? (x-a.x)+(k%G+.5f)/G : x+.5f-a.x;
            float dy=Fur ? (y-a.y)+(k/G+.5f)/G : y+.5f-a.y;
            float m=(dx*wy-dy*wx)/det,n=(dy*ux-dx*uy)/det;
            if(m<-.00001f || n<-.00001f || m+n>1.00001f)continue;
            float p=(1-m-n)/a.z,q=m/b.z,s=n/c.z,z=1.f/(p+q+s);
            if(z>=sample[k].w)continue;
            float3 col=f.color;
            if(!Fur)col=make_float3(channel(col.x,p,q,s,z),channel(col.y,p,q,s,z),channel(col.z,p,q,s,z));
            sample[k]=make_float4(col.x,col.y,col.z,z);
        }
    }
    float4 out=make_float4(0,0,0,sample[(G/2)*(G+1)].w);
    for(int k=0;k<G*G;k++){
        out.x+=sample[k].x; out.y+=sample[k].y; out.z+=sample[k].z;
    }
    out.x/=G*G; out.y/=G*G; out.z/=G*G;
    pixels[index]=out;
}
int main(){
    int h[4];
    if(fread(h,4,4,stdin)!=4)return 3;
    int n=h[0],t=h[1],links=h[2],g=h[3];
    if(n<1||n>4000000||t<1||t>65536||links<1||links>32000000)return 4;
    auto faces=readArray<Face>(n);
    auto tiles=readArray<Tile>(t);
    auto ids=readArray<int>(links);
    auto pixels=readArray<float4>(256*t);
    for(int j=0;j<links;j++)if(ids[j]<0||ids[j]>=n)return 5;
    for(int j=0;j<t;j++){
        Tile v=tiles[j];
        if(v.first<0||v.last>links||v.first>=v.last||v.x<0||v.x>16384||v.y<0||v.y>16384)return 6;
    }
    cudaEvent_t a,b;
    check(cudaEventCreate(&a));check(cudaEventCreate(&b));
    check(cudaEventRecord(a));
    if(g==0)raster<1,false><<<t,256>>>(faces,tiles,ids,pixels);
    else if(g==4)raster<4,true><<<t,256>>>(faces,tiles,ids,pixels);
    else return 7;
    check(cudaGetLastError());check(cudaEventRecord(b));check(cudaEventSynchronize(b));
    float ms;check(cudaEventElapsedTime(&ms,a,b));
    cudaDeviceProp prop;check(cudaGetDeviceProperties(&prop,0));
    printf("%s\n%.6f\n",prop.name,ms);
    return fwrite(pixels,sizeof(float4),256*t,stdout)==size_t(256*t)?0:8;
}
