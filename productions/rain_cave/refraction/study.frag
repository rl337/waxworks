precision highp float;
uniform vec2 resolution;
uniform float frame,fill,solid,colour,imperfections,diagnostic,quality;
uniform vec3 glassSigma,waterSigma;
uniform float glassIor,waterIor;
float seed;
float rand(){seed=fract(sin(seed*127.1+311.7)*43758.5453);return seed;}
float radius(float h){
 float r=.0302*(.87+.13*smoothstep(0.,.2265*.035,h))-(.0302-.017)*smoothstep(.113,.165,h);
 r-=(.017-.0115)*smoothstep(.165,.2085,h);
 float d=(.2265-h)/.018;
 if(d>=0.&&d<=1.){
 if(d<.06)r=mix(.012,.0133,smoothstep(0.,.06,d));
 else if(d<.17)r=.0133;
 else if(d<.24)r=mix(.0133,.0125,smoothstep(.17,.24,d));
 else if(d<.78)r=mix(.0125,.0141,smoothstep(.24,.78,d));
 else if(d<.91)r=.0141;
 else r=mix(.0141,.0115,smoothstep(.91,1.,d));}
 return r;
}
float cavity(vec3 p){float r=radius(p.z),d=(.2265-p.z)/.018;
 float bore=d<=1.?.009:min(r-.002,.009+(r-.002-.009)*smoothstep(0.,1.,d-1.));
 return max(length(p.xy)-bore,.004-p.z);}
// Twenty-five micrometre mould waviness: outer wall only, preserving the cavity.
float waviness(vec3 p){float a=atan(p.y,p.x);return imperfections*.000025*sin(7.*a+83.*p.z)*sin(131.*p.z+2.*a);}
float glass(vec3 p){float outer=max(length(p.xy)-radius(p.z)-waviness(p),max(-p.z,p.z-.2265));return solid>.5?outer:max(outer,-cavity(p));}
float water(vec3 p){return max(cavity(p),p.z-(.004+fill*.2225));}
float medium(vec3 p){if(glass(p)<0.)return 1.;if(solid<.5&&fill>0.&&water(p)<0.)return 2.;return 0.;}
float field(vec3 p,float k){return k<.5?glass(p):water(p);}
vec3 normal(vec3 p,float k){vec2 e=vec2(.000005,0);return normalize(vec3(field(p+e.xyy,k)-field(p-e.xyy,k),field(p+e.yxy,k)-field(p-e.yxy,k),field(p+e.yyx,k)-field(p-e.yyx,k)));}
float ior(float m){return m<.5?1.0003:(m<1.5?glassIor:waterIor);}
vec3 absorption(float m){return m<.5?vec3(0.):(m>1.5?waterSigma:glassSigma);}

vec3 environment(vec3 p,vec3 d){
 float tf=d.z<-.0001?-p.z/d.z:100.;
 float tb=d.y>.0001?(.22-p.y)/d.y:100.;
 if(min(tf,tb)>0.&&min(tf,tb)<2.){vec3 q=p+d*min(tf,tb);vec2 grid=tf<tb?q.xy:q.xz;
 float check=mod(floor(grid.x/.025)+floor(grid.y/.025),2.);
 return mix(vec3(.07,.09,.12),vec3(.65,.64,.59),check)*(tf<tb?.65:1.);}
 vec3 c=mix(vec3(.025),vec3(.32,.40,.50),smoothstep(-.2,.8,d.z));
 // Broad studio strips provide reflection landmarks around the curved shell.
 if(d.x>.3&&d.y<.15&&abs(d.z-.25)<.5)c=vec3(3.5,3.8,4.);
 if(d.x<-.6&&abs(d.z)<.65)c=vec3(1.8,1.45,1.1);
 return c;
}
void main(){
 seed=dot(gl_FragCoord.xy,vec2(.123,.743))+frame*.173;
 vec2 uv=(gl_FragCoord.xy+vec2(rand(),rand())-.5-.5*resolution)/resolution.y;
 vec3 ro=vec3(.075,-.46,.19),target=vec3(0,0,.113);
 vec3 fw=normalize(target-ro),rt=normalize(cross(fw,vec3(0,0,1))),up=cross(rt,fw);
 vec3 rd=normalize(fw+(.58*uv.x)*rt+(.58*uv.y)*up),weight=vec3(1),result=vec3(0);
 float med=0.,glassDistance=0.,eventCount=0.;float failure=0.;
 // Restrict expensive interface searches to the bottle bounding box.
 vec3 inv=1./rd,ta=(vec3(-.032,-.032,-.0001)-ro)*inv,tb=(vec3(.032,.032,.227)-ro)*inv;
 vec3 lo=min(ta,tb),hi=max(ta,tb);
 float entry=max(lo.x,max(lo.y,lo.z)),leave=min(hi.x,min(hi.y,hi.z));
 if(leave>max(entry,0.))ro+=rd*max(0.,entry-.0001);
 for(int bounce=0;bounce<48;bounce++){
  if(float(bounce)>=(quality>.5?48.:12.)){failure=2.;break;}
  float travel=0.,k=0.;bool hit=false,escaped=false;
  float tolerance=quality>.5?.000002:.000008;
  float offset=quality>.5?.000008:.000032;
  for(int step=0;step<640;step++){
   vec3 p=ro+rd*travel;float dg=abs(glass(p)),dw=solid<.5&&fill>0.?abs(water(p)):100.;
   float dist=min(dg,dw);k=dw<dg?1.:0.;
   if(dist<tolerance){hit=true;break;}
   travel+=max(tolerance*.25,dist*(p.z>.20?.35:.65));
   // Outside the box and pointing away: the ray has truly escaped.
   vec3 q=ro+rd*travel;
   if((abs(q.x)>.033&&q.x*rd.x>0.)||(abs(q.y)>.033&&q.y*rd.y>0.)||(q.z>.228&&rd.z>0.)||(q.z<-.001&&rd.z<0.)){escaped=true;break;}
  }
  if(med>.5&&med<1.5)glassDistance+=travel;
  weight*=dielectricTransmission(absorption(med),travel);
  if(!hit){if(escaped){result=weight*environment(ro,rd);}else{failure=1.;}break;}
  eventCount+=1.;
  vec3 p=ro+rd*travel,n=normal(p,k);if(dot(n,rd)>0.)n=-n;
  // Offset across the geometric normal, not along a grazing ray.
  float next=medium(p-n*offset),a=ior(med),b=ior(next);
  // Numerical grazing contacts with no medium change simply continue.
  if(abs(next-med)<.1){ro=p+rd*offset*2.;continue;}
  float ci=clamp(-dot(n,rd),0.,1.),eta=a/b,ct2=1.-eta*eta*(1.-ci*ci);
  float fres=1.;vec3 transmitted=vec3(0);
  if(ct2>0.){float ct=sqrt(ct2);float rs=(a*ci-b*ct)/(a*ci+b*ct),rp=(b*ci-a*ct)/(b*ci+a*ct);fres=dielectricFresnel(ci,a,b);transmitted=refract(rd,n,eta);}
  if(rand()<fres){rd=reflect(rd,n);ro=p+n*offset;}
  else{rd=transmitted;med=next;ro=p-n*offset;}
  if(bounce==47)failure=2.;
 }
 if(diagnostic>.5&&diagnostic<1.5)result=vec3(glassDistance/.02); // white = 20 mm through glass
 if(diagnostic>1.5&&diagnostic<2.5)result=vec3(eventCount/12.);
 if(diagnostic>2.5)result=failure>1.5?vec3(1.,1.,0.):(failure>.5?vec3(1.,0.,1.):vec3(0.));
 // Accumulate linear radiance; display encoding occurs in a separate pass.
 gl_FragColor=vec4(result,1.);
}
