/* GPU surface renderer; detached canvas composited into the offline inspector.
   No external dependencies. WebGL failure leaves the existing Canvas view usable. */
function createMaterialRenderer(data) {
  const surface=document.createElement('canvas');
  const gl=surface.getContext('webgl',{alpha:true,antialias:true,preserveDrawingBuffer:true});
  if(!gl) return null;
  const vertex=`
    attribute vec3 position; attribute vec3 normal;
    uniform float yaw, pitch, offsetX, scale, centerY;
    uniform vec2 viewport;
    varying vec3 localPosition, viewNormal;
    vec3 rotate(vec3 v) {
      float x=v.x*cos(yaw)-v.y*sin(yaw), y=v.x*sin(yaw)+v.y*cos(yaw);
      return vec3(x,v.z*cos(pitch)+y*sin(pitch),y*cos(pitch)-v.z*sin(pitch));
    }
    void main(){
      localPosition=position; viewNormal=rotate(normal);
      vec3 p=rotate(position+vec3(offsetX,0.,0.));
      gl_Position=vec4(p.x*scale*2./viewport.x,
        1.-2.*centerY/viewport.y+p.y*scale*2./viewport.y,p.z*.05,1.);
    }`;
  const fragment=`
    precision highp float;
    varying vec3 localPosition, viewNormal;
    uniform vec3 baseColor;
    uniform float roughness, metallic, ior, bump, textureScale, textureDetail,
                  textureRoughness, textureDistortion, textured, section, lightAngle,
                  worldStrength, exposure;
    float hash(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
    float noise(vec3 p){
      vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
      return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),
                     mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
                 mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),
                     mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);
    }
    void main(){
      if(section>.5&&localPosition.y<0.) discard;
      vec3 q=localPosition*textureScale;
      q+=textureDistortion*noise(q*.25);
      // Circumferential brushing on metals; isotropic grain on other surfaces.
      q*=mix(vec3(1.),vec3(.35,.35,16.),metallic);
      float grain=noise(q);
      grain=mix(grain,noise(q*2.7),clamp(textureDetail/8.,0.,.75)*textureRoughness);
      float strength=bump*textured;
      vec3 N=normalize(viewNormal+strength*.10*vec3(grain-.5,noise(q+vec3(4,2,0))-.5,0));
      vec3 V=vec3(0,0,-1); if(dot(N,V)<0.)N=-N;
      vec3 L=normalize(vec3(cos(lightAngle)*.8,.85,-.65+sin(lightAngle)*.3));
      vec3 H=normalize(L+V);
      float NoL=max(dot(N,L),0.),NoV=max(dot(N,V),0.);
      float rough=clamp(roughness+(grain-.5)*strength,.045,.95);
      vec3 base=baseColor*(1.+(grain-.5)*strength*1.4);
      float f0=pow((ior-1.)/(ior+1.),2.);
      vec3 F0=mix(vec3(f0),base,metallic);
      vec3 F=F0+(1.-F0)*pow(1.-NoV,5.);
      float exponent=max(2.,2./(rough*rough)-2.);
      float highlight=pow(max(dot(N,H),0.),exponent)*(1.5+1.5*(1.-rough));
      vec3 R=reflect(-V,N);
      float panel=exp(-pow((R.x+.48)/(.065+rough*.45),2.))*smoothstep(-.7,.3,R.y);
      float rim=exp(-pow((R.x-.78)/(.035+rough*.3),2.))*.65;
      vec3 diffuse=base*(worldStrength*.55+.75*NoL)*(1.-metallic*.85);
      vec3 reflected=F*(.18+panel*1.7+rim)+F0*highlight*2.5;
      vec3 color=(diffuse+reflected)*exp2(exposure);
      color=color/(1.+color*.45);
      gl_FragColor=vec4(pow(max(color,vec3(0.)),vec3(1./2.2)),1.);
    }`;
  function shader(kind,source){const s=gl.createShader(kind);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
  const program=gl.createProgram();
  try{gl.attachShader(program,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));}
  catch(e){console.warn('Material preview unavailable; using geometry view:',e.message);return null;}
  const uniforms=Object.fromEntries(['yaw','pitch','offsetX','scale','centerY','viewport','baseColor','roughness','metallic','ior','bump','textureScale','textureDetail','textureRoughness','textureDistortion','textured','section','lightAngle','worldStrength','exposure'].map(k=>[k,gl.getUniformLocation(program,k)]));
  const pos=gl.getAttribLocation(program,'position'),norm=gl.getAttribLocation(program,'normal');
  const buffers=new WeakMap(),materials=Object.fromEntries(data.look.shaders.map(m=>[m.material_name,m]));
  const textures=Object.fromEntries(data.look.textures.map(t=>[t.texture_id,t.parameters]));
  function buffer(mesh){
    if(buffers.has(mesh))return buffers.get(mesh);
    const normals=mesh.vertices.map(()=>[0,0,0]);
    for(const t of mesh.triangles){const [a,b,c]=t.map(i=>mesh.vertices[i]);const u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];for(const i of t)for(let k=0;k<3;k++)normals[i][k]+=n[k];}
    for(const n of normals){let d=Math.hypot(...n)||1;for(let k=0;k<3;k++)n[k]/=d;}
    const array=[];for(const t of mesh.triangles)for(const i of t)array.push(...mesh.vertices[i],...normals[i]);
    const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(array),gl.STATIC_DRAW);
    const result={buffer:b,count:array.length/6};buffers.set(mesh,result);return result;
  }
  return {draw(ctx,placed,W,H,dpr,scale,cy,yaw,pitch,cut,textured,roughnessScale,lightAngle){
    surface.width=Math.round(W*dpr);surface.height=Math.round(H*dpr);gl.viewport(0,0,surface.width,surface.height);
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.useProgram(program);
    function one(k,v){gl.uniform1f(uniforms[k],v);}
    one('yaw',yaw);one('pitch',pitch);one('scale',scale);one('centerY',cy);one('section',cut?1:0);one('textured',textured?1:0);one('lightAngle',lightAngle);
    one('worldStrength',data.look.world.parameters.strength);one('exposure',data.look.world.parameters.exposure);
    gl.uniform2f(uniforms.viewport,W,H);
    for(const item of placed){one('offsetX',item.x);for(const mesh of item.asset.meshes){
      const material=materials[mesh.role],m=material.parameters,t=textures[material.texture_id]||{};
      gl.uniform3f(uniforms.baseColor,m.base_r,m.base_g,m.base_b);
      one('roughness',m.roughness*roughnessScale);one('metallic',m.metallic);one('ior',m.ior);one('bump',m.bump);
      one('textureScale',t.scale||1);one('textureDetail',t.detail||0);one('textureRoughness',t.noise_roughness||0);one('textureDistortion',t.distortion||0);
      const b=buffer(mesh);gl.bindBuffer(gl.ARRAY_BUFFER,b.buffer);gl.enableVertexAttribArray(pos);gl.enableVertexAttribArray(norm);gl.vertexAttribPointer(pos,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(norm,3,gl.FLOAT,false,24,12);gl.drawArrays(gl.TRIANGLES,0,b.count);
    }}
    ctx.drawImage(surface,0,0,W,H);
  }};
}
