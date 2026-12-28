precision highp float;
varying vec2 uv;
uniform float time,kind;
uniform sampler2D caustics,labelMap;
uniform vec2 resolution;
uniform vec3 absorption;
uniform float labelEnabled, mouthView;
uniform vec4 shape; // radius, height, shoulder start, shoulder end
uniform vec3 finish; // neck base radius, finish height, label height
float sphere(vec3 p,vec3 c,float r){return length(p-c)-r;}
float cylinder(vec3 p,float r,float h){vec2 d=abs(vec2(length(p.xy),p.z))-vec2(r,h);return min(max(d.x,d.y),0.)+length(max(d,0.));}
// Continuous profile shared with the CPU light-path study.
float bottle(vec3 q){
 float h=q.x+shape.y*.4,heel=smoothstep(0.,shape.y*.035,h);
 float shoulder=smoothstep(shape.z,shape.w,h);
 float radius=shape.x*(.87+.13*heel)-(shape.x-finish.x)*shoulder;
 float taper=smoothstep(shape.w,shape.y-finish.y,h);
 radius-=(finish.x-.0115)*taper;
 float depth=(shape.y-h)/finish.y;
 if(depth>=0.&&depth<=1.){
  if(depth<.06)radius=mix(.012,.0133,smoothstep(0.,.06,depth));
  else if(depth<.17)radius=.0133;
  else if(depth<.24)radius=mix(.0133,.0125,smoothstep(.17,.24,depth));
  else if(depth<.78)radius=mix(.0125,.0141,smoothstep(.24,.78,depth));
  else if(depth<.91)radius=.0141;
  else radius=mix(.0141,.0115,smoothstep(.91,1.,depth));
 }
 float rho=length(vec2(q.y,q.z-shape.x));
 float bore=depth<=1.?.009:min(radius-.002,.009+(radius-.002-.009)*smoothstep(0.,1.,depth-1.));
 float outer=max(rho-radius,max(-h,h-shape.y)),inner=max(rho-bore,.004-h);float blend=clamp(.5+.5*(outer+inner)/.00035,0.,1.);return mix(-inner,outer,blend)+.00035*blend*(1.-blend);
}
bool labelAt(vec3 q){float h=q.x+shape.y*.4,a=atan(q.z-shape.x,q.y);float delta=atan(sin(a-3.14159265),cos(a-3.14159265));return labelEnabled>.5&&h>.020&&h<.020+finish.z&&abs(delta)<.8&&length(vec2(q.y,q.z-shape.x))>shape.x-.001;}
vec2 labelUV(vec3 q){float a=atan(q.z-shape.x,q.y);float delta=atan(sin(a-3.14159265),cos(a-3.14159265));return vec2(.5+delta/1.6,(q.x+shape.y*.4-.020)/finish.z);}
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);}
float tin(vec3 q){vec3 p=q-vec3(0,0,.052);float outer=cylinder(p,.045,.05);float inner=max(length(q.xy)-.0435,.004-q.z);float shell=max(outer,-inner);float rim=length(vec2(length(q.xy)-.0445,q.z-.102))-.0015;return min(shell,rim);}
float hitZ(){return kind<.5?shape.x*2.:.004;}
float dropZ(){float fall=sqrt(2.*(.23-hitZ())/9.81);float release=2.-fall;float dt=max(0.,time-release);return .23-4.905*dt*dt;}
float tanhLocal(float x){return x/sqrt(1.+x*x);}
// Water film follows the signed bottle surface; footprint uses arc length.
float water(vec3 p){
 float fall=sqrt(2.*(.23-hitZ())/9.81),release=2.-fall;
 if(time<2.){
  if(time<=.05)return 1.;
  float rad=.0028*pow(clamp(time/release,.03,1.),.333333);
  return sphere(p,vec3(0,0,dropZ()+rad),rad);
 }
 float dt=time-2.;
 // Rapid spread, modest recoil, then a pinned footprint. Artistic timing,
 // informed by wetting studies; this is not a fluid solver.
 float spread=1.-exp(-dt/ .025);
 float recoil=smoothstep(.055,.22,dt);
 float rad=.0028+.0055*spread-.0012*recoil;
 float runoff=kind<.5?smoothstep(.18,1.8,dt):0.;
 float arc=kind<.5?atan(p.y,p.z-shape.x)*shape.x:p.y;
 vec2 local=vec2(p.x,arc+.009*runoff);
 // Smooth skew gives a rounded head and narrowing tail, without scallops.
 float skew=1.+.16*tanhLocal(local.y/rad);
 vec2 axes=vec2(rad*.94*skew,rad*(1.04+.55*runoff));
 float rho=length(local/axes);
 float footprint=(rho-1.)*min(axes.x,axes.y);
 // Parabolic cap has a rounded centre, unlike the old flat-topped puck.
 // Height decreases as footprint spreads, approximately preserving volume.
 float height=.0012*pow(.0071/rad,2.)/(1.+.55*runoff);
 float thickness=height*max(0.,1.-rho*rho);
 float surface=kind<.5?bottle(p):p.z-hitZ();
 float film=max(max(surface-thickness,-surface),footprint);
 if(kind<.5)film=max(film,shape.x-p.z);
 float result=film;
 // Unequal ballistic ejecta, fading by shrinking rather than popping off.
 for(int j=0;j<5;j++){
  float fj=float(j),a=fj*2.399963+.3;
  float life=.045+.009*fj;
  if(dt<life){
   float speed=.04+.012*fj;
   vec3 c=vec3(cos(a)*speed*dt,sin(a)*speed*dt,hitZ()+.001+.24*dt-4.905*dt*dt);
   float size=.00055*(1.-smoothstep(life*.55,life,dt));
   result=min(result,sphere(p,c,max(size,.000001)));
  }
 }
 return result;
}
vec2 scene(vec3 p){
 vec2 s=vec2(p.z,0.);float obj=kind<.5?bottle(p):tin(p);
 if(obj<s.x)s=vec2(obj,kind<.5?1.:2.);
 float w=water(p);if(w<s.x)s=vec2(w,3.);
 return s;
}
float surfaceDistance(vec3 p,float material){
 if(material==1.)return bottle(p);
 if(material==2.)return tin(p);
 if(material==3.)return water(p);
 return p.z;
}
vec3 normal(vec3 p,float material){
 vec2 e=vec2(.000004,0);
 return normalize(vec3(surfaceDistance(p+e.xyy,material)-surfaceDistance(p-e.xyy,material),surfaceDistance(p+e.yxy,material)-surfaceDistance(p-e.yxy,material),surfaceDistance(p+e.yyx,material)-surfaceDistance(p-e.yyx,material)));
}
float mediumIOR(vec3 p){
 if(kind<.5&&bottle(p)<0.)return 1.5;
 if(water(p)<0.)return 1.333;
 return 1.;
}
// Broad cave entrance and smaller reflected sky strip define curved glass.
vec3 sky(vec3 d){
 float opening=pow(max(0.,dot(d,normalize(vec3(-.3,-.55,1.)))),10.);
 float strip=pow(max(0.,dot(d,normalize(vec3(.2,.8,.55)))),55.);
 return mix(vec3(.018,.024,.028),vec3(.085,.11,.14),clamp(d.z,0.,1.))+vec3(2.8,3.0,3.1)*opening+vec3(.7,.82,1.)*strip;
}
float visibility(vec3 q,vec3 l){float shadow=1.,st=.001;for(int i=0;i<60;i++){float dd=scene(q+l*st).x;shadow=min(shadow,14.*max(dd,0.)/st);st+=clamp(abs(dd)*.5,.0008,.025);}return clamp(shadow,0.,1.);}
vec3 ray(vec3 o,vec3 d){
 vec3 col=vec3(0),power=vec3(1);
 for(int bounce=0;bounce<12;bounce++){
  float t=.000025;vec2 h=vec2(1.,0.);
  for(int i=0;i<360;i++){h=scene(o+d*t);if(abs(h.x)<.000004||t>1.5)break;t+=max(.000002,abs(h.x)*.5);}
  if(t>1.5||abs(h.x)>.00001){col+=power*sky(d);break;}
  vec3 q=o+d*t,n=normal(q,h.y),l=normalize(vec3(-.3,-.55,1.));
  if(kind<.5&&bottle(o)<0.)power*=exp(-absorption*t);
  if(h.y==1.&&labelAt(q)){
   vec3 paper=pow(texture2D(labelMap,labelUV(q)).rgb,vec3(2.2));
   col+=power*paper*(.22+1.25*max(0.,dot(n,l)));break;
  }
  if(h.y==1.||h.y==3.){
   float fromIOR=mediumIOR(q-d*.000025),toIOR=mediumIOR(q+d*.000025);
   bool enter=dot(d,n)<0.;vec3 nn=enter?n:-n;
   float f0=pow((fromIOR-toIOR)/(fromIOR+toIOR),2.),F=f0+(1.-f0)*pow(1.-max(0.,-dot(d,nn)),5.);
   vec3 next=refract(d,nn,fromIOR/toIOR);
   // Total internal reflection keeps all remaining throughput.
   if(dot(next,next)<.01)next=reflect(d,nn);
   else{col+=power*F*sky(reflect(d,nn));power*=1.-F;}
   d=normalize(next);o=q+d*.000025;if(bounce==11)col+=power*sky(d);continue;
  }
  float shadow=visibility(q+n*.0001,l);
  if(h.y==2.){
   float grain=.97+.03*noise(vec2(q.z*1800.,atan(q.y,q.x)*30.));
   float spec=pow(max(0.,dot(reflect(-l,n),-d)),80.);
   col+=power*(vec3(.32,.37,.4)*(.18+.7*max(0.,dot(n,l))*shadow)*grain+sky(reflect(d,n))*.45+spec*shadow);
  }else{
   float grain=.58+.22*noise(q.xy*35.)+.13*noise(q.xy*230.)+.07*noise(q.xy*1300.);
   vec3 stone=mix(vec3(.11,.13,.135),vec3(.25,.245,.22),grain);
   vec2 st=q.xy/vec2(.48,.36)+.5;
   vec3 flux=texture2D(caustics,st).rgb*5.*step(0.,st.x)*step(st.x,1.)*step(0.,st.y)*step(st.y,1.);
   if(kind>.5)flux=vec3(0);
   float contact=kind<.5?clamp(abs(bottle(q+vec3(0,0,.001)))*40.,.25,1.):1.;
   col+=power*stone*(.22*contact+1.5*max(0.,dot(n,l))*shadow+flux*1.3);
  }
  break;
 }
 return col;
}
void main(){
 vec3 eye=kind<.5?vec3(.18,-.31,.195):vec3(.07,-.10,.36);
 vec3 target=kind<.5?vec3(.015,0,.052):vec3(0,0,.035);
 if(kind<.5&&mouthView>.5){target=vec3(shape.y*.6-.009,0,shape.x);eye=target+vec3(.075,-.065,.045);}
 vec3 f=normalize(target-eye),r=normalize(cross(f,vec3(0,0,1))),u=cross(r,f),c=vec3(0);
 for(int sx=0;sx<2;sx++){for(int sy=0;sy<2;sy++){
  vec2 sampleUV=uv+vec2((float(sx)-.5)/resolution.x,(float(sy)-.5)/resolution.y);
  c+=ray(eye,normalize(f+sampleUV.x*.40*r+sampleUV.y*.225*u))*.25;
 }}
 c=c/(1.+c);gl_FragColor=vec4(pow(c,vec3(1./2.2)),1.);
}
