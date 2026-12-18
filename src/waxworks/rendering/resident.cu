// One upload per mesh. Each dispatch reads its own pose from constant-sized records.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
struct Point { double x,y,z; };
struct Pose { double a[26]; };
static void check(cudaError_t e){
    if(e!=cudaSuccess){fprintf(stderr,"%s\n",cudaGetErrorString(e));exit(2);}
}
__device__ Point rotate(Point p,const double *m){
    return {p.x*m[0]+p.y*m[3]+p.z*m[6],
            p.x*m[1]+p.y*m[4]+p.z*m[7],
            p.x*m[2]+p.y*m[5]+p.z*m[8]};
}
__global__ void transform(const Point* src,float3* dst,int n,Pose pose){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n)return;
    Point p=src[i];
    const double *a=pose.a;
    if(a[25]){
        double w=fmin(1.,fmax(0.,(p.z-a[2])/a[25]));
        w*=w;
        p.x+=w*a[22]*1.35; p.y+=w*a[23]*1.35; p.z+=w*a[24]*1.35;
    }else{
        p=rotate({p.x-a[0],p.y-a[1],p.z-a[2]},a+3);
        p=rotate({(p.x+a[0])*a[12]*1000.,(p.y+a[1])*a[12]*1000.,
                  (p.z+a[2])*a[12]*1000.},a+13);
        p.x+=a[22]; p.y+=a[23]; p.z+=a[24];
    }
    dst[i]=make_float3(p.x,p.y,p.z);
}
int main(){
    int h[3];
    if(fread(h,4,3,stdin)!=3)return 3;
    int n=h[0],parts=h[1],samples=h[2];
    if(n<1||parts<1||parts>512||samples<2||samples>8||n>22000000/samples)return 4;
    Point *src; float3 *dst;
    check(cudaMalloc(&src,n*sizeof(Point)));
    check(cudaMalloc(&dst,n*samples*sizeof(float3)));
    Point *buf=new Point[n];
    if(fread(buf,sizeof(Point),n,stdin)!=n)return 5;
    check(cudaMemcpy(src,buf,n*sizeof(Point),cudaMemcpyHostToDevice));
    delete[] buf;
    int sizes[512],total=0;
    if(fread(sizes,4,parts,stdin)!=parts)return 6;
    for(int k=0;k<parts;k++){
        if(sizes[k]<1||sizes[k]>n-total)return 7;
        total+=sizes[k];
    }
    if(total!=n)return 8;
    Pose *poses=new Pose[parts*samples];
    if(fread(poses,sizeof(Pose),parts*samples,stdin)!=parts*samples)return 9;
    cudaEvent_t a,b;
    check(cudaEventCreate(&a));check(cudaEventCreate(&b));check(cudaEventRecord(a));
    for(int s=0;s<samples;s++){
        int off=0;
        for(int k=0;k<parts;k++){
            transform<<<(sizes[k]+255)/256,256>>>(src+off,dst+s*n+off,sizes[k],poses[s*parts+k]);
            check(cudaGetLastError());off+=sizes[k];
        }
    }
    check(cudaEventRecord(b));check(cudaEventSynchronize(b));
    float ms;check(cudaEventElapsedTime(&ms,a,b));
    cudaDeviceProp prop;check(cudaGetDeviceProperties(&prop,0));
    printf("%s\n%.6f\n",prop.name,ms);
    float3 *out=new float3[n];
    for(int s=0;s<samples;s++){
        check(cudaMemcpy(out,dst+s*n,n*sizeof(float3),cudaMemcpyDeviceToHost));
        if(fwrite(out,sizeof(float3),n,stdout)!=n)return 10;
    }
    return 0;
}
