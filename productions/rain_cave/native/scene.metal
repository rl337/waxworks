#include <metal_stdlib>
using namespace metal;
float mod(float a,float b){return a-b*floor(a/b);}
float2 mod(float2 a,float b){return a-b*floor(a/b);}
float4 texture2D(texture2d<float> t,float2 uv){constexpr sampler s(coord::normalized,address::clamp_to_edge,filter::nearest);return t.sample(s,uv);}
float4 textureCube(texturecube<float> t,float3 uv){constexpr sampler s(coord::normalized,address::clamp_to_edge,filter::linear);return t.sample(s,uv);}
struct Params {float4 eye,lateral,up,forward;float4 optics;float4 aperture;float4 weather;float4 nodeInfo;float4 triangleInfo;float4 size;};
struct VertexOut {float4 position [[position]];float3 N,Q,C;float4 M;};
struct Shade {
float4 gl_FragCoord;

float3 N,Q,C;float4 M;
float3 eye;
float wetness,time,sampleWeight,rainRate;
texture2d<float> plantMotion;
float2 plantTextureSize;
texture2d<float> shadowMap,sceneBehind;
texturecube<float> environmentMap;
float surfacePass,lens,linearOutput;
float2 apertureOffset;
float2 renderSize;
float3 right,up,forward;
// Art-directed preview controls; IOR remains the material property.
const float glassTransmissionScale=.90;
const float ambientStrength=.35;
const float directionalStrength=2.1;
float noise(float3 p){return .5+.25*sin(p.x*17.+p.y*23.+p.z*7.)*sin(p.y*31.-p.x*11.)+.15*sin(p.x*83.+p.z*71.)*sin(p.y*97.);}
float hashGround(float2 p){return fract(sin(dot(p,float2(127.1,311.7)))*43758.5453);}
float groundNoise(float2 p){float2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hashGround(i),hashGround(i+float2(1,0)),f.x),mix(hashGround(i+float2(0,1)),hashGround(i+float2(1,1)),f.x),f.y);}
float earthHeight(float2 p){return groundNoise(p*18.)*.003+groundNoise(p*65.)*.0007;}
float3 light=float3(-.365148,-.182574,.912871);
// Authored cloud envelope leads the rainfall; wetness retains its causal history.
float cloudCover(){return mix(.28,1.,smoothstep(0.,18.,time))*(1.-smoothstep(188.,216.,time));}
float cloudVisibility(float3 p){
 float cover=cloudCover();
 float pattern=.65*groundNoise(p.xy*.32+float2(-time*.11,time*.035))+.35*groundNoise(p.xy*.75+float2(-time*.16,time*.05));
 float opening=smoothstep(cover-.10,cover+.14,pattern);
 return mix(.10,1.,opening);
}
float groundWet(float3 p){
 float2 cell=floor(clamp((p.xy+6.)/12.,0.,.999)*64.);
 float index=cell.y*64.+cell.x;
 return texture2D(plantMotion,(float2(mod(index,128.),floor(index/128.))+.5)/plantTextureSize).a;
}
float visibility(float3 point){
 float3 r=normalize(cross(-light,float3(0,0,1))),u=cross(r,-light);
 float3 q=point-float3(-4,-2,10);
 float2 uv=float2(dot(q,r),dot(q,u))/16.+.5;
 float d=dot(q,-light)/25.;
 if(min(uv.x,uv.y)<0.||max(uv.x,uv.y)>1.)return 1.;
 float s=0.;
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
 float4 stored=texture2D(shadowMap,float2(uv.x,1.-uv.y)+float2(float(x),float(y))/2048.);float dep=stored.r+stored.g/255.;
 s+=d-.00035<dep?1.:.18;}
 return s/9.;
}
float3 outputColour(float3 radiance){return linearOutput>.5?radiance:pow(radiance/(radiance+float3(.7)),float3(1./2.2));}

float dielectricFresnel(float ci,float a,float b){
 float eta=a/b,ct2=1.-eta*eta*(1.-ci*ci);
 if(ct2<=0.)return 1.;
 float ct=sqrt(ct2),rs=(a*ci-b*ct)/(a*ci+b*ct),rp=(b*ci-a*ct)/(b*ci+a*ct);
 return .5*(rs*rs+rp*rp);
}
float3 dielectricTransmission(float3 sigma,float metres){return exp(-sigma*metres);}
texture2d<float> opticalNodes,opticalTriangles;
float2 opticalNodeSize,opticalTriangleSize;
float opticalNodeCount,opticalDebug,opticalSample,opticalLabelBase,opticalLabelCount;
texture2d<float> labelAtlas;
float4 opticalFetch(texture2d<float> tex,float2 size,float index){uint i=uint(index);return tex.read(uint2(i%uint(size.x),i/uint(size.x)));}
bool glassLabel(float3 point,thread float3 &paper){
 for(int i=0;i<30;i++){
  if(float(i)>=opticalLabelCount)break;
  float4 pose=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.);
  float4 data=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+1.);
  float3 p=point-pose.xyz;float z=p.z/pose.w;
  float low=data.w>.5?.10:.12,high=data.w>.5?.88:.48;
  if(z<low||z>high||abs(length(p.xy)-data.x)>.003)continue;
  float a=atan2(p.y,p.x)+1.5707963-data.z;a=atan2(sin(a),cos(a));if(data.w<.5&&abs(a)>1.9)continue;
  float2 uv=float2(data.w>.5?fract(a/6.2831853+1./6.):.5+a/3.8,(z-low)/(high-low));
  float edge=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
  float wear=groundNoise(uv*45.+float(i)*7.);
  if(edge<.012+.025*wear)continue;
  paper=pow(texture2D(labelAtlas,float2((data.y+uv.x)/7.,uv.y)).rgb,float3(2.2));
  float stain=groundNoise(uv*7.+float(i));
  paper=mix(paper,float3(.42,.33,.18),.13+.16*stain);
  paper*=.76+.24*groundNoise(uv*12.);return true;
 }
 return false;
}
// Bounded hollow-cylinder shadow proxies: same absorption as camera paths.
// No focusing/caustic gain. Solid occlusion remains in the shadow map.
float2 cylinderInterval(float3 p,float3 d,float radius,float height){
 float a=dot(d.xy,d.xy),b=dot(p.xy,d.xy),c=dot(p.xy,p.xy)-radius*radius;
 float lo=-1000.,hi=1000.;
 if(a<.000001){if(c>0.)return float2(1.,0.);}else{float disc=b*b-a*c;if(disc<0.)return float2(1.,0.);float root=sqrt(disc);lo=(-b-root)/a;hi=(-b+root)/a;}
 if(abs(d.z)<.000001){if(p.z<0.||p.z>height)return float2(1.,0.);}else{float z0=-p.z/d.z,z1=(height-p.z)/d.z;lo=max(lo,min(z0,z1));hi=min(hi,max(z0,z1));}
 return float2(max(lo,0.),hi);
}
float3 glassShadow(float3 point,float3 direction){
 float3 transmission=float3(1.);
 for(int i=0;i<30;i++){
  if(float(i)>=opticalLabelCount)break;
  float4 pose=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.);
  float4 data=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+1.);
  if(data.w>.5)continue;
  float4 medium=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+2.);
  float3 p=point-pose.xyz;float2 outer=cylinderInterval(p,direction,data.x,pose.w);
  if(outer.y<=outer.x)continue;
  float2 inner=cylinderInterval(p-float3(0,0,medium.w*2.),direction,max(.001,data.x-medium.w),pose.w-medium.w*2.);
  float air=max(0.,min(outer.y,inner.y)-max(outer.x,inner.x));
  float path=max(0.,outer.y-outer.x-air);
  transmission*=exp(-medium.xyz*path)*.92;
  // Paper interrupts transmission at either crossing, including a turned-away label.
  for(int side=0;side<2;side++){
   float3 hit=p+direction*(side==0?outer.x:outer.y);float z=hit.z/pose.w;
   float angle=atan2(hit.y,hit.x)+1.5707963-data.z;angle=atan2(sin(angle),cos(angle));
   if(z>.12&&z<.48&&abs(angle)<1.9)transmission*=.10;
  }
 }
 return transmission;
}
float supportContact(float3 p){
 float contact=1.;
 for(int i=0;i<30;i++){
  if(float(i)>=opticalLabelCount)break;
  float4 pose=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.);
  float4 data=opticalFetch(opticalNodes,opticalNodeSize,opticalLabelBase+float(i)*3.+1.);
  float dz=pose.z-p.z;if(dz<-.002||dz>.04)continue;
  float distance=length(p.xy-pose.xy);
  contact*=1.-.6*(1.-smoothstep(data.x*.65,data.x+.022,distance))*exp(-max(0.,dz)*65.);
 }
 return contact;
}
bool opticalBox(float3 ro,float3 inv,float3 lo,float3 hi,float limit){float3 a=(lo-ro)*inv,b=(hi-ro)*inv;float3 near=min(a,b),far=max(a,b);return max(0.,max(near.x,max(near.y,near.z)))<=min(limit,min(far.x,min(far.y,far.z)));}
bool opticalHit(float3 ro,float3 rd,thread float &distance,thread float3 &normal,thread float3 &geometric,thread float &index,thread float3 &coefficient,thread float &objectId,thread float &surfaceKind){
 float node=0.;distance=1000.;bool found=false;float3 inv=1./rd;
 for(int visit=0;visit<1024;visit++){
  if(node>=opticalNodeCount)break;
  float4 lo=opticalFetch(opticalNodes,opticalNodeSize,node*3.),hi=opticalFetch(opticalNodes,opticalNodeSize,node*3.+1.);
  if(!opticalBox(ro,inv,lo.xyz-float3(.000001),hi.xyz+float3(.000001),distance)){node=lo.w;continue;}
  if(hi.w<0.){node+=1.;continue;}
  float count=opticalFetch(opticalNodes,opticalNodeSize,node*3.+2.).x;
  for(int j=0;j<6;j++){
   if(float(j)>=count)break;
   float base=(hi.w+float(j))*7.;float4 a=opticalFetch(opticalTriangles,opticalTriangleSize,base),b=opticalFetch(opticalTriangles,opticalTriangleSize,base+1.),c=opticalFetch(opticalTriangles,opticalTriangleSize,base+2.);
   float3 e1=b.xyz-a.xyz,e2=c.xyz-a.xyz,h=cross(rd,e2);float det=dot(e1,h);if(abs(det)<1e-12)continue;
   float3 s=ro-a.xyz;float u=dot(s,h)/det;if(u<0.||u>1.)continue;
   float3 q=cross(s,e1);float v=dot(rd,q)/det;if(v<0.||u+v>1.)continue;
   float t=dot(e2,q)/det;if(t<.000002||t>=distance)continue;
   distance=t;index=a.w;objectId=b.w;surfaceKind=c.w;geometric=normalize(cross(e1,e2));
   float3 na=opticalFetch(opticalTriangles,opticalTriangleSize,base+3.).xyz,nb=opticalFetch(opticalTriangles,opticalTriangleSize,base+4.).xyz,nc=opticalFetch(opticalTriangles,opticalTriangleSize,base+5.).xyz;
   normal=normalize(na*(1.-u-v)+nb*u+nc*v);coefficient=opticalFetch(opticalTriangles,opticalTriangleSize,base+6.).xyz;found=true;
  }
  node=lo.w;
 }
 return found;
}
float opticalRandom(thread float &seed){seed=fract(sin(seed*127.1+311.7)*43758.5453);return seed;}
float3 opticalEnvironment(float3 d){float3 c=pow(textureCube(environmentMap,d).rgb,float3(2.2));return .7*c/max(float3(.001),1.-c);}
float3 traceGlassScene(float3 origin,float3 direction){
 float3 total=float3(0.);
 for(int sampleIndex=0;sampleIndex<2;sampleIndex++){
  float3 ro=origin,rd=direction,weight=float3(1.),sigma=float3(0.);float mediumIor=1.0003,lastObject=-1.,objectsCrossed=0.;
  float seed=dot(gl_FragCoord.xy,float2(.123,.743))+float(sampleIndex)*.173+opticalSample*.719;
  for(int bounce=0;bounce<24;bounce++){
   float t,ior,id,surfaceKind;float3 n,gn,coeff;
   if(!opticalHit(ro,rd,t,n,gn,ior,coeff,id,surfaceKind)){total+=weight*opticalEnvironment(rd);break;}
   weight*=dielectricTransmission(sigma,t);
   float3 p=ro+rd*t;float3 paper=float3(0.);
   if((ior>.5||(surfaceKind>1.5&&surfaceKind<2.5))&&glassLabel(p,paper)){ior=0.;coeff=paper;}
   if(ior<.5){
    if(dot(n,rd)>0.)n=-n;
    float3 ambient=ambientStrength*mix(float3(.07,.085,.10),float3(.33,.40,.47),n.z*.5+.5);
    if(surfaceKind>5.5&&surfaceKind<6.5)coeff*=1.-groundWet(p)*.52;
    ambient*=supportContact(p);
    if(surfaceKind>.5&&surfaceKind<1.5)coeff*=.8+.2*sin(p.y*520.+sin(p.x*7.)*2.);
    total+=weight*coeff*(ambient+directionalStrength*float3(.95,.86,.70)*max(0.,dot(n,light))*cloudVisibility(p)*visibility(p)*glassShadow(p+n*.001,light));break;
   }
   if(id!=lastObject){objectsCrossed+=1.;lastObject=id;}
   bool entering=dot(gn,rd)<0.;float nextIor=entering?ior:1.0003;
   if(dot(gn,rd)>0.)gn=-gn;if(dot(n,rd)>0.)n=-n;
   // Shading normals bend rays; geometric normals keep offsets on the correct side.
   float3 transmitted=refract(rd,n,mediumIor/nextIor);
   if(dot(transmitted,gn)>0.){n=gn;transmitted=refract(rd,n,mediumIor/nextIor);}
   float fresnel=dielectricFresnel(clamp(-dot(n,rd),0.,1.),mediumIor,nextIor);
   if(opticalRandom(seed)<fresnel){float3 reflected=reflect(rd,n);if(dot(reflected,gn)<=0.)reflected=reflect(rd,gn);rd=reflected;ro=p+gn*.000008;}
   else{rd=transmitted;ro=p-gn*.000008;mediumIor=nextIor;sigma=entering?coeff:float3(0.);}
  }
  if(opticalDebug>.5)total=float3(0.,objectsCrossed>1.5?1.:0.,objectsCrossed>1.5?0.:1.)*2.;
 }
 return total/2.;
}

float4 shade(){
 bool glass=M.z>3.5&&M.z<4.5;
 float3 paper=float3(0.);bool labelled=(glass||(M.z>1.5&&M.z<2.5))&&glassLabel(Q,paper);if(labelled)glass=false;
 if(surfacePass<.5&&glass){discard_fragment();return float4(0.);}
 if((surfacePass>.5&&surfacePass<1.5||surfacePass>2.5)&&!glass){discard_fragment();return float4(0.);}
 if(surfacePass>2.5){return float4(0.);}
 float3 n=normalize(N);if(dot(n,eye-Q)<0.)n=-n;
 if(glass&&surfacePass<1.5){
  float3 lensEye=eye+right*apertureOffset.x+up*apertureOffset.y;
  float3 optical=traceGlassScene(lensEye,normalize(Q-lensEye));
  return float4(outputColour(optical),1.);
 }
 if(M.z>8.5){
  float3 direction=normalize(Q-eye);
  float cloud=groundNoise(direction.xy*4.+direction.z*2.+float2(-time*.025,time*.008));
  float3 skyColour=mix(float3(.37,.43,.46),float3(.64,.68,.69),clamp(.45+.3*direction.z+.3*cloud,0.,1.));
  skyColour=mix(skyColour,float3(.43,.47,.51)*( .92+.12*cloud),cloudCover());
  return float4((linearOutput>.5?pow(skyColour,float3(2.2))*.7/max(float3(.01),1.-pow(skyColour,float3(2.2))):skyColour)*sampleWeight,sampleWeight);
 }
 float3 base=labelled?paper:C;float rough=labelled?.9:M.x,metal=labelled?0.:M.y,kind=labelled?10.:M.z;
 float field=noise(Q),wet=wetness*M.w;
 if(kind>5.5&&kind<6.5){
  float2 p=Q.xy;
  float broad=groundNoise(p*.7),silt=groundNoise(p*5.),grit=groundNoise(p*80.);
  float path=1.-smoothstep(.42,.85,abs(p.x-(.10+.16*sin(p.y*1.4))));
  float standing=(1.-smoothstep(.4,.8,abs(p.y)))*(1.-smoothstep(1.4,2.,abs(p.x)));
  float worn=max(path,standing);
  base=mix(float3(.12,.105,.075),float3(.25,.22,.165),broad*.65+silt*.35);
  base=mix(base,float3(.20,.17,.12)*( .85+.25*silt),worn*.55);
  base*=.84+.30*grit;
  float e=.0015;
  float2 gradient=float2(earthHeight(p+float2(e,0))-earthHeight(p-float2(e,0)),earthHeight(p+float2(0,e))-earthHeight(p-float2(0,e)))/(2.*e);
  n=normalize(n-float3(gradient*(1.-worn*.55),0));
  float coverage=groundWet(Q);
  float speckle=step(.001,coverage)*(1.-smoothstep(coverage*.85,coverage*.85+.045,groundNoise(Q.xy*260.)));
  wet=max(wet*.3,coverage);base*=1.-coverage*.52-speckle*.16;
 }else if(kind>6.5&&kind<8.5){
  base*=.75+.4*groundNoise(Q.xy*2.+Q.z);
 }else if(kind<.5){float pores=groundNoise(Q.xy*310.+Q.z*173.);base*=.72+.34*groundNoise(Q.xy*33.+Q.z*19.);base*=1.-.38*smoothstep(.72,.91,pores);n=normalize(n+(float3(groundNoise(Q.yz*143.),groundNoise(Q.xz*137.),groundNoise(Q.xy*151.))-.5)*.14);float patch=groundNoise(Q.xy*8.+Q.z*5.);
 float uptake=smoothstep(patch*.32,patch*.32+.28,wet);
 base*=1.-uptake*.43;
 // Absorbed water darkens porous masonry without turning it into polished stone.
 rough=max(rough,.88);wet=uptake*.12;}
 else if(kind<1.5){float knot=length((Q.xy-float2(-1.13,.94))*float2(2.,16.));float grain=.78+.22*sin(Q.y*520.+sin(Q.x*7.)*2.+5.*exp(-knot*knot));float checks=smoothstep(.94,.995,sin(Q.y*890.+sin(Q.x*9.)))*smoothstep(.45,.7,groundNoise(Q.xy*float2(5.,80.)));base*=grain*(.78+.34*field)*(1.-checks*.45);float absorb=smoothstep(groundNoise(Q.xy*float2(2.,45.))*.3,.65,wet);
 base*=1.-absorb*.35;wet=absorb*.65;}
 else if(kind<2.5){float rust=smoothstep(.64,.85,noise(Q*3.));base=mix(base,float3(.23,.065,.016),rust*.7);rough+=rust*.3;metal*=1.-rust;}
 else if(kind<3.5){
  float row=floor(Q.z/.075),joint=mod(Q.y+mod(row,2.)*.12,.24);
  float mortar=max(1.-smoothstep(.005,.010,joint),1.-smoothstep(.004,.008,mod(Q.z,.075)));
  base=mix(base*(.7+.6*field),float3(.24,.23,.19),mortar*.8);
  base*=1.-(1.-smoothstep(.15,.65,Q.z))*.3; base*=1.-wet*.25;
 }else if(kind>4.5&&kind<5.5){n=normalize(n+float3(.07*sin(Q.x*13.+time*.7),.04*cos(Q.y*17.-time*.6),0));wet=1.;}
 rough=mix(rough,max(.1,rough*.35),wet);
 float3 v=normalize(eye+right*apertureOffset.x+up*apertureOffset.y-Q),h=normalize(v+light);
 float ndl=max(0.,dot(n,light)),ndh=max(0.,dot(n,h));
 float f=pow(1.-max(0.,dot(n,v)),5.);
 float3 f0=mix(float3(.04),base,metal),fres=f0+(1.-f0)*f;
 float power=mix(180.,5.,rough*rough);
 float spec=pow(ndh,power)*(power+2.)/24.;
 float shade=visibility(Q)*cloudVisibility(Q);
 float3 sky=mix(ambientStrength,.52,cloudCover())*mix(float3(.07,.085,.10),float3(.33,.40,.47),n.z*.5+.5);
 float3 transmission=float3(1.);
 if(kind<3.5||(kind>5.5&&kind<6.5)){transmission=glassShadow(Q+n*.001,light);
 sky*=supportContact(Q)*mix(float3(1.),glassShadow(Q+n*.001,normalize(float3(-.15,-.25,1.))),.45);}
 float3 col=base*(sky+directionalStrength*float3(.95,.86,.70)*ndl*shade*transmission)*(1.-metal*.65)+fres*(directionalStrength*spec*shade*transmission+sky*.65);
 // Bottle body is an opaque material preview; true optics remain in glass study.
 if(kind>3.5&&kind<4.5)col+=fres*float3(.4,.48,.55);
 float fog=1.-exp(-length(eye-Q)*.012);col=mix(col,float3(.10,.13,.15),fog);
 return float4(outputColour(col)*sampleWeight,sampleWeight);
}

float4 shadeOpaque(){
 bool glass=M.z>3.5&&M.z<4.5;
 float3 paper=float3(0.);bool labelled=(glass||(M.z>1.5&&M.z<2.5))&&glassLabel(Q,paper);if(labelled)glass=false;
 if(surfacePass<.5&&glass){discard_fragment();return float4(0.);}
 if((surfacePass>.5&&surfacePass<1.5||surfacePass>2.5)&&!glass){discard_fragment();return float4(0.);}
 if(surfacePass>2.5){return float4(0.);}
 float3 n=normalize(N);if(dot(n,eye-Q)<0.)n=-n;

 if(M.z>8.5){
  float3 direction=normalize(Q-eye);
  float cloud=groundNoise(direction.xy*4.+direction.z*2.+float2(-time*.025,time*.008));
  float3 skyColour=mix(float3(.37,.43,.46),float3(.64,.68,.69),clamp(.45+.3*direction.z+.3*cloud,0.,1.));
  skyColour=mix(skyColour,float3(.43,.47,.51)*( .92+.12*cloud),cloudCover());
  return float4((linearOutput>.5?pow(skyColour,float3(2.2))*.7/max(float3(.01),1.-pow(skyColour,float3(2.2))):skyColour)*sampleWeight,sampleWeight);
 }
 float3 base=labelled?paper:C;float rough=labelled?.9:M.x,metal=labelled?0.:M.y,kind=labelled?10.:M.z;
 float field=noise(Q),wet=wetness*M.w;
 if(kind>5.5&&kind<6.5){
  float2 p=Q.xy;
  float broad=groundNoise(p*.7),silt=groundNoise(p*5.),grit=groundNoise(p*80.);
  float path=1.-smoothstep(.42,.85,abs(p.x-(.10+.16*sin(p.y*1.4))));
  float standing=(1.-smoothstep(.4,.8,abs(p.y)))*(1.-smoothstep(1.4,2.,abs(p.x)));
  float worn=max(path,standing);
  base=mix(float3(.12,.105,.075),float3(.25,.22,.165),broad*.65+silt*.35);
  base=mix(base,float3(.20,.17,.12)*( .85+.25*silt),worn*.55);
  base*=.84+.30*grit;
  float e=.0015;
  float2 gradient=float2(earthHeight(p+float2(e,0))-earthHeight(p-float2(e,0)),earthHeight(p+float2(0,e))-earthHeight(p-float2(0,e)))/(2.*e);
  n=normalize(n-float3(gradient*(1.-worn*.55),0));
  float coverage=groundWet(Q);
  float speckle=step(.001,coverage)*(1.-smoothstep(coverage*.85,coverage*.85+.045,groundNoise(Q.xy*260.)));
  wet=max(wet*.3,coverage);base*=1.-coverage*.52-speckle*.16;
 }else if(kind>6.5&&kind<8.5){
  base*=.75+.4*groundNoise(Q.xy*2.+Q.z);
 }else if(kind<.5){float pores=groundNoise(Q.xy*310.+Q.z*173.);base*=.72+.34*groundNoise(Q.xy*33.+Q.z*19.);base*=1.-.38*smoothstep(.72,.91,pores);n=normalize(n+(float3(groundNoise(Q.yz*143.),groundNoise(Q.xz*137.),groundNoise(Q.xy*151.))-.5)*.14);float patch=groundNoise(Q.xy*8.+Q.z*5.);
 float uptake=smoothstep(patch*.32,patch*.32+.28,wet);
 base*=1.-uptake*.43;
 // Absorbed water darkens porous masonry without turning it into polished stone.
 rough=max(rough,.88);wet=uptake*.12;}
 else if(kind<1.5){float knot=length((Q.xy-float2(-1.13,.94))*float2(2.,16.));float grain=.78+.22*sin(Q.y*520.+sin(Q.x*7.)*2.+5.*exp(-knot*knot));float checks=smoothstep(.94,.995,sin(Q.y*890.+sin(Q.x*9.)))*smoothstep(.45,.7,groundNoise(Q.xy*float2(5.,80.)));base*=grain*(.78+.34*field)*(1.-checks*.45);float absorb=smoothstep(groundNoise(Q.xy*float2(2.,45.))*.3,.65,wet);
 base*=1.-absorb*.35;wet=absorb*.65;}
 else if(kind<2.5){float rust=smoothstep(.64,.85,noise(Q*3.));base=mix(base,float3(.23,.065,.016),rust*.7);rough+=rust*.3;metal*=1.-rust;}
 else if(kind<3.5){
  float row=floor(Q.z/.075),joint=mod(Q.y+mod(row,2.)*.12,.24);
  float mortar=max(1.-smoothstep(.005,.010,joint),1.-smoothstep(.004,.008,mod(Q.z,.075)));
  base=mix(base*(.7+.6*field),float3(.24,.23,.19),mortar*.8);
  base*=1.-(1.-smoothstep(.15,.65,Q.z))*.3; base*=1.-wet*.25;
 }else if(kind>4.5&&kind<5.5){n=normalize(n+float3(.07*sin(Q.x*13.+time*.7),.04*cos(Q.y*17.-time*.6),0));wet=1.;}
 rough=mix(rough,max(.1,rough*.35),wet);
 float3 v=normalize(eye+right*apertureOffset.x+up*apertureOffset.y-Q),h=normalize(v+light);
 float ndl=max(0.,dot(n,light)),ndh=max(0.,dot(n,h));
 float f=pow(1.-max(0.,dot(n,v)),5.);
 float3 f0=mix(float3(.04),base,metal),fres=f0+(1.-f0)*f;
 float power=mix(180.,5.,rough*rough);
 float spec=pow(ndh,power)*(power+2.)/24.;
 float shade=visibility(Q)*cloudVisibility(Q);
 float3 sky=mix(ambientStrength,.52,cloudCover())*mix(float3(.07,.085,.10),float3(.33,.40,.47),n.z*.5+.5);
 float3 transmission=float3(1.);
 if(kind<3.5||(kind>5.5&&kind<6.5)){transmission=glassShadow(Q+n*.001,light);
 sky*=supportContact(Q)*mix(float3(1.),glassShadow(Q+n*.001,normalize(float3(-.15,-.25,1.))),.45);}
 float3 col=base*(sky+directionalStrength*float3(.95,.86,.70)*ndl*shade*transmission)*(1.-metal*.65)+fres*(directionalStrength*spec*shade*transmission+sky*.65);
 // Bottle body is an opaque material preview; true optics remain in glass study.
 if(kind>3.5&&kind<4.5)col+=fres*float3(.4,.48,.55);
 float fog=1.-exp(-length(eye-Q)*.012);col=mix(col,float3(.10,.13,.15),fog);
 return float4(outputColour(col)*sampleWeight,sampleWeight);
}

};

vertex VertexOut scene_vertex(uint i [[vertex_id]],device const packed_float3 *p [[buffer(0)]],device const packed_float3 *n [[buffer(1)]],device const packed_float3 *c [[buffer(2)]],device const float4 *m [[buffer(3)]],device const float4 *motion [[buffer(4)]],constant Params &s [[buffer(5)]],texture2d<float> plants [[texture(3)]]){
 float3 point=p[i],normal=n[i];float4 mo=motion[i];
 if(mo.w>.5){uint index=uint(mo.w-1);float4 data=plants.read(uint2(index%128,index/128));float2 angle=data.xy*1.8-.9;float height=max(.025,data.z*1.5);float along=clamp((point.z-mo.z)/height,0.,1.);point+=float3(angle,sqrt(max(.01,1.-dot(angle,angle)))-1.)*height*along*along;normal=normalize(float3(normal.xy,normal.z-dot(normal.xy,angle)*2.*along));}
 float3 q=point-s.eye.xyz;float z=dot(q,s.forward.xyz),fx=s.optics.x/18.;float2 xy=float2(dot(q,s.lateral.xyz),dot(q,s.up.xyz))+s.aperture.xy*(z/max(s.optics.y,.1)-1.);
 VertexOut o;o.position=float4(xy.x*fx,xy.y*fx*s.size.x/s.size.y,1.00001*z-.0100001,z);o.position.xy+=s.aperture.zw*z;o.N=normal;o.Q=point;o.C=c[i];o.M=m[i];return o;
}
fragment float4 scene_fragment(VertexOut in [[stage_in]],constant Params &s [[buffer(5)]],texture2d<float> nodes [[texture(0)]],texture2d<float> triangles [[texture(1)]],texture2d<float> labels [[texture(2)]],texture2d<float> plants [[texture(3)]],texture2d<float> shadow [[texture(4)]],texturecube<float> environment [[texture(5)]]){
 Shade a;a.N=in.N;a.Q=in.Q;a.C=in.C;a.M=in.M;a.eye=s.eye.xyz;a.right=s.lateral.xyz;a.up=s.up.xyz;a.forward=s.forward.xyz;
 a.lens=s.optics.x;
 a.wetness=s.weather.x;a.time=s.weather.y;a.rainRate=s.weather.z;a.sampleWeight=1.;a.surfacePass=s.optics.z;a.linearOutput=s.optics.w;
 a.apertureOffset=s.aperture.xy;a.renderSize=s.size.xy;a.gl_FragCoord=float4(in.position.x,s.size.y-in.position.y,in.position.zw);
 a.plantMotion=plants;a.plantTextureSize=float2(plants.get_width(),plants.get_height());a.shadowMap=shadow;a.sceneBehind=shadow;a.environmentMap=environment;
 a.opticalNodes=nodes;a.opticalTriangles=triangles;a.opticalNodeSize=s.nodeInfo.xy;a.opticalTriangleSize=s.triangleInfo.xy;a.opticalNodeCount=s.nodeInfo.z;a.opticalLabelBase=s.nodeInfo.w;a.opticalLabelCount=s.triangleInfo.z;a.opticalDebug=0.;a.opticalSample=s.triangleInfo.w;a.labelAtlas=labels;
 if(s.weather.w>1.5&&s.weather.w<2.5)return float4(max(in.C,float3(0)),1.);
 if(s.weather.w>.5&&s.weather.w<1.5){float k=in.M.z;return float4(fract(float3(.17,.37,.67)*(k+1.))*.8+.1,1.);}
 float4 result=a.shade();return all(isfinite(result))?result:float4(8.,0.,8.,1.);
}
kernel void accumulate(texture2d<float,access::read> sample [[texture(0)]],texture2d<float,access::read_write> sum [[texture(1)]],constant uint &index [[buffer(0)]],uint2 p [[thread_position_in_grid]]){if(p.x>=sum.get_width()||p.y>=sum.get_height())return;sum.write((index==0?float4(0):sum.read(p))+sample.read(p),p);}
kernel void resolve(texture2d<float,access::read> sum [[texture(0)]],device uchar4 *out [[buffer(0)]],constant uint &count [[buffer(1)]],uint2 p [[thread_position_in_grid]]){if(p.x>=sum.get_width()||p.y>=sum.get_height())return;float3 c=sum.read(p).rgb/float(count);c=pow(c/(c+.7),float3(1./2.2));out[p.y*sum.get_width()+p.x]=uchar4(uchar3(clamp(c*255.+.5,0.,255.)),255);}
fragment float4 scene_fragment_opaque(VertexOut in [[stage_in]],constant Params &s [[buffer(5)]],texture2d<float> nodes [[texture(0)]],texture2d<float> triangles [[texture(1)]],texture2d<float> labels [[texture(2)]],texture2d<float> plants [[texture(3)]],texture2d<float> shadow [[texture(4)]],texturecube<float> environment [[texture(5)]]){
 Shade a;a.N=in.N;a.Q=in.Q;a.C=in.C;a.M=in.M;a.eye=s.eye.xyz;a.right=s.lateral.xyz;a.up=s.up.xyz;a.forward=s.forward.xyz;
 a.lens=s.optics.x;
 a.wetness=s.weather.x;a.time=s.weather.y;a.rainRate=s.weather.z;a.sampleWeight=1.;a.surfacePass=s.optics.z;a.linearOutput=s.optics.w;
 a.apertureOffset=s.aperture.xy;a.renderSize=s.size.xy;a.gl_FragCoord=float4(in.position.x,s.size.y-in.position.y,in.position.zw);
 a.plantMotion=plants;a.plantTextureSize=float2(plants.get_width(),plants.get_height());a.shadowMap=shadow;a.sceneBehind=shadow;a.environmentMap=environment;
 a.opticalNodes=nodes;a.opticalTriangles=triangles;a.opticalNodeSize=s.nodeInfo.xy;a.opticalTriangleSize=s.triangleInfo.xy;a.opticalNodeCount=s.nodeInfo.z;a.opticalLabelBase=s.nodeInfo.w;a.opticalLabelCount=s.triangleInfo.z;a.opticalDebug=0.;a.opticalSample=s.triangleInfo.w;a.labelAtlas=labels;
 if(s.weather.w>1.5&&s.weather.w<2.5)return float4(max(in.C,float3(0)),1.);
 if(s.weather.w>.5&&s.weather.w<1.5){float k=in.M.z;return float4(fract(float3(.17,.37,.67)*(k+1.))*.8+.1,1.);}
 float4 result=a.shadeOpaque();return all(isfinite(result))?result:float4(8.,0.,8.,1.);
}
struct ShadowOut {float4 position [[position]];float kind;float depth;};
vertex ShadowOut shadow_vertex(uint i [[vertex_id]],device const packed_float3 *p [[buffer(0)]],device const float4 *material [[buffer(3)]]){
 float3 forward=-normalize(float3(-.4,-.2,1.));float3 right=normalize(cross(forward,float3(0,0,1))),up=cross(right,forward);float3 q=float3(p[i])-float3(-4,-2,10);
 ShadowOut o;o.depth=dot(q,forward)/25.;o.position=float4(dot(q,right)/8.,dot(q,up)/8.,o.depth,1.);o.kind=material[i].z;return o;
}
fragment float4 shadow_fragment(ShadowOut in [[stage_in]]){if(in.kind>3.5&&in.kind<4.5||in.kind>8.5)discard_fragment();float d=in.depth;return float4(floor(d*255.)/255.,fract(d*255.),0,1);}
struct ParticleOut {float4 position [[position]];float3 normal;float4 colour;};
float4 project_particle(float3 point,constant Params &s){float3 q=point-s.eye.xyz;float z=dot(q,s.forward.xyz),fx=s.optics.x/18.;float2 xy=float2(dot(q,s.lateral.xyz),dot(q,s.up.xyz))+s.aperture.xy*(z/max(s.optics.y,.1)-1.);float4 p=float4(xy.x*fx,xy.y*fx*s.size.x/s.size.y,1.00001*z-.0100001,z);p.xy+=s.aperture.zw*z;return p;}
vertex ParticleOut particle_vertex(uint i [[vertex_id]],device const packed_float3 *p [[buffer(0)]],device const packed_float3 *n [[buffer(1)]],device const float4 *colour [[buffer(2)]],constant Params &s [[buffer(5)]]){ParticleOut o;o.position=project_particle(p[i],s);o.normal=n[i];o.colour=colour[i];return o;}
fragment float4 particle_fragment(ParticleOut in [[stage_in]]){float3 n=normalize(in.normal);float diffuse=.4+.6*abs(dot(n,normalize(float3(-.4,-.2,1.))));float spec=pow(max(0.,dot(n,normalize(float3(-.3,-.7,.6)))),28.);return float4(in.colour.rgb*diffuse+float3(spec*.8)*step(.5,in.colour.a),in.colour.a);}
struct RainOut {float4 position [[position]];float size [[point_size]];};
vertex RainOut rain_vertex(uint i [[vertex_id]],device const float4 *p [[buffer(0)]],constant Params &s [[buffer(5)]]){RainOut o;o.position=project_particle(p[i].xyz,s);o.size=clamp(p[i].w*s.optics.x*s.size.x/36./o.position.w,1.,7.);return o;}
fragment float4 rain_fragment(RainOut in [[stage_in]],float2 coord [[point_coord]]){float2 q=coord*2.-1.;float d=dot(q,q);if(d>1.)discard_fragment();float rim=smoothstep(.45,.95,d);float3 core=mix(float3(.78,.87,.93),float3(1.),max(0.,1.-length(q-float2(-.25,-.3))*1.6));return float4(mix(core,float3(.12,.20,.25),rim),1.);}
