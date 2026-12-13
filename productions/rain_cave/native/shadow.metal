struct ShadowOut {float4 position [[position]];float kind;float depth;};
vertex ShadowOut shadow_vertex(uint i [[vertex_id]],device const packed_float3 *p [[buffer(0)]],device const float4 *material [[buffer(3)]]){
 float3 forward=-normalize(float3(-.4,-.2,1.));float3 right=normalize(cross(forward,float3(0,0,1))),up=cross(right,forward);float3 q=float3(p[i])-float3(-4,-2,10);
 ShadowOut o;o.depth=dot(q,forward)/25.;o.position=float4(dot(q,right)/8.,dot(q,up)/8.,o.depth,1.);o.kind=material[i].z;return o;
}
fragment float4 shadow_fragment(ShadowOut in [[stage_in]]){if(in.kind>3.5&&in.kind<4.5||in.kind>8.5)discard_fragment();float d=in.depth;return float4(floor(d*255.)/255.,fract(d*255.),0,1);}
