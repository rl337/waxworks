// Distances in km. RGB stores in-scattering, A stores transmittance.
__device__ float suspended(const float *p,float x,float y,float z,float t,float wake){
    float a=x-.0021f*t,b=y+.00085f*t;
    float eddy=noise(p,a*1.4f,b*1.7f,z*3+.0007f*t);
    float fine=noise(p,a*5+eddy,b*5,z*9);
    float pocket=noise(p,a*.53f,b*.46f,z*1.2f+.001f*t);
    float height=.135f+.061f*eddy+.033f*fine+.024f*pocket;
    return wake*(.24f*expf(-z/height)+.016f*expf(-z*.92f))*
        sat(.51f+.54f*eddy+.27f*fine+.86f*pocket);
}
__device__ float incident(const float *grid,const float *p,const Storm *cfg,
                          float x,float y,float z,float t,float wake,int facing){
    float optical=0;
    for(float d=.105f;d<21 && optical<5;d+=.21f){
        float a=x+cfg->sun_x*d,b=y+facing*d,h=z+cfg->sun_z*d;
        if(h>ceiling_km(cfg))break;
        if(h<cfg->base_km){
            float rain=sample_field(grid,a-cfg->center_km-.001f*cfg->drift_m_s*t,
                        b-cfg->distance_km,-fmaxf(.15f,cfg->base_km-h),1);
            optical+=.21f*(suspended(p,a,b,h,t,wake)+.86f*rain*cfg->rain);
        }else optical+=.21f*3.65f*bank(grid,p,cfg,a,b,h,t,0);
    }
    return expf(-optical);
}
// Wind entrains loose mineral grains only on dry, exposed ground.
// These controls are dimensionless art-direction weights, not local measurements.
__device__ float mineral(const float *p,float x,float y,float z,float t,float wind,float dry){
    float a=x-.005f*t;
    float patch=sat(.52f+.75f*noise(p,a*.7f,y*.77f,.003f*t));
    float lifted=ease(sat((wind-.36f)*2.1f))*dry;
    float plume=patch*sat(.4f+noise(p,a*2,y*2,z*5+.002f*t));
    return lifted*(.055f*expf(-z/.55f)+.51f*plume*expf(-z/.105f));
}
__global__ void air(const float *grid,const float *p,const Storm *cfg,uint8_t *out,
                    const uint8_t *mask,float t,int stage,int w,int h){
    int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y;
    if(i>=w||j>=h)return;
#ifdef MORNING
    int facing=-1;
#else
    int facing=1;
#endif
    float u=((i+.5f)/w-.5f)*1.62f,v=(.72f-(j+.5f)/h)*.91125f;
    float ground=.12f+12.88f*expf(-35*fmaxf(0,-v)),land=mask[(j/2)*(w/2)+i/2]/255.f;
    float mu=(facing+u*cfg->sun_x+v*cfg->sun_z)/sqrtf((1+u*u+v*v)*(1+cfg->sun_x*cfg->sun_x+cfg->sun_z*cfg->sun_z));
    float phase=.78f+1.95f/(1+28*(1-mu));
    float wake=ease(sat((t-470)/530))*(1-.52f*ease(sat((t-1210)/360)));
    float dry=1-ease(sat((t-460)/360)),wind=.76f+.19f*sinf(.016f*t);
    if(stage>=0){
        // Dew evaporates before the surface dries enough for entrainment.
        wake=stage==0?1.45f:0;
        dry=stage>=2?1:0;
        wind=stage==2?.65f:.97f;
    }
    float tr=1,direct=0,dustLight=0,dustWeight=0,ds=.13f*sqrtf(1+u*u+v*v);
    for(float y=.065f;y<13 && tr>.005f;y+=.13f){
        float vis=visible(y,ground,land),z=fmaxf(0,v*y);
        if(vis<=0||z>cfg->base_km)break;
        float density=cfg->mist_density*suspended(p,u*y,y,z,t,wake);
        float dust=cfg->dust_density*mineral(p,u*y,y,z,t,wind,dry);
        density+=dust;
        if(density<.001f)continue;
        float weight=tr*(1-expf(-vis*ds*density));
        float sun=incident(grid,p,cfg,u*y,y,z,t,wake,facing);
        float dusty=weight*dust/density;
        dustWeight+=dusty;
        dustLight+=dusty*sun;
        direct+=(weight-dusty)*sun;
        tr-=weight;
    }
    direct*=phase*cfg->sun_strength;
    dustLight*=cfg->sun_strength*(.67f+1.42f/(1+13*(1-mu)));
    float waterWeight=fmaxf(0,1-tr-dustWeight);
    int idx=4*(j*w+i);
    out[idx]=255*sat(.26f*waterWeight+.81f*direct+.37f*dustWeight+.78f*dustLight);
    out[idx+1]=255*sat(.36f*waterWeight+.66f*direct+.30f*dustWeight+.52f*dustLight);
    out[idx+2]=255*sat(.46f*waterWeight+.44f*direct+.24f*dustWeight+.29f*dustLight);
    out[idx+3]=255*sat(tr);
}
