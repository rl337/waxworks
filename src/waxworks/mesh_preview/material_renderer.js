/* GPU surface renderer; detached canvas composited into the offline inspector.
   No external dependencies. WebGL failure leaves the existing Canvas view usable. */
function createMaterialRenderer(data) {
  const surface=document.createElement('canvas');
  const gl=surface.getContext('webgl',{alpha:true,antialias:true,preserveDrawingBuffer:true});
  if(!gl) return null;
  const vertex=`
    attribute vec3 position; attribute vec3 normal; attribute vec2 uv; varying vec2 texCoord;
    uniform float yaw, pitch, offsetX, scale, centerY;
    uniform vec2 viewport;
    varying vec3 localPosition, viewNormal;
    vec3 rotate(vec3 v) {
      float x=v.x*cos(yaw)-v.y*sin(yaw), y=v.x*sin(yaw)+v.y*cos(yaw);
      return vec3(x,v.z*cos(pitch)+y*sin(pitch),y*cos(pitch)-v.z*sin(pitch));
    }
    void main(){
      texCoord=uv; localPosition=position; viewNormal=rotate(normal);
      vec3 p=rotate(position+vec3(offsetX,0.,0.));
      gl_Position=vec4(p.x*scale*2./viewport.x,
        1.-2.*centerY/viewport.y+p.y*scale*2./viewport.y,p.z*.05,1.);
    }`;
  const fragment=`
    precision highp float;
    varying vec3 localPosition, viewNormal;
    varying vec2 texCoord; uniform sampler2D roughnessMap,albedoMap; uniform float hasAlbedo;
    uniform vec3 baseColor;
    uniform float roughness, metallic, ior, bump, textureScale, textureDetail,
                  textureRoughness, textureDistortion, textured, section, lightAngle,
                  worldStrength, exposure, transmission;
    void main(){
      if(section>.5&&localPosition.y<0.) discard;
      vec3 N=normalize(viewNormal);
      vec3 V=vec3(0,0,-1); if(dot(N,V)<0.)N=-N;
      vec3 L=normalize(vec3(cos(lightAngle)*.8,.85,-.65+sin(lightAngle)*.3));
      vec3 H=normalize(L+V);
      float NoL=max(dot(N,L),0.),NoV=max(dot(N,V),0.);
      float rough=clamp(roughness*mix(1.,texture2D(roughnessMap,texCoord).g,textured),.045,.95);
      vec3 base=mix(baseColor,pow(texture2D(albedoMap,texCoord).rgb,vec3(2.2)),hasAlbedo);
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
      // Sorted-surface approximation; premultiplied alpha for Canvas compositing.
      // Retain Fresnel edges while allowing the inspection background through.
      float opacity=1.-transmission*(1.-F.r);
      gl_FragColor=vec4(pow(max(color,vec3(0.)),vec3(1./2.2))*opacity,opacity);
    }`;
  function shader(kind,source){const s=gl.createShader(kind);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
  const program=gl.createProgram();
  try{gl.attachShader(program,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));}
  catch(e){console.warn('Material preview unavailable; using geometry view:',e.message);return null;}
  const uniforms=Object.fromEntries(['yaw','pitch','offsetX','scale','centerY','viewport','baseColor','roughness','metallic','ior','bump','textureScale','textureDetail','textureRoughness','textureDistortion','textured','section','lightAngle','worldStrength','exposure','transmission','hasAlbedo'].map(k=>[k,gl.getUniformLocation(program,k)]));
  const uvLocation=gl.getAttribLocation(program,'uv');
  const mapLocation=gl.getUniformLocation(program,'roughnessMap');
  const maps=new Map(),albedos=new Map();
  const albedoLocation=gl.getUniformLocation(program,"albedoMap");
  for(const material of data.look.shaders){
    const tile=material.baked_roughness, map=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,map);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,tile.size,tile.size,0,gl.RGB,gl.UNSIGNED_BYTE,new Uint8Array(tile.pixels));
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.REPEAT);
    maps.set(material.material_name,map);
    const color=material.baked_albedo||{size:1,pixels:[255,255,255]},albedo=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,albedo);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,color.size,color.size,0,gl.RGB,gl.UNSIGNED_BYTE,new Uint8Array(color.pixels));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);albedos.set(material.material_name,albedo);
  }
  const pos=gl.getAttribLocation(program,'position'),norm=gl.getAttribLocation(program,'normal');
  const buffers=new WeakMap(),materials=Object.fromEntries(data.look.shaders.map(m=>[m.material_name,m]));
  const textures=Object.fromEntries(data.look.textures.map(t=>[t.texture_id,t.parameters]));
  // A UV belongs to a triangle corner, so store three distinct corners per face.
  // Only the element order changes when the camera rotates around a glass mesh.
  function upload(mesh, transparent) {
    const normals=mesh.vertices.map(()=>[0,0,0]);
    for(const t of mesh.triangles){const [a,b,c]=t.map(i=>mesh.vertices[i]);const u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];for(const i of t)for(let k=0;k<3;k++)normals[i][k]+=n[k];}
    for(const n of normals){let d=Math.hypot(...n)||1;for(let k=0;k<3;k++)n[k]/=d;}
    if(mesh.corner_normals && (mesh.corner_normals.length!==3*mesh.triangles.length || mesh.corner_normals.some(n=>n.length!==3 || !n.every(Number.isFinite) || Math.abs(Math.hypot(...n)-1)>1e-6)))throw Error('Invalid explicit corner normals');
    const count=mesh.triangles.length*3;
    const vertices=new Float32Array(count*8);
    mesh.triangles.forEach((t,f)=>t.forEach((i,j)=>{
      const corner=3*f+j;
      vertices.set(mesh.vertices[i],8*corner);
      vertices.set(mesh.corner_normals?mesh.corner_normals[corner]:normals[i],8*corner+3);
      vertices.set(mesh.uvs[corner],8*corner+6);
    }));
    const item={buffer:gl.createBuffer(),count};
    gl.bindBuffer(gl.ARRAY_BUFFER,item.buffer);
    gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
    if(transparent){
      const small=count<=65536;
      if(data.indexedTransparency!==false && (small || gl.getExtension('OES_element_index_uint'))){
        item.indices=gl.createBuffer();
        item.type=small?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT;
        item.order=small?new Uint16Array(count):new Uint32Array(count);
      } else {
        item.vertices=vertices;
        item.sorted=new Float32Array(vertices.length);
      }
    }
    buffers.set(mesh,item);
    return item;
  }
  function buffer(mesh,yaw,pitch,transparent){
    const item=buffers.get(mesh)||upload(mesh,transparent);
    if(!transparent || (item.yaw===yaw && item.pitch===pitch))return item;
    const depth=v=>(v[0]*Math.sin(yaw)+v[1]*Math.cos(yaw))*Math.cos(pitch)-v[2]*Math.sin(pitch);
    const faces=mesh.triangles.map((t,i)=>({i,z:t.reduce((sum,j)=>sum+depth(mesh.vertices[j]),0)/3}));
    faces.sort((a,b)=>b.z-a.z);
    if(item.indices){
      faces.forEach(({i},f)=>{
        for(let j=0;j<3;j++)item.order[3*f+j]=3*i+j;
      });
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,item.indices);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,item.order,gl.DYNAMIC_DRAW);
    } else {
      faces.forEach(({i},f)=>item.sorted.set(item.vertices.subarray(24*i,24*i+24),24*f));
      gl.bindBuffer(gl.ARRAY_BUFFER,item.buffer);
      gl.bufferData(gl.ARRAY_BUFFER,item.sorted,gl.DYNAMIC_DRAW);
    }
    item.yaw=yaw;item.pitch=pitch;
    return item;
  }
  return {draw(ctx,placed,W,H,dpr,scale,cy,yaw,pitch,cut,textured,roughnessScale,lightAngle){
    surface.width=Math.round(W*dpr);surface.height=Math.round(H*dpr);gl.viewport(0,0,surface.width,surface.height);
    gl.depthMask(true);gl.disable(gl.BLEND);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.useProgram(program);
    function one(k,v){gl.uniform1f(uniforms[k],v);}
    one('yaw',yaw);one('pitch',pitch);one('scale',scale);one('centerY',cy);one('section',cut?1:0);one('textured',textured?1:0);one('lightAngle',lightAngle);
    one('worldStrength',data.look.world.parameters.strength);one('exposure',data.look.world.parameters.exposure);
    gl.uniform2f(uniforms.viewport,W,H);
    const draws=placed.flatMap(item=>item.asset.meshes.map(mesh=>({x:item.x,mesh,
      transparent:(materials[mesh.role].parameters.transmission||0)>0,
      depth:mesh.vertices.reduce((sum,v)=>sum+((v[0]+item.x)*Math.sin(yaw)+v[1]*Math.cos(yaw))*Math.cos(pitch)-v[2]*Math.sin(pitch),0)/mesh.vertices.length})));
    draws.sort((a,b)=>Number(a.transparent)-Number(b.transparent)||(a.transparent?b.depth-a.depth:0));
    for(const item of draws){one('offsetX',item.x);const mesh=item.mesh;
      if(item.transparent){gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);}
      else {gl.disable(gl.BLEND);gl.depthMask(true);}
      const material=materials[mesh.role],m=material.parameters,t=textures[material.texture_id]||{};
      gl.uniform3f(uniforms.baseColor,m.base_r,m.base_g,m.base_b);
      one('roughness',m.roughness*roughnessScale);one('metallic',m.metallic);one('ior',m.ior);one('bump',m.bump);one('transmission',m.transmission||0);
      one('textureScale',t.scale||1);one('textureDetail',t.detail||0);one('textureRoughness',t.noise_roughness||0);one('textureDistortion',t.distortion||0);
      const b=buffer(mesh,yaw,pitch,item.transparent);gl.bindBuffer(gl.ARRAY_BUFFER,b.buffer);gl.enableVertexAttribArray(pos);gl.enableVertexAttribArray(norm);gl.vertexAttribPointer(pos,3,gl.FLOAT,false,32,0);gl.vertexAttribPointer(norm,3,gl.FLOAT,false,32,12);gl.enableVertexAttribArray(uvLocation);gl.vertexAttribPointer(uvLocation,2,gl.FLOAT,false,32,24);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,maps.get(mesh.role));gl.uniform1i(mapLocation,0);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,albedos.get(mesh.role));gl.uniform1i(albedoLocation,1);one("hasAlbedo",material.baked_albedo?1:0);
      if(b.indices){
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,b.indices);
        gl.drawElements(gl.TRIANGLES,b.count,b.type,0);
      } else gl.drawArrays(gl.TRIANGLES,0,b.count);
    }
    gl.depthMask(true);gl.disable(gl.BLEND);
    ctx.drawImage(surface,0,0,W,H);
  }};
}
