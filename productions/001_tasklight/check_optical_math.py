"""Run the prototype's actual JavaScript ray math in macOS JavaScriptCore, without a browser."""
import ctypes as c
from pathlib import Path

lib=c.CDLL('/System/Library/Frameworks/JavaScriptCore.framework/JavaScriptCore')
for name,args,result in [('JSGlobalContextCreate',[c.c_void_p],c.c_void_p),('JSStringCreateWithUTF8CString',[c.c_char_p],c.c_void_p),('JSEvaluateScript',[c.c_void_p,c.c_void_p,c.c_void_p,c.c_void_p,c.c_int,c.POINTER(c.c_void_p)],c.c_void_p),('JSValueToStringCopy',[c.c_void_p,c.c_void_p,c.POINTER(c.c_void_p)],c.c_void_p),('JSStringGetUTF8CString',[c.c_void_p,c.c_char_p,c.c_size_t],c.c_size_t)]:
    f=getattr(lib,name)
    f.argtypes=args
    f.restype=result
root=Path(__file__).parent
source=Path('build/scenes/001_tasklight/optical-data.js').read_text()
source+="const document={querySelector:()=>({getContext:()=>null})}; const requestAnimationFrame=f=>f();\n"
source+=(root/'optical.js').read_text().split('const profileCode=')[0]
source+='''
function assert(v,msg){if(!v)throw Error(msg);}
const wall=hit([.1,0,.08],[-1,0,0]);assert(wall&&Math.abs(wall.t-.062662)<.001,'outer wall intersection');
const capZ=(optical.cap[1]+optical.cap[2])/2+optical.cap_offset[2];assert(capHit([.1,optical.cap_offset[1],capZ],[-1,0,0])<.1,'cap blocks side ray');capLift=.046;assert(capHit([.1,optical.cap_offset[1],capZ],[-1,0,0])>1e8,'lift clears neck');capLift=0;
const th=optical.thread;const ridge=hit([.1,0,th[1]+th[2]],[-1,0,0]),valley=hit([.1,0,th[1]+th[2]*.5],[-1,0,0]);assert(Math.abs(ridge.t-(.1-th[0]-th[3]-th[4]))<1e-5,'thread crest extends glass boundary');assert(Math.abs(valley.t-(.1-th[0]))<1e-5,'thread valley joins neck');
const L=optical.label,front=[Math.cos(L[3]),Math.sin(L[3]),0];assert(labelHit([front[0]*.1,front[1]*.1,.06],[-front[0],-front[1],0])<.1,'paper intercepts front ray');assert(labelHit([front[0]*.1,front[1]*.1,.13],[-front[0],-front[1],0])>1e8,'shoulder remains uncovered');
const savedLiquid={...liquid};assert(medium([0,0,liquid.bottom_m+.005])===2,'filled cavity is liquid');assert(medium([0,0,optical.bottle_height-.001])===0,'headspace is air');const surface=hit([0,0,liquid.height_m+.01],[0,0,-1]);assert(surface&&Math.abs(surface.t-.01)<1e-5,'meniscus centre intersection');const glassToLiquid=bend(norm([-.8,.6,0]),[1,0,0],1.5,1.333);assert(Math.abs(glassToLiquid.d[1]-.6*1.5/1.333)<1e-8,'glass liquid Snell law');liquid.enabled=false;assert(medium([0,0,.02])===0,'empty bottle air');liquid=savedLiquid;
const airToGlass=bend(norm([-.8,.6,0]),[1,0,0]);assert(Math.abs(airToGlass.d[1]-.4)<1e-9,'Snell law');
assert(coefficients[2]>coefficients[0],'blue absorption stronger');
(async()=>{const on=await photons(optical.light,true,true),clear=await photons(optical.light,false,true),off=await photons(optical.light,true,false);assert(on.deposits>0,'caustic paths reach desk');assert(on.capDeposits>0,'cap receives refracted light');assert(on.capPixels.some((v,i)=>i%4!==3&&v>0),'cap map contains light');assert(off.capDeposits===0,'lamp off removes cap caustic');assert(off.deposits===0,'lamp off removes caustic');assert(on.pixels.some((v,i)=>v!==clear.pixels[i]),'absorption affects caustic');globalThis.result=JSON.stringify({deposits:on.deposits,checks:'passed'});})();
'''
context=lib.JSGlobalContextCreate(None)
exception=c.c_void_p()
lib.JSEvaluateScript(context,lib.JSStringCreateWithUTF8CString(source.encode()),None,None,1,c.byref(exception))
value=exception.value or lib.JSEvaluateScript(context,lib.JSStringCreateWithUTF8CString(b'globalThis.result || "PENDING"'),None,None,1,c.byref(exception))
string=lib.JSValueToStringCopy(context,value,None)
buffer=c.create_string_buffer(4096)
lib.JSStringGetUTF8CString(string,buffer,len(buffer))
print(buffer.value.decode())
if exception.value or b'passed' not in buffer.value:
    raise SystemExit(1)
