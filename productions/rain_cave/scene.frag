precision highp float;
varying vec3 N,Q,C;varying vec4 M;
uniform vec3 eye;
uniform float wetness,time,sampleWeight,rainRate;
uniform sampler2D plantMotion;
uniform vec2 plantTextureSize;
uniform sampler2D shadowMap,sceneBehind;
uniform samplerCube environmentMap;
uniform float surfacePass,lens,linearOutput;
uniform vec2 apertureOffset;
uniform vec2 renderSize;
uniform vec3 right,up,forward;
// Art-directed preview controls; IOR remains the material property.
const float glassTransmissionScale=.90;
const float ambientStrength=.35;
const float directionalStrength=2.1;
float noise(vec3 p){return .5+.25*sin(p.x*17.+p.y*23.+p.z*7.)*sin(p.y*31.-p.x*11.)+.15*sin(p.x*83.+p.z*71.)*sin(p.y*97.);}
float hashGround(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float groundNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hashGround(i),hashGround(i+vec2(1,0)),f.x),mix(hashGround(i+vec2(0,1)),hashGround(i+vec2(1,1)),f.x),f.y);}
float earthHeight(vec2 p){return groundNoise(p*18.)*.003+groundNoise(p*65.)*.0007;}
vec3 light=vec3(-.365148,-.182574,.912871);
// Authored cloud envelope leads the rainfall; wetness retains its causal history.
float cloudCover(){return mix(.28,1.,smoothstep(0.,18.,time))*(1.-smoothstep(188.,216.,time));}
float cloudVisibility(vec3 p){
 float cover=cloudCover();
 float pattern=.65*groundNoise(p.xy*.32+vec2(-time*.11,time*.035))+.35*groundNoise(p.xy*.75+vec2(-time*.16,time*.05));
 float opening=smoothstep(cover-.10,cover+.14,pattern);
 return mix(.10,1.,opening);
}
float groundWet(vec3 p){
 vec2 cell=floor(clamp((p.xy+6.)/12.,0.,.999)*64.);
 float index=cell.y*64.+cell.x;
 return texture2D(plantMotion,(vec2(mod(index,128.),floor(index/128.))+.5)/plantTextureSize).a;
}
float visibility(vec3 point){
 vec3 r=normalize(cross(-light,vec3(0,0,1))),u=cross(r,-light);
 vec3 q=point-vec3(-4,-2,10);
 vec2 uv=vec2(dot(q,r),dot(q,u))/16.+.5;
 float d=dot(q,-light)/25.;
 if(min(uv.x,uv.y)<0.||max(uv.x,uv.y)>1.)return 1.;
 float s=0.;
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
 vec4 stored=texture2D(shadowMap,uv+vec2(float(x),float(y))/2048.);float dep=stored.r+stored.g/255.;
 s+=d-.00035<dep?1.:.18;}
 return s/9.;
}
vec3 outputColour(vec3 radiance){return linearOutput>.5?radiance:pow(radiance/(radiance+vec3(.7)),vec3(1./2.2));}
// SHARED_OPTICAL_KERNEL
void main(){
 bool glass=M.z>3.5&&M.z<4.5;
 vec3 paper;bool labelled=(glass||(M.z>1.5&&M.z<2.5))&&glassLabel(Q,paper);if(labelled)glass=false;
 if(surfacePass<.5&&glass)discard;
 if((surfacePass>.5&&surfacePass<1.5||surfacePass>2.5)&&!glass)discard;
 if(surfacePass>2.5){gl_FragColor=vec4(0.);return;}
 vec3 n=normalize(N);if(dot(n,eye-Q)<0.)n=-n;
 if(glass&&surfacePass<1.5){
  vec3 lensEye=eye+right*apertureOffset.x+up*apertureOffset.y;
  vec3 optical=traceGlassScene(lensEye,normalize(Q-lensEye));
  gl_FragColor=vec4(outputColour(optical),1.);return;
 }
 if(M.z>8.5){
  vec3 direction=normalize(Q-eye);
  float cloud=groundNoise(direction.xy*4.+direction.z*2.+vec2(-time*.025,time*.008));
  vec3 skyColour=mix(vec3(.37,.43,.46),vec3(.64,.68,.69),clamp(.45+.3*direction.z+.3*cloud,0.,1.));
  skyColour=mix(skyColour,vec3(.43,.47,.51)*( .92+.12*cloud),cloudCover());
  gl_FragColor=vec4((linearOutput>.5?pow(skyColour,vec3(2.2))*.7/max(vec3(.01),1.-pow(skyColour,vec3(2.2))):skyColour)*sampleWeight,sampleWeight);return;
 }
 vec3 base=labelled?paper:C;float rough=labelled?.9:M.x,metal=labelled?0.:M.y,kind=labelled?10.:M.z;
 float field=noise(Q),wet=wetness*M.w;
 if(kind>5.5&&kind<6.5){
  vec2 p=Q.xy;
  float broad=groundNoise(p*.7),silt=groundNoise(p*5.),grit=groundNoise(p*80.);
  float path=1.-smoothstep(.42,.85,abs(p.x-(.10+.16*sin(p.y*1.4))));
  float standing=(1.-smoothstep(.4,.8,abs(p.y)))*(1.-smoothstep(1.4,2.,abs(p.x)));
  float worn=max(path,standing);
  base=mix(vec3(.12,.105,.075),vec3(.25,.22,.165),broad*.65+silt*.35);
  base=mix(base,vec3(.20,.17,.12)*( .85+.25*silt),worn*.55);
  base*=.84+.30*grit;
  float e=.0015;
  vec2 gradient=vec2(earthHeight(p+vec2(e,0))-earthHeight(p-vec2(e,0)),earthHeight(p+vec2(0,e))-earthHeight(p-vec2(0,e)))/(2.*e);
  n=normalize(n-vec3(gradient*(1.-worn*.55),0));
  float coverage=groundWet(Q);
  float speckle=step(.001,coverage)*(1.-smoothstep(coverage*.85,coverage*.85+.045,groundNoise(Q.xy*260.)));
  wet=max(wet*.3,coverage);base*=1.-coverage*.52-speckle*.16;
 }else if(kind>6.5&&kind<8.5){
  base*=.75+.4*groundNoise(Q.xy*2.+Q.z);
 }else if(kind<.5){float pores=groundNoise(Q.xy*310.+Q.z*173.);base*=.72+.34*groundNoise(Q.xy*33.+Q.z*19.);base*=1.-.38*smoothstep(.72,.91,pores);n=normalize(n+(vec3(groundNoise(Q.yz*143.),groundNoise(Q.xz*137.),groundNoise(Q.xy*151.))-.5)*.14);float patch=groundNoise(Q.xy*8.+Q.z*5.);
 float uptake=smoothstep(patch*.32,patch*.32+.28,wet);
 base*=1.-uptake*.43;
 // Absorbed water darkens porous masonry without turning it into polished stone.
 rough=max(rough,.88);wet=uptake*.12;}
 else if(kind<1.5){float knot=length((Q.xy-vec2(-1.13,.94))*vec2(2.,16.));float grain=.78+.22*sin(Q.y*520.+sin(Q.x*7.)*2.+5.*exp(-knot*knot));float checks=smoothstep(.94,.995,sin(Q.y*890.+sin(Q.x*9.)))*smoothstep(.45,.7,groundNoise(Q.xy*vec2(5.,80.)));base*=grain*(.78+.34*field)*(1.-checks*.45);float absorb=smoothstep(groundNoise(Q.xy*vec2(2.,45.))*.3,.65,wet);
 base*=1.-absorb*.35;wet=absorb*.65;}
 else if(kind<2.5){float rust=smoothstep(.64,.85,noise(Q*3.));base=mix(base,vec3(.23,.065,.016),rust*.7);rough+=rust*.3;metal*=1.-rust;}
 else if(kind<3.5){
  float row=floor(Q.z/.075),joint=mod(Q.y+mod(row,2.)*.12,.24);
  float mortar=max(1.-smoothstep(.005,.010,joint),1.-smoothstep(.004,.008,mod(Q.z,.075)));
  base=mix(base*(.7+.6*field),vec3(.24,.23,.19),mortar*.8);
  base*=1.-(1.-smoothstep(.15,.65,Q.z))*.3; base*=1.-wet*.25;
 }else if(kind>4.5&&kind<5.5){n=normalize(n+vec3(.07*sin(Q.x*13.+time*.7),.04*cos(Q.y*17.-time*.6),0));wet=1.;}
 rough=mix(rough,max(.1,rough*.35),wet);
 vec3 v=normalize(eye+right*apertureOffset.x+up*apertureOffset.y-Q),h=normalize(v+light);
 float ndl=max(0.,dot(n,light)),ndh=max(0.,dot(n,h));
 float f=pow(1.-max(0.,dot(n,v)),5.);
 vec3 f0=mix(vec3(.04),base,metal),fres=f0+(1.-f0)*f;
 float power=mix(180.,5.,rough*rough);
 float spec=pow(ndh,power)*(power+2.)/24.;
 float shade=visibility(Q)*cloudVisibility(Q);
 vec3 sky=mix(ambientStrength,.52,cloudCover())*mix(vec3(.07,.085,.10),vec3(.33,.40,.47),n.z*.5+.5);
 vec3 transmission=vec3(1.);
 if(kind<3.5||(kind>5.5&&kind<6.5)){transmission=glassShadow(Q+n*.001,light);
 sky*=supportContact(Q)*mix(vec3(1.),glassShadow(Q+n*.001,normalize(vec3(-.15,-.25,1.))),.45);}
 vec3 col=base*(sky+directionalStrength*vec3(.95,.86,.70)*ndl*shade*transmission)*(1.-metal*.65)+fres*(directionalStrength*spec*shade*transmission+sky*.65);
 // Bottle body is an opaque material preview; true optics remain in glass study.
 if(kind>3.5&&kind<4.5)col+=fres*vec3(.4,.48,.55);
 float fog=1.-exp(-length(eye-Q)*.012);col=mix(col,vec3(.10,.13,.15),fog);
 gl_FragColor=vec4(outputColour(col)*sampleWeight,sampleWeight);
}
