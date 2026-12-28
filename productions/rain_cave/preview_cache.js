// Bounded, persistent frame cache. Frames retain score time; playback uses the original audio clock.
const cacheRevision='opening-focus-v11',cacheFps=12;
let cacheDb,baking=false,bakeCancel=false,bakeSamples=1,bakeFrame=0,cachePending=false,cacheShown=-1;
const cacheCanvas=document.querySelector('#cache-view'),cacheContext=cacheCanvas.getContext('2d');
const cacheStatus=document.querySelector('#cache-status');
const cacheReady=new Promise((resolve,reject)=>{const request=indexedDB.open('waxworks-preview-cache',1);request.onupgradeneeded=()=>request.result.createObjectStore('frames');request.onsuccess=()=>{cacheDb=request.result;resolve();};request.onerror=()=>reject(request.error);});
function frameKey(frame){return `${cacheRevision}:${canvas.width}x${canvas.height}:${document.querySelector("#shutter-angle").value}:${document.querySelector('#dof').checked}:${document.querySelector('#glass-paths').checked}:${[...document.querySelectorAll(".debris-toggle")].map(e=>e.checked?1:0).join("")}:${frame}`;}
async function cachedFrame(frame){await cacheReady;return new Promise((resolve,reject)=>{const r=cacheDb.transaction('frames').objectStore('frames').get(frameKey(frame));r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
async function saveFrame(frame,blob){await cacheReady;return new Promise((resolve,reject)=>{const tx=cacheDb.transaction('frames','readwrite');tx.objectStore('frames').put(blob,frameKey(frame));tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);});}
async function presentPreview(t){
 if(baking||cachePending)return;
 const frame=Math.floor(t*cacheFps);
 if(frame===cacheShown)return;cacheShown=frame;
 if(!document.querySelector('#cached').checked){cacheCanvas.style.display='none';draw();return;}
 cachePending=true;
 try{const blob=await cachedFrame(frame);if(blob){const bitmap=await createImageBitmap(blob);cacheContext.drawImage(bitmap,0,0,cacheCanvas.width,cacheCanvas.height);bitmap.close();cacheCanvas.style.display='block';status.textContent=`${t.toFixed(2)} / 216 s · cached playback · 12 fps`;document.querySelector('#seconds').value=t.toFixed(3);}else{cacheCanvas.style.display='none';draw();}}
 catch(e){cacheCanvas.style.display='none';draw();cacheStatus.textContent='Cache unavailable: '+e.message;}
 finally{cachePending=false;}
}
document.querySelector('#cancel-bake').onclick=()=>{bakeCancel=true;};
document.querySelector('#cached').onchange=()=>{cacheShown=-1;presentPreview(+slider.value);};
document.querySelector('#bake').onclick=async()=>{
 if(baking||!wide)return;
 playing=false;audio.pause();document.querySelector('#play').textContent='Play';mode.value='wide';baking=true;bakeCancel=false;cacheCanvas.style.display='none';
 const start=Math.floor(+slider.value*cacheFps),end=Math.min(216*cacheFps,Math.ceil((+slider.value+ +document.querySelector('#bake-duration').value)*cacheFps));
 let bytes=0,completed=0;bakeSamples=+document.querySelector('#lens-samples').value;
 const controls=[...document.querySelectorAll('nav input,nav select,nav button,#time,.debris-toggle,#lens-samples,#render-still,#bake-duration')];controls.forEach(e=>e.disabled=true);
 try{for(let frame=start;frame<end&&!bakeCancel;frame++){
  slider.value=frame/cacheFps;bakeFrame=frame;await renderOpticalFrame(bakeSamples,(done,total)=>cacheStatus.textContent=`Frame ${completed+1}/${end-start} · lens samples ${done}/${total}`);if(bakeCancel)break;
  const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.93));if(!blob)throw Error('Frame encoding failed');bytes+=blob.size;if(bytes>128*1024*1024)throw Error('128 MiB per-bake budget reached; completed frames retained');
  await saveFrame(frame,blob);completed++;cacheStatus.textContent=`Baking ${completed}/${end-start} frames · ${(bytes/1048576).toFixed(1)} MiB · ${bakeSamples} lens samples · ${bakeSamples*2} optical paths/pixel`;
  await new Promise(requestAnimationFrame);
 }
 cacheStatus.textContent=`${bakeCancel?'Stopped':'Baked'} ${completed} frames from ${(start/cacheFps).toFixed(2)} s. Cached playback follows the score clock.`;
 }catch(e){cacheStatus.textContent='Bake stopped: '+e.message;}
 finally{baking=false;bakeSamples=1;controls.forEach(e=>e.disabled=false);slider.value=start/cacheFps;audio.currentTime=+slider.value;cacheShown=-1;presentPreview(+slider.value);}
};

document.querySelector('#render-still').onclick=async()=>{
 if(baking||!wide)return;
 playing=false;audio.pause();document.querySelector('#play').textContent='Play';mode.value='wide';baking=true;bakeCancel=false;cacheCanvas.style.display='none';
 const controls=[...document.querySelectorAll('nav input,nav select,nav button,#time,.debris-toggle,#lens-samples,#render-still,#bake-duration')];controls.forEach(e=>e.disabled=true);
 const samples=+document.querySelector('#lens-samples').value;
 try{await renderOpticalFrame(samples,(done,total)=>cacheStatus.textContent=`Optical still · ${done}/${total} lens samples`);
 if(!bakeCancel){const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.95));if(blob)await saveFrame(Math.floor(+slider.value*cacheFps),blob);cacheStatus.textContent=`Optical still complete · ${samples} lens samples · ${samples*2} glass paths/pixel`;}
 else cacheStatus.textContent='Optical still stopped; partial samples shown.';
 }catch(e){cacheStatus.textContent='Optical still failed: '+e.message;}
 finally{baking=false;controls.forEach(e=>e.disabled=false);}
};
