uniform highp sampler2D opticalNodes,opticalTriangles;
uniform vec2 opticalNodeSize,opticalTriangleSize;
uniform float opticalNodeCount,opticalDebug,opticalSample,opticalLabelBase,opticalLabelCount;
uniform sampler2D labelAtlas;
vec4 opticalFetch(highp sampler2D tex,vec2 size,float index){return texture2D(tex,(vec2(mod(index,size.x),floor(index/size.x))+.5)/size);}
bool glassLabel(vec3 point,out vec3 paper){
 for(int i=0;i<30;i++){
  if(float(i)>=opticalLabelCount)break;
  vec4 pose=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.);
  vec4 data=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+1.);
  vec3 p=point-pose.xyz;float z=p.z/pose.w;
  float low=data.w>.5?.10:.12,high=data.w>.5?.88:.48;
  if(z<low||z>high||abs(length(p.xy)-data.x)>.003)continue;
  float a=atan(p.y,p.x)+1.5707963-data.z;a=atan(sin(a),cos(a));if(data.w<.5&&abs(a)>1.9)continue;
  vec2 uv=vec2(data.w>.5?fract(a/6.2831853+1./6.):.5+a/3.8,(z-low)/(high-low));
  float edge=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
  float wear=groundNoise(uv*45.+float(i)*7.);
  if(edge<.012+.025*wear)continue;
  paper=pow(texture2D(labelAtlas,vec2((data.y+uv.x)/7.,uv.y)).rgb,vec3(2.2));
  float stain=groundNoise(uv*7.+float(i));
  paper=mix(paper,vec3(.42,.33,.18),.13+.16*stain);
  paper*=.76+.24*groundNoise(uv*12.);return true;
 }
 return false;
}
// Bounded hollow-cylinder shadow proxies: same absorption as camera paths.
// No focusing/caustic gain. Solid occlusion remains in the shadow map.
vec2 cylinderInterval(vec3 p,vec3 d,float radius,float height){
 float a=dot(d.xy,d.xy),b=dot(p.xy,d.xy),c=dot(p.xy,p.xy)-radius*radius;
 float lo=-1000.,hi=1000.;
 if(a<.000001){if(c>0.)return vec2(1.,0.);}else{float disc=b*b-a*c;if(disc<0.)return vec2(1.,0.);float root=sqrt(disc);lo=(-b-root)/a;hi=(-b+root)/a;}
 if(abs(d.z)<.000001){if(p.z<0.||p.z>height)return vec2(1.,0.);}else{float z0=-p.z/d.z,z1=(height-p.z)/d.z;lo=max(lo,min(z0,z1));hi=min(hi,max(z0,z1));}
 return vec2(max(lo,0.),hi);
}
vec3 glassShadow(vec3 point,vec3 direction){
 vec3 transmission=vec3(1.);
 for(int i=0;i<30;i++){
  if(float(i)>=opticalLabelCount)break;
  vec4 pose=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.);
  vec4 data=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+1.);
  if(data.w>.5)continue;
  vec4 medium=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+2.);
  vec3 p=point-pose.xyz;vec2 outer=cylinderInterval(p,direction,data.x,pose.w);
  if(outer.y<=outer.x)continue;
  vec2 inner=cylinderInterval(p-vec3(0,0,medium.w*2.),direction,max(.001,data.x-medium.w),pose.w-medium.w*2.);
  float air=max(0.,min(outer.y,inner.y)-max(outer.x,inner.x));
  float path=max(0.,outer.y-outer.x-air);
  transmission*=exp(-medium.xyz*path)*.92;
  // Paper interrupts transmission at either crossing, including a turned-away label.
  for(int side=0;side<2;side++){
   vec3 hit=p+direction*(side==0?outer.x:outer.y);float z=hit.z/pose.w;
   float angle=atan(hit.y,hit.x)+1.5707963-data.z;angle=atan(sin(angle),cos(angle));
   if(z>.12&&z<.48&&abs(angle)<1.9)transmission*=.10;
  }
 }
 return transmission;
}
float supportContact(vec3 p){
 float contact=1.;
 for(int i=0;i<30;i++){
  if(float(i)>=opticalLabelCount)break;
  vec4 pose=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.);
  vec4 data=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+1.);
  float dz=pose.z-p.z;if(dz<-.002||dz>.04)continue;
  float distance=length(p.xy-pose.xy);
  contact*=1.-.6*(1.-smoothstep(data.x*.65,data.x+.022,distance))*exp(-max(0.,dz)*65.);
 }
 return contact;
}
bool opticalBox(vec3 ro,vec3 inv,vec3 lo,vec3 hi,float limit){vec3 a=(lo-ro)*inv,b=(hi-ro)*inv;vec3 near=min(a,b),far=max(a,b);return max(0.,max(near.x,max(near.y,near.z)))<=min(limit,min(far.x,min(far.y,far.z)));}
bool opticalHit(vec3 ro,vec3 rd,out float distance,out vec3 normal,out vec3 geometric,out float index,out vec3 coefficient,out float objectId,out float surfaceKind){
 float node=0.;distance=1000.;bool found=false;vec3 inv=1./rd;
 for(int visit=0;visit<1024;visit++){
  if(node>=opticalNodeCount)break;
  vec4 lo=opticalFetch(opticalNodes,opticalNodeSize,node*3.),hi=opticalFetch(opticalNodes,opticalNodeSize,node*3.+1.);
  if(!opticalBox(ro,inv,lo.xyz-vec3(.000001),hi.xyz+vec3(.000001),distance)){node=lo.w;continue;}
  if(hi.w<0.){node+=1.;continue;}
  float count=opticalFetch(opticalNodes,opticalNodeSize,node*3.+2.).x;
  for(int j=0;j<6;j++){
   if(float(j)>=count)break;
   float base=(hi.w+float(j))*7.;vec4 a=opticalFetch(opticalTriangles,opticalTriangleSize,base),b=opticalFetch(opticalTriangles,opticalTriangleSize,base+1.),c=opticalFetch(opticalTriangles,opticalTriangleSize,base+2.);
   vec3 e1=b.xyz-a.xyz,e2=c.xyz-a.xyz,h=cross(rd,e2);float det=dot(e1,h);if(abs(det)<1e-12)continue;
   vec3 s=ro-a.xyz;float u=dot(s,h)/det;if(u<0.||u>1.)continue;
   vec3 q=cross(s,e1);float v=dot(rd,q)/det;if(v<0.||u+v>1.)continue;
   float t=dot(e2,q)/det;if(t<.000002||t>=distance)continue;
   distance=t;index=a.w;objectId=b.w;surfaceKind=c.w;geometric=normalize(cross(e1,e2));
   vec3 na=opticalFetch(opticalTriangles,opticalTriangleSize,base+3.).xyz,nb=opticalFetch(opticalTriangles,opticalTriangleSize,base+4.).xyz,nc=opticalFetch(opticalTriangles,opticalTriangleSize,base+5.).xyz;
   normal=normalize(na*(1.-u-v)+nb*u+nc*v);coefficient=opticalFetch(opticalTriangles,opticalTriangleSize,base+6.).xyz;found=true;
  }
  node=lo.w;
 }
 return found;
}
float opticalRandom(inout float seed){seed=fract(sin(seed*127.1+311.7)*43758.5453);return seed;}
vec3 opticalEnvironment(vec3 d){vec3 c=pow(textureCube(environmentMap,d).rgb,vec3(2.2));return .7*c/max(vec3(.001),1.-c);}
vec3 traceGlassScene(vec3 origin,vec3 direction){
 vec3 total=vec3(0.);
 for(int sampleIndex=0;sampleIndex<2;sampleIndex++){
  vec3 ro=origin,rd=direction,weight=vec3(1.),sigma=vec3(0.);float mediumIor=1.0003,lastObject=-1.,objectsCrossed=0.;
  float seed=dot(gl_FragCoord.xy,vec2(.123,.743))+float(sampleIndex)*.173+opticalSample*.719;
  for(int bounce=0;bounce<24;bounce++){
   float t,ior,id,surfaceKind;vec3 n,gn,coeff;
   if(!opticalHit(ro,rd,t,n,gn,ior,coeff,id,surfaceKind)){total+=weight*opticalEnvironment(rd);break;}
   weight*=dielectricTransmission(sigma,t);
   vec3 p=ro+rd*t;vec3 paper;
   if((ior>.5||(surfaceKind>1.5&&surfaceKind<2.5))&&glassLabel(p,paper)){ior=0.;coeff=paper;}
   if(ior<.5){
    if(dot(n,rd)>0.)n=-n;
    vec3 ambient=ambientStrength*mix(vec3(.07,.085,.10),vec3(.33,.40,.47),n.z*.5+.5);
    if(surfaceKind>5.5&&surfaceKind<6.5)coeff*=1.-groundWet(p)*.52;
    ambient*=supportContact(p);
    if(surfaceKind>.5&&surfaceKind<1.5)coeff*=.8+.2*sin(p.y*520.+sin(p.x*7.)*2.);
    total+=weight*coeff*(ambient+directionalStrength*vec3(.95,.86,.70)*max(0.,dot(n,light))*cloudVisibility(p)*visibility(p)*glassShadow(p+n*.001,light));break;
   }
   if(id!=lastObject){objectsCrossed+=1.;lastObject=id;}
   bool entering=dot(gn,rd)<0.;float nextIor=entering?ior:1.0003;
   if(dot(gn,rd)>0.)gn=-gn;if(dot(n,rd)>0.)n=-n;
   // Shading normals bend rays; geometric normals keep offsets on the correct side.
   vec3 transmitted=refract(rd,n,mediumIor/nextIor);
   if(dot(transmitted,gn)>0.){n=gn;transmitted=refract(rd,n,mediumIor/nextIor);}
   float fresnel=dielectricFresnel(clamp(-dot(n,rd),0.,1.),mediumIor,nextIor);
   if(opticalRandom(seed)<fresnel){vec3 reflected=reflect(rd,n);if(dot(reflected,gn)<=0.)reflected=reflect(rd,gn);rd=reflected;ro=p+gn*.000008;}
   else{rd=transmitted;ro=p-gn*.000008;mediumIor=nextIor;sigma=entering?coeff:vec3(0.);}
  }
  if(opticalDebug>.5)total=vec3(0.,objectsCrossed>1.5?1.:0.,objectsCrossed>1.5?0.:1.)*2.;
 }
 return total/2.;
}
