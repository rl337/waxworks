attribute vec3 p,n,colour;
attribute vec4 material,motion;
uniform sampler2D plantMotion;
uniform vec2 plantTextureSize;
uniform vec3 eye,right,up,forward;
uniform float lens,focusDistance;
uniform vec2 apertureOffset,pixelJitter;
varying vec3 N,Q,C;
varying vec4 M;
void main(){
 vec3 point=p,normal=n;
 if(motion.w>.5){
  float index=motion.w-1.;
  vec2 uv=(vec2(mod(index,plantTextureSize.x),floor(index/plantTextureSize.x))+.5)/plantTextureSize;
  vec4 data=texture2D(plantMotion,uv);
  vec2 angle=data.xy*1.8-.9;float height=max(.025,data.z*1.5);
  float along=clamp((p.z-motion.z)/height,0.,1.);
  vec3 displacement=vec3(angle,sqrt(max(.01,1.-dot(angle,angle)))-1.)*height;
  point+=displacement*along*along;
  normal=normalize(vec3(n.xy,n.z-dot(n.xy,angle)*2.*along));
 }
 vec3 q=point-eye;float z=dot(q,forward),fx=lens/18.;
 vec2 xy=vec2(dot(q,right),dot(q,up))+apertureOffset*(z/max(focusDistance,.1)-1.);
 gl_Position=vec4(xy.x*fx,xy.y*fx*1.7777778,1.00002*z-.0200002,z);
 gl_Position.xy+=pixelJitter*gl_Position.w;
 N=normal;Q=point;C=colour;M=material;
}
