const views=[];
const vert=`attribute vec3 p,n;uniform float angle,scale,center;varying vec3 P,N,O;void main(){float c=cos(angle),s=sin(angle);mat3 rot=mat3(c,s,0.,-s,c,0.,0.,0.,1.);vec3 q=rot*p;N=rot*n;O=n;P=p;float yy=q.y*.44+q.z*.898;float zz=q.y*.898-q.z*.44;gl_Position=vec4(q.x*scale,(yy-center)*scale,zz*2.,1.);}`;
const frag=`precision highp float;varying vec3 P,N,O;uniform sampler2D label;uniform float height,radius,wet,labels,finish,wear,lining;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
vec3 studio(vec3 r,float rough){
 float a=atan(r.x,-r.y),b=.04+rough*.9;
 float left=smoothstep(-1.45-b,-1.45+b,a)*(1.-smoothstep(-.45-b,-.45+b,a));
 float right=smoothstep(.35-b,.35+b,a)*(1.-smoothstep(1.0-b,1.0+b,a));
 float top=smoothstep(.25,.75,r.z);
 return vec3(.018,.025,.032)+vec3(.85,.91,1.)*(left*.95+right*.75)+vec3(.28,.31,.35)*top;
}
void main(){vec3 n=normalize(N);if(!gl_FrontFacing)n=-n;vec3 light=normalize(vec3(-.5,-.7,1.)),view=normalize(vec3(0.,-.898,.44));float ndl=max(0.,dot(n,light));float highlight=pow(max(0.,dot(n,normalize(light+view))),mix(40.,130.,wet));float rho=length(P.xy);bool exterior=dot(O.xy,P.xy)>0.;
// Orientation-independent exterior selection uses position radius; bore radius is smaller.
bool paper=labels>.5&&exterior&&rho>radius*.94&&P.z>height*.10&&P.z<height*.88;
vec3 col;
if(paper){vec2 uv=vec2(fract(atan(P.y,P.x)/6.2831853+.4166667),(P.z/height-.10)/.78);vec3 base=pow(texture2D(label,uv).rgb,vec3(2.2));col=base*(.30+.75*ndl)*(1.-wet*.16)+vec3(highlight*.035+wet*highlight*.12);}
else{
 float angle=atan(P.y,P.x),arc=angle*radius;
 float coarse=noise(vec2(arc*95.,P.z*75.)),fine=noise(vec2(arc*2100.,P.z*2100.));
 float grain=noise(vec2(arc*3600.,P.z*180.));
 float finishRough=finish<.5?.10:(finish<1.5?.24:.48);
 float scuff=wear*smoothstep(.58,.85,noise(vec2(arc*110.,P.z*45.)));
 float rough=clamp(finishRough+(coarse-.5)*.10+scuff*.30-wet*.07,.05,.8);
 vec3 tangent=normalize(vec3(-n.y,n.x,.001));
 n=normalize(n+tangent*(fine-.5)*(.012+finish*.016)+vec3(0,0,(grain-.5)*.014));
 float seam=1.-smoothstep(.0004,.0016,abs(atan(sin(angle-2.2),cos(angle-2.2)))*radius);
 float edge=max(1.-smoothstep(.001,.004,P.z),smoothstep(height-.004,height-.001,P.z));
 float inside=dot(O.xy,P.xy)<0.||abs(O.z)>.7?1.:0.;
 vec3 coat=mix(vec3(.78,.83,.87),vec3(.77,.59,.23),lining*max(inside,edge*.8));
 vec3 reflection=studio(reflect(-view,n),rough);
 float rubbing=1.-wear*.12*noise(vec2(arc*300.,P.z*12.));
 col=coat*reflection*(.90+.10*coarse)*rubbing*(1.-scuff*.2);
 col+=vec3(.025,.03,.035)*(1.-rough)+vec3(.12)*edge*max(0.,dot(n,light));
 col*=1.-seam*.20*(exterior?1.:0.);
 float depth=clamp((height-P.z)/height,0.,1.);if(inside>.5)col*=1.-depth*.48;
}
col=col/(col+.55);gl_FragColor=vec4(pow(col,vec3(1./2.2)),1.);}`;
function shader(gl,type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
async function make(v){const article=document.createElement('article');article.innerHTML=`<canvas width="800" height="800" aria-label="${v.brand} labelled tin"></canvas><h2>${v.brand}</h2><p>${v.product}</p><p>Ø ${v.diameter_mm} × ${v.height_mm} mm · ${v.beads} beads</p><a href="${v.label}">SVG label</a> · <a href="${v.id}.obj">Mesh</a>`;document.querySelector('#cards').append(article);const canvas=article.querySelector('canvas'),gl=canvas.getContext('webgl',{antialias:true});if(!gl)throw Error('WebGL unavailable');const program=gl.createProgram();gl.attachShader(program,shader(gl,gl.VERTEX_SHADER,vert));gl.attachShader(program,shader(gl,gl.FRAGMENT_SHADER,frag));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
for(const [file,attr]of [['positions','p'],['normals','n']]){const data=await fetch(`${v.id}-${file}.bin`).then(r=>r.arrayBuffer());const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);const l=gl.getAttribLocation(program,attr);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,3,gl.FLOAT,false,0,0);}
const image=new Image();image.src=v.label;await image.decode();const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
const draw=()=>{gl.useProgram(program);gl.viewport(0,0,800,800);gl.clearColor(.105,.14,.16,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);for(const [key,val]of Object.entries({center:document.querySelector('#normalize').checked?v.height_mm/1000*.449:.075,finish:+document.querySelector('#finish').value,wear:+document.querySelector('#wear').value,lining:+document.querySelector('#lining').value,height:v.height_mm/1000,radius:v.diameter_mm/2000,angle:+document.querySelector('#rotation').value*Math.PI/180,scale:document.querySelector('#normalize').checked?9*155/Math.max(v.height_mm,v.diameter_mm*1.1):9,wet:+document.querySelector('#wet').value,labels:document.querySelector('#labels').checked?1:0}))gl.uniform1f(gl.getUniformLocation(program,key),val);gl.drawArrays(gl.TRIANGLES,0,v.vertices);};views.push(draw);draw();}
fetch('variants.json').then(r=>r.json()).then(async variants=>{for(const v of variants)await make(v);}).catch(e=>{document.querySelector('#cards').textContent=e.message;});for(const id of ['rotation','wet','labels','normalize','finish','wear','lining'])document.querySelector('#'+id).oninput=()=>views.forEach(f=>f());
