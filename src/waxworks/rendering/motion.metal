// Orthographic cutaway in metres. Primary and secondary rays share one pose.
kernel void shade_pose(constant float *view [[buffer(0)]],
                       device uchar4 *pixels [[buffer(1)]],
                       primitive_acceleration_structure scene [[buffer(2)]],
                       device const packed_float3 *positions [[buffer(3)]],
                       device const packed_float3 *albedo [[buffer(4)]],
                       uint i [[thread_position_in_grid]]) {
    uint width = uint(view[0]);
    float x = (float(i % width)+0.5f)*view[1]/width + view[2];
    float z = view[3] - (float(i / width)+0.5f)*view[1]/width;
    ray r;
    r.origin = float3(x,view[4],z);
    r.direction = float3(0,1,0);
    bool mirrored = x > view[6];
    if (mirrored) {
        r.origin.y = view[7] - view[8]*(x-view[6]);
        r.direction = reflect(r.direction,normalize(float3(-view[8],-1,0)));
    }
    r.min_distance = 1e-7f;
    r.max_distance = (view[5]-r.origin.y)/r.direction.y;
    intersector<triangle_data> query;
    query.assume_geometry_type(geometry_type::triangle);
    query.force_opacity(forced_opacity::opaque);
    query.accept_any_intersection(false);
    auto h = query.intersect(r,scene);
    float3 normal = float3(0,-1,0);
    float3 color = z < view[9] ? float3(.07,.038,.018) : float3(.115,.235,.226);
    float t = r.max_distance;
    if (h.type != intersection_type::none) {
        uint k = h.primitive_id*3;
        float3 a = positions[k];
        normal = normalize(cross(float3(positions[k+1])-a,float3(positions[k+2])-a));
        if (dot(normal,r.direction)>0) normal = -normal;
        color = albedo[h.primitive_id];
        t = h.distance;
    }
    r.origin += t*r.direction + normal*1e-6f;
    r.direction = normalize(float3(view[10],view[11],view[12]));
    r.max_distance = INFINITY;
    query.accept_any_intersection(true);
    bool shadow = query.intersect(r,scene).type != intersection_type::none;
    float light = .22f+.1f*normal.z+(shadow ? 0.f : 1.15f*saturate(dot(normal,r.direction)));
    color *= light;
    if (mirrored) color = color*.69f+float3(.005,.012,.023);
    if (abs(x-view[6])<.000025f) color = float3(.67,.45,.2);
    pixels[i] = uchar4(uchar3(255.f*sqrt(saturate(color))),255);
}

float jitter(thread uint &state) {
    state = state * 747796405u + 2891336453u;
    uint word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
    return float((word >> 22u) ^ word) * 2.3283064e-10f;
}

// Smooth lattice height and its analytic gradient for tangent-space relief.
float pore(uint key) {
    key ^= key >> 16;
    key *= 0x7feb352du;
    key ^= key >> 15;
    key *= 0x846ca68bu;
    return float(key ^ (key >> 16)) * 2.3283064e-10f;
}

float4 relief(float3 p) {
    float3 f=fract(p), u=f*f*(3.f-2.f*f);
    uint3 cell=as_type<uint3>(int3(floor(p)));
    uint key=cell.x+cell.y*15731u+cell.z*789221u;
    float4 a=float4(pore(key),pore(key+15731u),pore(key+789221u),pore(key+804952u));
    key++;
    float4 b=float4(pore(key),pore(key+15731u),pore(key+789221u),pore(key+804952u));
    float4 h=mix(a,b,u.x);
    float2 yz=mix(h.xz,h.yw,u.y);
    float2 dx=mix(b.xz-a.xz,b.yw-a.yw,u.y);
    float3 grad=float3(mix(dx.x,dx.y,u.z),mix(h.y-h.x,h.w-h.z,u.z),yz.y-yz.x);
    return float4(grad*6.f*f*(1.f-f),mix(yz.x,yz.y,u.z));
}

kernel void macro_pose(constant float *v [[buffer(0)]],
                       device uchar4 *pixels [[buffer(1)]],
                       primitive_acceleration_structure scene [[buffer(2)]],
                       device const packed_float3 *positions [[buffer(3)]],
                       device const packed_float3 *albedo [[buffer(4)]],
                       device const float4 *surfaces [[buffer(5)]],
                       device const packed_char3 *normals [[buffer(6)]],
                       device const float4 *corner_attributes [[buffer(7)]],
                       device const packed_float3 *rest_positions [[buffer(8)]],
                       uint i [[thread_position_in_grid]]) {
    uint width=uint(v[0]), samples=uint(v[2]), seed=i+231u;
    float3 target=float3(v[3],0,v[4]);
    float3 forward=normalize(float3(-.22,1,-v[6]));
    float3 right=normalize(cross(forward,float3(0,0,1)));
    float3 up=cross(right,forward);
    float3 sum=0;
    intersector<triangle_data> q;
    q.assume_geometry_type(geometry_type::triangle);
    q.force_opacity(forced_opacity::opaque);
    float phase=jitter(seed)*6.283185f;
    for(uint s=0;s<samples;s++){
        float phi=phase+2.399963f*s;
        float radius=v[7]*sqrt((s+jitter(seed))/samples);
        float3 lens=radius*(right*cos(phi)+up*sin(phi));
        float2 xy=float2(float(i%width)+jitter(seed)-.5f*width,.5f*v[1]-float(i/width)-jitter(seed));
        ray r;
        r.origin=target-forward*v[5]+lens;
        float3 central=forward*v[5]+(right*xy.x+up*xy.y)*(v[8]/width);
        r.direction=normalize(central*((v[5]+v[9])/v[5])-lens);
        r.min_distance=0.000001f;
        r.max_distance=1.f;
        q.accept_any_intersection(false);
        auto h=q.intersect(r,scene);
        float sky=smoothstep(-.48f,.15f,r.direction.z);
        float3 color=mix(float3(.057,.025,.013),float3(.095,.19,.145),sky);
        float3 transmitted=0.f;
        float throughput=1.f;
        for(uint layer=0;h.type!=intersection_type::none;layer++){
            uint id=h.primitive_id,k=id*3;
            float3 a=positions[k], b=positions[k+1], c=positions[k+2];
            float3 n=normalize(cross(b-a,c-a));
            float3 eye=-r.direction;
            if(dot(n,eye)<0)n=-n;
            float3 p=r.origin+h.distance*r.direction;
            float3 base=albedo[id];
            float4 material=surfaces[id];
            // Keep ripening surfaces continuous as red overtakes green.
            float foliage=id<uint(v[11]) ? smoothstep(0.f,.11f,base.g-base.r) : float(base.g>base.r);
            float2 barycentrics=h.triangle_barycentric_coord;
            if(id<uint(v[10])){
                float4 interpolated_attributes=corner_attributes[k]*(1.f-barycentrics.x-barycentrics.y)
                    +corner_attributes[k+1]*barycentrics.x
                    +corner_attributes[k+2]*barycentrics.y;
                base=interpolated_attributes.xyz;
                foliage=interpolated_attributes.w;
            }
            float3 geometric=n;
            r.origin=p+n*.000002f;
            // Offset secondary rays with the geometric normal. Interpolate
            // shared vertex normals only for the lighting and bump basis.
            float3 smoothN=float3(normals[k])*(1.f-barycentrics.x-barycentrics.y)
                          +float3(normals[k+1])*barycentrics.x+float3(normals[k+2])*barycentrics.y;
            bool smoothSurface=dot(smoothN,smoothN)>1.f;
            if(smoothSurface) n=faceforward(normalize(smoothN), -eye, smoothN);
            q.accept_any_intersection(true);
            float3 randomDir=float3(jitter(seed),jitter(seed),jitter(seed))*2-1;
            float3 sun=normalize(float3(-.85,.34,1.05)+randomDir*.15f);
            r.direction=sun;
            auto blocker=q.intersect(r,scene);
            float sunlight=blocker.type==intersection_type::none ? 1.f : 0.f;
            // A membrane can soften a shadow, but never bypass a solid seed.
            if(blocker.type!=intersection_type::none && blocker.primitive_id<uint(v[11])
               && (surfaces[blocker.primitive_id].z==1.f || surfaces[blocker.primitive_id].z==2.f)){
                r.min_distance=blocker.distance+.000002f;
                sunlight=q.intersect(r,scene).type==intersection_type::none ? .64f : 0.f;
                r.min_distance=.000001f;
            }
            bool shade=sunlight==0.f;
            r.direction=normalize(n+normalize(randomDir));
            r.max_distance=.00085f;
            float ao=q.intersect(r,scene).type==intersection_type::none ? 1.f : .13f;
            // Rest-space procedural shading. Barycentric weights are invariant
            // under affine motion of a triangle, including nonuniform growth.
            bool bound=id<uint(v[11]);
            float3 texturePoint=p-material.xyz;
            float3 restU=0,restV=0;
            if(bound){
                float3 restA=rest_positions[k];
                restU=float3(rest_positions[k+1])-restA;
                restV=float3(rest_positions[k+2])-restA;
                texturePoint=restA+barycentrics.x*restU+barycentrics.y*restV;
            }
            bool blade=bound && abs(material.z)>=32.f;
            bool matte=material.w!=0.f;
            float vein=0.f, wax=0.f;
            if(matte){
                float3 local=p-material.xyz;
                if(!smoothSurface && material.w<0.f && dot(local,local)>1e-16f)
                    n=normalize(mix(n,normalize(local),.46f));
                float3 coord=texturePoint*1e6f;
                float4 coarse=relief(coord/86.f);
                float4 fine=relief(coord/27.f+13.7f);
                float4 dust=relief(coord/11.f+9.3f);
                float3 grad=abs(material.w)*(coarse.xyz+.82f*fine.xyz+.54f*dust.xyz);
                if(bound){
                    // Carry the height gradient into the deformed tangent plane.
                    float3 du=b-a,dv=c-a;
                    float3 area=cross(du,dv);
                    float area2=dot(area,area);
                    if(area2>1e-34f){
                        float3 slope=(dot(grad,restU)*cross(dv,area)
                                    +dot(grad,restV)*cross(area,du))/area2;
                        // Avoid unbounded slopes on nearly folded primordia.
                        grad=slope*min(1.f,length(grad)/max(length(slope),1e-10f));
                    }else grad=float3(0);
                }
                n=normalize(n-grad+n*dot(n,grad));
                if(blade){
                    // Reconstruct blade coordinates using the sheet triangulation.
                    float2 stepUV=float2(1.f,8.f/3.f)/abs(material.z);
                    float2 ab=barycentrics;
                    float2 uv=material.xy+stepUV*(material.z>0.f ? float2(ab.y,ab.x+ab.y) : float2(ab.x+ab.y,ab.x));
                    float d=abs(uv.y);
                    float branch=fract((uv.x-.36f*d+.055f*d*d-.025f*uv.y+.1f)/.21f)*.21f-.105f;
                    float mid=exp(-240.f*d*d);
                    float lateral=.59f*exp(-2800.f*branch*branch)*(1.f-d*d*d);
                    vein=mid+lateral;
                    float3 across=normalize(material.z>0.f ? b-a : c-b);
                    float3 along=normalize(material.z>0.f ? c-b : c-a);
                    // Steepen both flanks of the raised veins. The wider
                    // interveinal folds are part of the deformed sheet.
                    float slope=branch*lateral*42.f;
                    n=normalize(n+along*slope+across*(6.1f*uv.y*mid+slope*(-.36f*sign(uv.y)+.11f*uv.y-.025f)*1.5f));
                    wax=saturate(.65f*coarse.w+.35f*fine.w);
                    base*=.89f+.19f*wax;
                }else{
                    float textureGain=bound ? mix(.18f,1.f,smoothstep(.03f,.2f,abs(material.w))) : 1.f;
                    base*=1.f+textureGain*(.49f*coarse.w+.39f*fine.w-.44f);
                }
            }
            float3 halfVec=normalize(eye+sun);
            float gloss=pow(saturate(dot(n,halfVec)),mix(12.f,28.f,foliage));
            float rim=pow(1.f-saturate(dot(eye,n)),3.f);
            float3 g=bound?texturePoint:p;
            float grain=sin(g.x*167000.f+sin(g.z*117000.f))*sin(g.y*129000.f+g.z*87000.f);
            float3 fill=float3(.43,.52,.62)*(.6f+.4f*n.z)*ao+.035f;
            color=base*fill*(1.f+.3f*foliage);
            float sheen=matte ? .003f : .075f;
            if(bound && matte && !blade) sheen+=.024f*(1.f-smoothstep(.03f,.15f,abs(material.w)));
            if(!shade)color+=sunlight*float3(2.1,1.7,1.2)*(base*saturate(dot(n,sun))+sheen*gloss);
            if(blade){
                // Thin-sheet approximation to diffuse subsurface transmission.
                // Sample incident light on the far side, respecting cast shadows.
                float back=saturate(-dot(geometric,sun));
                if(back>0.f){
                    // A stochastic diffusion footprint on the opposite face.
                    // Limit the random walk to this triangle at blade edges.
                    float3 tangent=normalize(b-a);
                    float3 bitangent=cross(geometric,tangent);
                    float phi=6.2831853f*jitter(seed);
                    float radius=-.000072f*log(max(.0001f,jitter(seed)));
                    float3 offset=radius*(cos(phi)*tangent+sin(phi)*bitangent);
                    float3 edges=cross(b-a,c-a);
                    float2 delta=float2(dot(cross(offset,c-a),edges),dot(cross(b-a,offset),edges))/max(dot(edges,edges),1e-34f);
                    float2 candidate=barycentrics+delta;
                    if(min(candidate.x,candidate.y)<0.f || candidate.x+candidate.y>1.f)offset=float3(0);
                    r.origin=p+offset-geometric*.000002f;
                    r.direction=sun;
                    r.max_distance=1.f;
                    if(q.intersect(r,scene).type==intersection_type::none){
                        float pale=saturate(4.f*base.g+base.r-.22f);
                        color+=base*float3(1.5f,1.36f,.68f)*sqrt(back)*pale*exp(-1.2f*vein);
                    }
                }
                if(!shade)color+=(.035f+.095f*wax)*pow(saturate(dot(n,halfVec)),24.f+57.f*wax);
                color+=base*.4f*rim;
            }else if(foliage>0.f)color+=foliage*float3(.42,.64,.035)*(.36f*rim+.2f*saturate(-dot(n,sun)));
            else if(!matte)color*=1.f+.27f*grain;

            // Bound insect surfaces use separate tags for membrane, eye and pile.
            bool wing=bound && material.z==2.f;
            if(bound && abs(material.z)==3.f){
                // Stagger the rows of small lenses in the eye's surface grid.
                float2 uv=material.xy+(material.z>0.f ?
                    float2(barycentrics.x+barycentrics.y,barycentrics.y) :
                    float2(barycentrics.x,barycentrics.x+barycentrics.y));
                uv*=float2(2.f,4.f);
                uv.x+=.5f*fmod(floor(uv.y),2.f);
                float2 cell=fract(uv)-.5f;
                float lens=1.f-smoothstep(.27f,.53f,length(cell));
                float3 reflected=reflect(-eye,n);
                float3 panel=normalize(float3(.22,-.97,.46));
                float light=pow(saturate(dot(reflected,panel)),7.f);
                color+=(.57f+.55f*lens)*(
                    float3(.083,.10,.122)*smoothstep(.17f,.94f,reflected.z)
                    +float3(.69,.77,.8)*pow(saturate(dot(reflected,normalize(float3(.35,-.6,.72)))),68.f)
                    +light*float3(.12,.13,.15));
            }
            if(bound && material.z==5.f){
                float3 reflected=reflect(-eye,n);
                float softbox=pow(saturate(dot(reflected,normalize(float3(-.38,-.85,.46)))),20.f);
                color+=float3(.17,.16,.15)*softbox*(.25f+.75f*ao);
            }
            if(bound && material.z==4.f){
                color+=base*(.23f+.32f*rim)+float3(.031,.026,.018)*rim;
            }
            if(!bound || (material.z!=1.f && !wing) || layer>=3)break;
            // Trace through the papery septum. The angle and thicker margins
            // scatter more light, while the centre shows a softened far hit.
            float lateral=material.x+abs(material.y)*(material.y>0.f ?
                barycentrics.x+barycentrics.y : barycentrics.x);
            float edge=smoothstep(.70f,1.f,abs(lateral));
            float incidence=abs(dot(geometric,eye));
            float pass=(.77f-.38f*edge)*smoothstep(.02f,.65f,incidence);
            float backLight=saturate(-dot(geometric,sun));
            color+=base*(.34f*backLight+.18f*edge+.16f*rim);
            if(wing){
                pass=.86f-.25f*rim;
                color+=float3(.42,.51,.66)*(.24f+rim+1.8f*pow(saturate(dot(n,halfVec)),21.f));
            }
            transmitted+=throughput*(1.f-pass)*color;
            throughput*=pass;
            r.origin=p-geometric*.000002f;
            r.direction=normalize(-eye+(wing?.0007f:.009f)*randomDir);
            r.max_distance=1.f;
            q.accept_any_intersection(false);
            h=q.intersect(r,scene);
            color=mix(float3(.057,.025,.013),float3(.095,.19,.145),sky);
        }
        sum+=transmitted+throughput*color;
    }
    float3 hdr=sum/samples;
    pixels[i]=uchar4(uchar3(255.f*pow(saturate(hdr/(hdr+.68f)),float3(.45455))),255);
}
