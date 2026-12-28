const canvas=document.querySelector('canvas'),gl=canvas.getContext('webgl'),status=document.querySelector('#status'),slider=document.querySelector('#time'),mode=document.querySelector('#mode');
if(!gl){status.textContent='WebGL is unavailable in this browser. Restart the in-app browser, then reload this preview.';throw Error('WebGL unavailable');}
function shader(type,s){const x=gl.createShader(type);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x;}
function program(v,f){const p=gl.createProgram();gl.attachShader(p,shader(gl.VERTEX_SHADER,v));gl.attachShader(p,shader(gl.FRAGMENT_SHADER,f));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
const rainVert=`attribute vec3 p,n;attribute float colour;uniform vec3 eye,right,up,forward;uniform vec2 apertureOffset,pixelJitter;uniform float focusDistance;uniform float lens;varying vec3 N,Q;varying float C;void main(){vec3 q=p-eye;float z=dot(q,forward);float fx=lens/18.;vec2 xy=vec2(dot(q,right),dot(q,up))+apertureOffset*(z/max(focusDistance,.1)-1.);gl_Position=vec4(xy.x*fx,xy.y*fx*1.7777778,1.00002*z-.0200002,z);gl_Position.xy+=pixelJitter*gl_Position.w;N=n;Q=p;C=colour;}`;
const oldFrag=`precision highp float;varying vec3 N,Q;varying float C;void main(){vec3 n=normalize(N);float lit=.24+.6*abs(dot(n,normalize(vec3(-.4,-.8,1.))));float shade=Q.y>0.?max(.3,1.-Q.y*.11):1.;gl_FragColor=vec4(vec3(C*lit*shade),1);}`;
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]),norm=a=>{let l=Math.hypot(...a);return a.map(x=>x/l)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
let plantMeta,plantFrames,plantTex,plantPixels,plantTextureHeight,windTrack,windIntegral,debrisMeta,debrisFrames,wetFrames,runoffSurfaces;
let reflectionMap,reflectionProgram,opticalData;
let weather=[],shadowTexture,apertureTarget,apertureTexture,behindTexture,compose,accumTarget,accumTexture,resolveLens;
let lensBatch=null,lensSample={offset:[0,0],jitter:[0,0],focus:1};
let shapes={},textures={},cues=[],rain,rainBuffer,rainSizeBuffer,cameras,count,wide,proof,bufs={},quad,playing=false,last=0;
function attr(p,name,b,size){let l=gl.getAttribLocation(p,name);if(l<0)return;gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,size,gl.FLOAT,false,0,0);}
function uniform(p,n,x){gl.uniform3fv(gl.getUniformLocation(p,n),x);}
function cameraAt(time){const frame=Math.max(0,Math.min(cameras.length-1,time*24)),a=Math.floor(frame),b=Math.min(cameras.length-1,a+1),u=frame-a,A=cameras[a],B=cameras[b];return {...A,eye:A.eye.map((x,k)=>x*(1-u)+B.eye[k]*u),target:A.target.map((x,k)=>x*(1-u)+B.target[k]*u),lens:A.lens*(1-u)+B.lens*u,focus_distance_m:1/((1-u)/A.focus_distance_m+u/B.focus_distance_m),aperture_f_number:A.aperture_f_number*(1-u)+B.aperture_f_number*u};}
function temporalSample(i){let value=0,weight=1/3;while(i>0){value+=(i%3)*weight;i=Math.floor(i/3);weight/=3;}return value;}
// Deterministic stratified aperture, independently shuffled film and shutter dimensions.
const opticalPatterns=new Map();
function opticalPattern(count){
 if(opticalPatterns.has(count))return opticalPatterns.get(count);
 let state=0x56a17c93;const random=()=>{state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)/4294967296;};
 const permutation=()=>{const a=Array.from({length:count},(_,i)=>i);for(let i=count-1;i>0;i--){const j=Math.floor(random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
 const order=permutation(),px=permutation(),py=permutation(),shutter=permutation();
 const rows=2**Math.floor(Math.log2(count)/2),cols=count/rows;
 const points=order.map((cell,i)=>{
  const x=2*((cell%cols+random())/cols)-1,y=2*((Math.floor(cell/cols)+random())/rows)-1;
  let r=0,a=0;if(x!==0||y!==0){if(Math.abs(x)>Math.abs(y)){r=x;a=Math.PI/4*y/x;}else{r=y;a=Math.PI/2-Math.PI/4*x/y;}}
  return {disk:[r*Math.cos(a),r*Math.sin(a)],pixel:[(px[i]+random())/count-.5,(py[i]+random())/count-.5],time:(shutter[i]+random())/count};
 });opticalPatterns.set(count,points);return points;
}
function draw(){if(!wide)return;let t=+slider.value;document.querySelector('#seconds').value=t.toFixed(3);gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(0,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);for(let i=0;i<8;i++)gl.disableVertexAttribArray(i);
if(mode.value==='wide'){updatePlantMotion(t);gl.enable(gl.DEPTH_TEST);gl.useProgram(wide);const c=cameras[Math.min(5184,Math.round(t*24))],f=norm(sub(c.target,c.eye)),r=norm(cross(f,[0,0,1])),u=cross(r,f);for(const [n,v] of Object.entries({eye:c.eye,forward:f,right:r,up:u}))uniform(wide,n,v);gl.uniform1f(gl.getUniformLocation(wide,'lens'),c.lens);attr(wide,'p',bufs.positions,3);attr(wide,'n',bufs.normals,3);attr(wide,'colour',bufs.colours,3);attr(wide,'material',bufs.materials,4);attr(wide,'motion',bufs.motion,4);
 gl.activeTexture(gl.TEXTURE6);gl.bindTexture(gl.TEXTURE_CUBE_MAP,reflectionMap);gl.uniform1i(gl.getUniformLocation(wide,'environmentMap'),6);bindOpticalScene();
 gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,shadowTexture);gl.uniform1i(gl.getUniformLocation(wide,'shadowMap'),2);
 gl.activeTexture(gl.TEXTURE4);gl.bindTexture(gl.TEXTURE_2D,behindTexture);gl.uniform1i(gl.getUniformLocation(wide,'sceneBehind'),4);
 const w=weather[Math.min(weather.length-1,Math.floor(t*4))];
 gl.uniform1f(gl.getUniformLocation(wide,'rainRate'),w.rate);gl.uniform1f(gl.getUniformLocation(wide,'wetness'),w.wetness);gl.uniform1f(gl.getUniformLocation(wide,'time'),t);
 gl.uniform1f(gl.getUniformLocation(wide,'focusDistance'),c.focus_distance_m);gl.uniform1f(gl.getUniformLocation(wide,'linearOutput'),1);
 const samples=lensBatch?lensBatch.total:(typeof bakeSamples!=='undefined'&&bakeSamples>1?bakeSamples:(document.querySelector('#dof').checked?16:1));
 const start=lensBatch?lensBatch.start:0,end=lensBatch?Math.min(samples,start+lensBatch.count):samples;
 gl.bindFramebuffer(gl.FRAMEBUFFER,accumTarget);if(start===0){gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);}
 gl.disable(gl.BLEND);
 for(let j=start;j<end;j++){
  for(let k=0;k<8;k++)gl.disableVertexAttribArray(k);
  gl.bindFramebuffer(gl.FRAMEBUFFER,apertureTarget);gl.clearColor(.10,.13,.15,1.);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  const exposure=+document.querySelector('#shutter-angle').value/360/24;
  const sampleTime=exposure>0?Math.max(0,Math.min(216-exposure,t-exposure/2))+opticalPattern(samples)[j].time*exposure:t;
  const sampled=cameraAt(sampleTime),sf=norm(sub(sampled.target,sampled.eye)),sr=norm(cross(sf,[0,0,1])),su=cross(sr,sf);
  updatePlantMotion(sampleTime);gl.enable(gl.DEPTH_TEST);gl.useProgram(wide);
  for(const [name,value] of Object.entries({eye:sampled.eye,forward:sf,right:sr,up:su}))uniform(wide,name,value);
  gl.uniform1f(gl.getUniformLocation(wide,'lens'),sampled.lens);gl.uniform1f(gl.getUniformLocation(wide,'focusDistance'),sampled.focus_distance_m);gl.uniform1f(gl.getUniformLocation(wide,'time'),sampleTime);
  attr(wide,'p',bufs.positions,3);attr(wide,'n',bufs.normals,3);attr(wide,'colour',bufs.colours,3);attr(wide,'material',bufs.materials,4);attr(wide,'motion',bufs.motion,4);
  gl.uniform1f(gl.getUniformLocation(wide,'opticalSample'),j);
  const pattern=opticalPattern(samples)[j],radius=!document.querySelector('#dof').checked?0:sampled.lens/1000/(2*sampled.aperture_f_number);
  lensSample={offset:pattern.disk.map(x=>x*radius),jitter:pattern.pixel.map((x,k)=>samples>1?x*2/(k?canvas.height:canvas.width):0),focus:sampled.focus_distance_m};
  gl.uniform2fv(gl.getUniformLocation(wide,'pixelJitter'),lensSample.jitter);
  gl.uniform2fv(gl.getUniformLocation(wide,'apertureOffset'),lensSample.offset);
  gl.uniform1f(gl.getUniformLocation(wide,'sampleWeight'),1.);
  gl.uniform2f(gl.getUniformLocation(wide,'renderSize'),canvas.width,canvas.height);
  gl.uniform1f(gl.getUniformLocation(wide,'surfacePass'),0.);gl.drawArrays(gl.TRIANGLES,0,count);
  // Resolve nearest glass depth before running expensive optical paths.
  gl.uniform1f(gl.getUniformLocation(wide,'surfacePass'),3.);gl.colorMask(false,false,false,false);gl.drawArrays(gl.TRIANGLES,0,count);gl.colorMask(true,true,true,true);
  gl.depthFunc(gl.EQUAL);gl.uniform1f(gl.getUniformLocation(wide,'surfacePass'),1.);gl.drawArrays(gl.TRIANGLES,0,count);gl.depthFunc(gl.LESS);
  drawRain(sampleTime,sampled);drawWeatherParticles(sampleTime,sampled);
  for(let k=0;k<8;k++)gl.disableVertexAttribArray(k);
  gl.bindFramebuffer(gl.FRAMEBUFFER,accumTarget);gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);
  gl.useProgram(compose);attr(compose,'p',quad,2);gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,apertureTexture);gl.uniform1i(gl.getUniformLocation(compose,'image'),3);gl.uniform1f(gl.getUniformLocation(compose,'weight'),1/samples);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.disable(gl.BLEND);
 }
 gl.disable(gl.BLEND);
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.disable(gl.DEPTH_TEST);gl.useProgram(resolveLens);for(let k=0;k<8;k++)gl.disableVertexAttribArray(k);attr(resolveLens,'p',quad,2);gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,accumTexture);gl.uniform1i(gl.getUniformLocation(resolveLens,'image'),3);gl.uniform1f(gl.getUniformLocation(resolveLens,'normalization'),samples/end);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
 let sections=['Scattered','Song emerges','Sad','Angry','Sad return','Dissolves'],ends=[12,20,84,148,196,217];status.textContent=`${t.toFixed(2)} / 216 s · ${sections[ends.findIndex(x=>t<x)]} · ${c.lens.toFixed(1)} mm · f/${c.aperture_f_number.toFixed(1)} · focus ${c.focus_distance_m.toFixed(2)} m · ${end}/${samples} lens samples · frame ${Math.min(5184,Math.floor(t*24)+1)}`;}
else{gl.disable(gl.DEPTH_TEST);gl.useProgram(proof);gl.uniform2f(gl.getUniformLocation(proof,'resolution'),canvas.width,canvas.height);attr(proof,'p',quad,2);gl.uniform1f(gl.getUniformLocation(proof,'time'),t);const colour=document.querySelector('#glass').value,shapeName=document.querySelector('#shape').value,sh=shapes[shapeName];gl.uniform4f(gl.getUniformLocation(proof,'shape'),sh.radius,sh.height,sh.body_end,sh.shoulder_end);uniform(proof,'finish',[sh.neck_base,sh.finish_height,sh.label_height]);uniform(proof,'absorption',({brown:[18,75,210],green:[850,180,1100],clear:[.5,.2,.1]})[colour]);gl.uniform1f(gl.getUniformLocation(proof,'labelEnabled'),1);gl.uniform1f(gl.getUniformLocation(proof,'mouthView'),document.querySelector('#framing').value==='mouth'?1:0);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,textures['glass-caustics-'+shapeName+'-'+colour]);gl.uniform1i(gl.getUniformLocation(proof,'caustics'),0);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,textures[document.querySelector('#label').value]);gl.uniform1i(gl.getUniformLocation(proof,'labelMap'),1);gl.uniform1f(gl.getUniformLocation(proof,'kind'),mode.value==='glass'?0:1);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);status.textContent=`${t.toFixed(3)} / 4 s · ${t<2?'formation / fall': 'contact / wetting'} · contact at 2.000 s`;}}
Promise.all([fetch('glass-shapes.json').then(r=>r.json()),Promise.all([loadTextures(),loadScore(),loadPlantMotion(),loadOpticalScene(),loadWeatherDetails()]),fetch('drip-cues.json?groups=1',{cache:'no-store'}).then(r=>r.json()),fetch('camera.json?groups=1',{cache:'no-store'}).then(r=>r.json()),fetch('review.json?pebbles=10', {cache:'no-store'}).then(r=>r.json()),fetch('proof.frag?surface-film=3', {cache:'no-store'}).then(r=>r.text()),fetch('scene.vert?plants=1',{cache:'no-store'}).then(r=>r.text()),fetch('scene.frag?optics=3', {cache:'no-store'}).then(r=>r.text()),fetch('weather.json').then(r=>r.json()),...['positions','normals','colours','materials','motion'].map(n=>fetch(n+'.bin?pebbles=10', {cache:'no-store'}).then(r=>r.arrayBuffer()))]).then(([definitions,_textures,events,c,meta,p,vert,frag,w,...b])=>{weather=w;shapes=definitions;const plantHits=new Map(plantMeta.contacts.map(h=>[h.id,h]));cues=events.map(e=>{const h=plantHits.get(e.id);return h?{...e,impact:h.time,hit:h.position[2],contactPosition_m:h.position}:e;});cameras=c;count=meta.vertices;frag=frag.replace('// SHARED_OPTICAL_KERNEL',opticalData.kernel);wide=program(vert,frag);
// Capture uses the same lighting, but excludes glass and cannot read its own target.
const captureFrag=frag.replace('vec3 optical=traceGlassScene(lensEye,normalize(Q-lensEye));','vec3 optical=vec3(0.);');
reflectionProgram=program(vert.replace('xy.y*fx*1.7777778','xy.y*fx'),captureFrag);rain=program(rainVert.replace('uniform float lens;', 'uniform float lens,renderWidth,pixelRatio;').replace('N=n;', 'gl_PointSize=clamp(colour*lens*renderWidth/36./z,1.*pixelRatio,7.*pixelRatio);N=n;'),`precision highp float;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;float rim=smoothstep(.45,.95,d);vec3 core=mix(vec3(.78,.87,.93),vec3(1.),max(0.,1.-length(q-vec2(-.25,-.3))*1.6));gl_FragColor=vec4(mix(core,vec3(.12,.20,.25),rim),1.);}`);rainBuffer=gl.createBuffer();rainSizeBuffer=gl.createBuffer();proof=program('attribute vec2 p;varying vec2 uv;void main(){uv=p;gl_Position=vec4(p,0,1);}',p);['positions','normals','colours','materials','motion'].forEach((n,i)=>{bufs[n]=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,bufs[n]);gl.bufferData(gl.ARRAY_BUFFER,b[i],gl.STATIC_DRAW);});quad=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);buildShadow();buildAperture();buildEnvironment();draw();}).catch(e=>status.textContent=e.message);
const audio=document.querySelector('#score');
function seek(t){if(typeof cacheShown!=='undefined')cacheShown=-1;document.querySelector('#cache-view').style.display='none';slider.value=Math.max(0,Math.min(+slider.max,t));if(mode.value==='wide')audio.currentTime=+slider.value;draw();}
document.querySelector('#seconds').oninput=e=>seek(+e.target.value);
document.querySelector('#contact').onclick=()=>seek(2);
slider.oninput=()=>seek(+slider.value);
mode.onchange=()=>{document.querySelector('#note').textContent=mode.value==='wide'?'Riverside weather study · 216 seconds · Submediant v4 audio':'Optical study · four seconds · silent · DOF off';playing=false;audio.pause();document.querySelector('#play').textContent='Play';slider.max=mode.value==='wide'?216:4;slider.value=0;document.querySelector('#seconds').max=slider.max;draw();};
document.querySelector('#speed').onchange=()=>{audio.playbackRate=+document.querySelector('#speed').value;};
document.querySelector('#play').onclick=async()=>{
 playing=!playing;
 if(playing&&mode.value==='wide'){
  audio.currentTime=+slider.value;audio.playbackRate=+document.querySelector('#speed').value;
  try{await audio.play();}catch(e){playing=false;status.textContent='Audio playback unavailable: '+e.message;}
 }else audio.pause();
 document.querySelector('#play').textContent=playing?'Pause':'Play';
};
document.querySelector('#dof').onchange=()=>{cacheShown=-1;cacheCanvas.style.display='none';draw();};document.querySelector('#glass-paths').onchange=draw;
function tick(now){if(playing){
 slider.value=mode.value==='wide'?audio.currentTime:Math.min(+slider.max,+slider.value+(now-last)/1000*(+document.querySelector('#speed').value));
 if(mode.value==='wide'&&typeof presentPreview==='function')presentPreview(+slider.value);else draw();if(+slider.value>=+slider.max||audio.ended&&mode.value==='wide'){playing=false;audio.pause();document.querySelector('#play').textContent='Play';}
}last=now;requestAnimationFrame(tick);}requestAnimationFrame(tick);

function drawRain(t,c){
 const points=[],sizes=[];
 const add=(x,y,z,size)=>{points.push(x,y,z);sizes.push(size);};
 for(const e of cues){
  if(t>=e.release-(e.anchor?.45:0)&&t<e.impact){
   const age=Math.max(0,t-e.release),growth=e.anchor?Math.min(1,(t-e.release+.45)/.45):1;
   add(e.x,e.y,e.roof-4.905*age*age,.00035+.0018*Math.pow(growth,1/3));
  }else if(t>=e.impact&&t<e.impact+.14){
   const age=t-e.impact;for(let k=0;k<6;k++){let a=k*Math.PI/3;add(e.x+Math.cos(a)*age*.16,e.y+Math.sin(a)*age*.16,e.hit+.002+.45*age-4.905*age*age,.0008);}
  }else if(e.anchor&&t>=e.impact&&t<e.impact+.65){
   add(e.x,e.y,e.hit+.0008,.0008);
  }
 }
 if(!points.length)return;
 for(let k=0;k<8;k++)gl.disableVertexAttribArray(k);gl.useProgram(rain);const f=norm(sub(c.target,c.eye)),r=norm(cross(f,[0,0,1])),u=cross(r,f);
 for(const [n,v] of Object.entries({eye:c.eye,forward:f,right:r,up:u}))uniform(rain,n,v);
 gl.uniform1f(gl.getUniformLocation(rain,'lens'),c.lens);bindParticleLens(rain);
 gl.uniform1f(gl.getUniformLocation(rain,'renderWidth'),canvas.width);gl.uniform1f(gl.getUniformLocation(rain,'pixelRatio'),canvas.width/Math.max(1,canvas.clientWidth));
 gl.bindBuffer(gl.ARRAY_BUFFER,rainBuffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(points),gl.DYNAMIC_DRAW);attr(rain,'p',rainBuffer,3);gl.bindBuffer(gl.ARRAY_BUFFER,rainSizeBuffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(sizes),gl.DYNAMIC_DRAW);attr(rain,'colour',rainSizeBuffer,1);gl.drawArrays(gl.POINTS,0,points.length/3);
}

async function loadTextures(){
 await Promise.all([...['classic','returnable','giraf'].flatMap(s=>['brown','green','clear'].map(c=>'glass-caustics-'+s+'-'+c)),'subtidal-amber-ale','tidemark-pilsner','lantern-lager','label-atlas'].map(async name=>{
  const img=new Image();img.src=name+(name.startsWith('glass-')?'.png':'.svg');await img.decode();
  const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,!name.startsWith('glass-'));
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);textures[name]=tex;
 }));
}
document.querySelector('#glass').onchange=draw;document.querySelector('#label').onchange=draw;

document.querySelector('#shape').onchange=draw;

document.querySelector('#framing').onchange=draw;

function buildShadow(){
 const shadow=program(`attribute vec3 p;attribute vec4 material;varying float depth,glass;void main(){glass=step(3.5,material.z)*(1.-step(4.5,material.z));
 vec3 l=normalize(vec3(-.4,-.2,1.)),f=-l,r=normalize(cross(f,vec3(0,0,1))),u=cross(r,f),q=p-vec3(-4,-2,10);
 depth=dot(q,f)/25.;gl_Position=vec4(dot(q,r)/8.,dot(q,u)/8.,depth*2.-1.,1.);
 }`,`precision highp float;varying float depth,glass;void main(){if(glass>.5)discard;vec2 enc=fract(depth*vec2(1.,255.));enc.x-=enc.y/255.;gl_FragColor=vec4(enc,0.,1.);}`);
 shadowTexture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,shadowTexture);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,2048,2048,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,shadowTexture,0);
 const depth=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,2048,2048);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Shadow framebuffer incomplete');
 gl.viewport(0,0,2048,2048);gl.clearColor(1,1,1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.useProgram(shadow);attr(shadow,'p',bufs.positions,3);attr(shadow,'material',bufs.materials,4);gl.drawArrays(gl.TRIANGLES,0,count);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
 gl.deleteFramebuffer(fb);gl.deleteRenderbuffer(depth);gl.deleteProgram(shadow);
}

function buildAperture(){
 const half=gl.getExtension('OES_texture_half_float');gl.getExtension('EXT_color_buffer_half_float');
 if(!half)throw Error('Optical accumulation requires half-float render targets.');
 function texture(type){const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,canvas.width,canvas.height,0,gl.RGBA,type,null);for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,key,gl.NEAREST);for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,key,gl.CLAMP_TO_EDGE);return tex;}
 behindTexture=texture(gl.UNSIGNED_BYTE);apertureTexture=texture(half.HALF_FLOAT_OES);accumTexture=texture(half.HALF_FLOAT_OES);
 function target(tex,depthEnabled){const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);if(depthEnabled){const d=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,d);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,canvas.width,canvas.height);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,d);}if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Half-float optical framebuffer unsupported');return fb;}
 apertureTarget=target(apertureTexture,true);accumTarget=target(accumTexture,false);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
 const vertex='attribute vec2 p;varying vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}';
 compose=program(vertex,'precision highp float;varying vec2 uv;uniform sampler2D image;uniform float weight;void main(){gl_FragColor=texture2D(image,uv)*weight;}');
 resolveLens=program(vertex,'precision highp float;varying vec2 uv;uniform sampler2D image;uniform float normalization;void main(){vec3 c=texture2D(image,uv).rgb*normalization;gl_FragColor=vec4(pow(c/(c+vec3(.7)),vec3(1./2.2)),1.);}');
}
function bindParticleLens(p){gl.uniform2fv(gl.getUniformLocation(p,'apertureOffset'),lensSample.offset);gl.uniform2fv(gl.getUniformLocation(p,'pixelJitter'),lensSample.jitter);gl.uniform1f(gl.getUniformLocation(p,'focusDistance'),lensSample.focus);}
async function renderOpticalFrame(samples,onProgress){
 try{for(let start=0;start<samples;start+=2){if(bakeCancel)break;lensBatch={start,count:2,total:samples};draw();gl.finish();if(onProgress)onProgress(Math.min(samples,start+2),samples);await new Promise(requestAnimationFrame);}}
 finally{lensBatch=null;}
}

async function loadScore(){
 const response=await fetch('listen.wav');if(!response.ok)throw Error('Score audio unavailable');
 const blob=await response.blob(),player=document.querySelector('#score');
 await new Promise((resolve,reject)=>{player.onloadedmetadata=resolve;player.onerror=()=>reject(Error('Score decode failed'));player.src=URL.createObjectURL(blob);player.load();});
}

async function loadPlantMotion(){
 [plantMeta,plantFrames]=await Promise.all([fetch('plant-motion.json',{cache:'no-store'}).then(r=>r.json()),fetch('plant-motion.bin',{cache:'no-store'}).then(r=>r.arrayBuffer()).then(b=>new Uint8Array(b))]);
 if(gl.getParameter(gl.MAX_VERTEX_TEXTURE_IMAGE_UNITS)<1)throw Error('Plant motion requires vertex texture sampling');
 plantTextureHeight=Math.ceil(plantMeta.count/128);plantPixels=new Uint8Array(128*plantTextureHeight*4);
 plantTex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,plantTex);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
}
function updatePlantMotion(t){
 const frame=Math.min(plantMeta.frames-1,t*plantMeta.fps),a=Math.floor(frame),b=Math.min(a+1,plantMeta.frames-1),u=frame-a,n=plantMeta.count;
 for(let i=0;i<n;i++){
  for(let k=0;k<2;k++)plantPixels[i*4+k]=Math.round(plantFrames[(a*n+i)*2+k]*(1-u)+plantFrames[(b*n+i)*2+k]*u);
  plantPixels[i*4+2]=Math.round(plantMeta.heights[i]/1.5*255);plantPixels[i*4+3]=255;
 }
 if(wetFrames){const wetFrame=Math.min(432,Math.floor(t*2));for(let i=0;i<4096;i++)plantPixels[i*4+3]=wetFrames[wetFrame*4096+i];}
 gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,plantTex);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,128,plantTextureHeight,0,gl.RGBA,gl.UNSIGNED_BYTE,plantPixels);
 gl.useProgram(wide);gl.uniform1i(gl.getUniformLocation(wide,'plantMotion'),5);gl.uniform2f(gl.getUniformLocation(wide,'plantTextureSize'),128,plantTextureHeight);
}

function buildEnvironment(){
 const size=256,fb=gl.createFramebuffer(),depth=gl.createRenderbuffer();
 reflectionMap=gl.createTexture();gl.activeTexture(gl.TEXTURE6);gl.bindTexture(gl.TEXTURE_CUBE_MAP,reflectionMap);
 for(let i=0;i<6;i++)gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X+i,0,gl.RGBA,size,size,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
 for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_CUBE_MAP,key,gl.LINEAR);
 for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_CUBE_MAP,key,gl.CLAMP_TO_EDGE);
 gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.bindRenderbuffer(gl.RENDERBUFFER,depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,size,size);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
 const p=reflectionProgram;gl.useProgram(p);updatePlantMotion(0);gl.useProgram(p);bindOpticalScene(p);
 // updatePlantMotion binds wide's uniforms; explicitly bind capture's motion texture.
 gl.useProgram(p);gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,plantTex);gl.uniform1i(gl.getUniformLocation(p,'plantMotion'),5);gl.uniform2f(gl.getUniformLocation(p,'plantTextureSize'),128,plantTextureHeight);
 for(const [a,b,n] of [['p','positions',3],['n','normals',3],['colour','colours',3],['material','materials',4],['motion','motion',4]])attr(p,a,bufs[b],n);
 gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,shadowTexture);gl.uniform1i(gl.getUniformLocation(p,'shadowMap'),2);
 gl.activeTexture(gl.TEXTURE4);gl.bindTexture(gl.TEXTURE_2D,behindTexture);gl.uniform1i(gl.getUniformLocation(p,'sceneBehind'),4);
 gl.uniform1f(gl.getUniformLocation(p,'lens'),18);gl.uniform1f(gl.getUniformLocation(p,'focusDistance'),1);gl.uniform2f(gl.getUniformLocation(p,'apertureOffset'),0,0);gl.uniform1f(gl.getUniformLocation(p,'surfacePass'),0);gl.uniform1f(gl.getUniformLocation(p,'sampleWeight'),1);
 uniform(p,'eye',[0,.7,.65]);gl.viewport(0,0,size,size);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
 const directions=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],ups=[[0,-1,0],[0,-1,0],[0,0,1],[0,0,-1],[0,-1,0],[0,-1,0]];
 for(let i=0;i<6;i++){uniform(p,'forward',directions[i]);uniform(p,'up',ups[i]);uniform(p,'right',cross(directions[i],ups[i]));gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_CUBE_MAP_POSITIVE_X+i,reflectionMap,0);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Reflection capture framebuffer incomplete');gl.clearColor(.1,.13,.15,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.drawArrays(gl.TRIANGLES,0,count);}
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteRenderbuffer(depth);gl.viewport(0,0,canvas.width,canvas.height);
}

async function loadOpticalScene(){
 if(!gl.getExtension('OES_texture_float'))throw Error('Glass tracing requires float textures');
 const [meta,kernel,equations]=await Promise.all([fetch('optical-scene.json',{cache:'no-store'}).then(r=>r.json()),fetch('optical_scene.glsl',{cache:'no-store'}).then(r=>r.text()),fetch('dielectric.glsl',{cache:'no-store'}).then(r=>r.text())]);
 opticalData={meta,kernel:equations+kernel};
 for(const [key,file] of [['nodes','optical-nodes.bin'],['triangles','optical-triangles.bin']]){
  const data=new Float32Array(await fetch(file,{cache:'no-store'}).then(r=>r.arrayBuffer())),texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,...meta[key],0,gl.RGBA,gl.FLOAT,data);
  for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST);
  for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
  opticalData[key]=texture;
 }
}
function bindOpticalScene(program=wide){
 gl.uniform1f(gl.getUniformLocation(program,'opticalDebug'),document.querySelector('#glass-paths').checked?1:0);
 for(const [key,sampler,size,unit] of [['nodes','opticalNodes','opticalNodeSize',0],['triangles','opticalTriangles','opticalTriangleSize',1]]){gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,opticalData[key]);gl.uniform1i(gl.getUniformLocation(program,sampler),unit);gl.uniform2f(gl.getUniformLocation(program,size),...opticalData.meta[key]);}
 gl.uniform1f(gl.getUniformLocation(program,'opticalNodeCount'),opticalData.meta.node_count);
 gl.uniform1f(gl.getUniformLocation(program,'opticalLabelBase'),opticalData.meta.label_base);gl.uniform1f(gl.getUniformLocation(program,'opticalLabelCount'),opticalData.meta.label_count);
 gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,textures['label-atlas']);gl.uniform1i(gl.getUniformLocation(program,'labelAtlas'),7);
}

canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();playing=false;audio.pause();status.textContent='Graphics context lost. Reload the page to restart the bounded preview.';});

async function loadWeatherDetails(){
 [windTrack,wetFrames,runoffSurfaces]=await Promise.all([fetch('wind-motion.json',{cache:'no-store'}).then(r=>r.json()),fetch('ground-wetness.bin',{cache:'no-store'}).then(r=>r.arrayBuffer()).then(b=>new Uint8Array(b)),fetch('runoff-surfaces.json',{cache:'no-store'}).then(r=>r.json())]);
 [debrisMeta,debrisFrames]=await Promise.all([fetch('debris-motion.json',{cache:'no-store'}).then(r=>r.json()),fetch('debris-motion.bin',{cache:'no-store'}).then(r=>r.arrayBuffer()).then(b=>new Float32Array(b))]);
}
let weatherProgram,weatherBuffers;
function drawWeatherParticles(t,c){
 if(!debrisFrames)return;
 if(!weatherProgram){weatherProgram=program(`attribute vec3 p,n;attribute vec4 shade;uniform vec3 eye,right,up,forward;uniform vec2 apertureOffset,pixelJitter;uniform float focusDistance;uniform float lens;varying vec3 normal;varying vec4 colour;void main(){vec3 q=p-eye;float z=dot(q,forward),fx=lens/18.;vec2 xy=vec2(dot(q,right),dot(q,up))+apertureOffset*(z/max(focusDistance,.1)-1.);gl_Position=vec4(xy.x*fx,xy.y*fx*1.7777778,1.00002*z-.0200002,z);gl_Position.xy+=pixelJitter*gl_Position.w;normal=n;colour=shade;}`,`precision highp float;varying vec3 normal;varying vec4 colour;void main(){vec3 n=normalize(normal);float diffuse=.4+.6*abs(dot(n,normalize(vec3(-.4,-.2,1.))));float spec=pow(max(0.,dot(n,normalize(vec3(-.3,-.7,.6)))),28.);gl_FragColor=vec4(colour.rgb*diffuse+vec3(spec*.8)*step(.5,colour.a),colour.a);}`);weatherBuffers=[gl.createBuffer(),gl.createBuffer(),gl.createBuffer()];}
 const positions=[],normals=[],colours=[];
 const vertex=(p,n,colour)=>{positions.push(...p);normals.push(...n);colours.push(...colour);};
 const hash=i=>{const a=Math.sin(i*127.1+311.7)*43758.5453;return a-Math.floor(a);};
 const frame=Math.min(debrisMeta.frames-1,t*debrisMeta.fps),first=Math.floor(frame),next=Math.min(debrisMeta.frames-1,first+1),fraction=frame-first;
 const rotate=(p,a)=>{const [x,y,z]=a,cx=Math.cos(x),sx=Math.sin(x),cy=Math.cos(y),sy=Math.sin(y),cz=Math.cos(z),sz=Math.sin(z);let q=[p[0],cx*p[1]-sx*p[2],sx*p[1]+cx*p[2]];q=[cy*q[0]+sy*q[2],q[1],-sy*q[0]+cy*q[2]];return [cz*q[0]-sz*q[1],sz*q[0]+cz*q[1],q[2]];};
 for(let i=0;i<debrisMeta.count;i++){
  const a=(first*debrisMeta.count+i)*8,b=(next*debrisMeta.count+i)*8;
  // Never interpolate across a particle respawn (which would streak across the set).
  const blend=debrisFrames[a+6]===debrisFrames[b+6]?fraction:0;
  const sample=k=>debrisFrames[a+k]*(1-blend)+debrisFrames[b+k]*blend;
  const p=[sample(0),sample(1),sample(2)],angles=[sample(3),sample(4),sample(5)],spec=debrisMeta.particles[i];
  if(!document.querySelector('#debris-'+spec.kind).checked)continue;
  const mesh=spec.mesh,fade=Math.min(1,sample(7)*2);
  const cameraForward=norm(sub(c.target,c.eye)),cameraRight=norm(cross(cameraForward,[0,0,1])),cameraUp=cross(cameraRight,cameraForward);
  const transform=v=>spec.kind==='dust'?v.map((_,k)=>cameraRight[k]*v[0]+cameraUp[k]*v[1]):rotate(v,angles);
  const transformed=mesh.vertices.map(v=>{const q=transform(v);return p.map((x,k)=>x+q[k]);});
  const ns=mesh.normals.map(n=>spec.kind==='dust'?cameraForward.map(x=>-x):rotate(n,angles));
  for(const face of mesh.triangles)for(const k of face){const colour=spec.colour.map(x=>x*mesh.tones[k]);vertex(transformed[k],ns[k],[...colour,spec.opacity*fade*mesh.alpha[k]]);}

 }
 let beads=0;
 function bead(p,r,stretch,opacity=.48){if(beads++>=120||p[2]<0)return;
  const point=(a,b)=>[Math.cos(a)*Math.sin(b),Math.sin(a)*Math.sin(b),Math.cos(b)];
  for(let j=0;j<4;j++)for(let k=0;k<8;k++){
   const a=k*Math.PI/4,A=(k+1)*Math.PI/4,b=j*Math.PI/4,B=(j+1)*Math.PI/4;
   for(const [theta,phi] of [[a,b],[A,b],[A,B],[a,b],[A,B],[a,B]]){const n=point(theta,phi);vertex([p[0]+n[0]*r,p[1]+n[1]*r,p[2]+n[2]*r*stretch],n,[.36,.46,.49,opacity]);}
  }
 }
 // Surface runoff follows shared rainfall, not how often an instrument plays.
 // Every container gets the same bounded allowance; phases keep it unsynchronised.
 const rainStart=weather.findIndex(w=>w.rate>0)/4;
 const rainfallAt=time=>{let sum=0;for(let j=0;j<12;j++)sum+=weather[Math.max(0,Math.min(weather.length-1,Math.floor((time-j*.5)*4)))].rate;return sum/12;};
 const intensity=Math.min(1,rainfallAt(t)/16),wetAmount=Math.min(1,weather[Math.min(weather.length-1,Math.floor(t*4))].wetness*3);
 const onset=rainStart<0?0:Math.max(0,Math.min(1,(t-rainStart)/2));
 const containers=runoffSurfaces.filter(s=>s.kind==='bottle');
 for(let i=0;i<containers.length&&beads<90;i++)for(let slot=0;slot<2;slot++){
  if(onset<=0||(slot===1&&intensity<.65))continue;
  const surface=containers[i],cycle=7.5,phase=hash(i*13+slot*97)*cycle;
  const progress=((t-rainStart+phase)%cycle)/cycle;
  const fade=Math.min(1,progress*8,(1-progress)*8)*onset*Math.min(1,wetAmount*.7+intensity*.6);
  if(fade<.02)continue;
  const angle=-Math.PI/2+(hash(i*29+slot*7)-.5)*2.7;
  const h=surface.height*(.82-.70*progress),profile=surface.profile;
  let radius=profile[0][1];
  for(let j=1;j<profile.length;j++){const a=profile[j-1],b=profile[j];if(h>=a[0]&&h<=b[0]){radius=a[1]+(b[1]-a[1])*(h-a[0])/Math.max(1e-9,b[0]-a[0]);break;}}
  const size=.0008+hash(i+slot*83)*.00035;
  bead([surface.position[0]+Math.cos(angle)*(radius+size*.55),surface.position[1]+Math.sin(angle)*(radius+size*.55),surface.position[2]+h],size,1.35,.30*fade);
 }
 const ledges=runoffSurfaces.filter(s=>s.kind==='ledge');
 for(let i=0;i<ledges.length&&beads<120;i++){
  if(onset<=0||intensity<.15)continue;
  const s=ledges[i],cycle=9,phase=hash(i+207)*cycle,progress=((t-rainStart+phase)%cycle)/cycle;
  // One occasional small run per member, rather than five large beads at once.
  if(progress>.35)continue;
  const x=s.lo[0]+hash(i+61)*(s.hi[0]-s.lo[0]),age=progress*cycle,h=s.hi[2]-age*.03;
  const z=Math.max(s.lo[2],h),fade=Math.min(1,progress*18,(.35-progress)*18)*onset*intensity;
  bead([x,s.lo[1]-.0007,z],.0009,1.5,.26*fade);
 }
 if(!positions.length)return;
 for(let k=0;k<8;k++)gl.disableVertexAttribArray(k);const p=weatherProgram;gl.useProgram(p);const f=norm(sub(c.target,c.eye)),r=norm(cross(f,[0,0,1])),u=cross(r,f);for(const [key,value] of Object.entries({eye:c.eye,forward:f,right:r,up:u}))uniform(p,key,value);gl.uniform1f(gl.getUniformLocation(p,'lens'),c.lens);bindParticleLens(p);
 for(const [i,name,data,size] of [[0,'p',positions,3],[1,'n',normals,3],[2,'shade',colours,4]]){gl.bindBuffer(gl.ARRAY_BUFFER,weatherBuffers[i]);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.DYNAMIC_DRAW);attr(p,name,weatherBuffers[i],size);}
 gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);gl.drawArrays(gl.TRIANGLES,0,positions.length/3);gl.depthMask(true);gl.disable(gl.BLEND);
}

for(const control of document.querySelectorAll(".debris-toggle"))control.onchange=()=>{cacheShown=-1;cacheCanvas.style.display="none";draw();};

document.querySelector("#shutter-angle").onchange=()=>{cacheShown=-1;cacheCanvas.style.display="none";draw();};
