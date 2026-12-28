// Explicit offline render: 24 fps, 256 lens/shutter samples, lossless checkpoints.
const exportPanel=document.createElement('section');
exportPanel.innerHTML='<h2>MP4 export · 960×540 · 24 fps · soundtrack included</h2><button id="export-start">Start / resume MP4 render</button> <button id="export-stop">Pause export</button><p id="export-status">Frames save to disk; keep this tab open. Encoding runs automatically after frame 5184.</p>';
document.body.prepend(exportPanel);
let exportRunning=false,exportStop=false;
document.querySelector('#export-stop').onclick=()=>{exportStop=true;};
document.querySelector('#export-start').onclick=async()=>{
 if(exportRunning||baking||!wide)return;
 exportRunning=true;exportStop=false;baking=true;bakeCancel=false;playing=false;audio.pause();mode.value='wide';
 document.querySelector('#dof').checked=true;document.querySelector('#glass-paths').checked=false;document.querySelector('#shutter-angle').value='180';document.querySelectorAll('.debris-toggle').forEach(x=>x.checked=true);cacheCanvas.style.display='none';
 const controls=[...document.querySelectorAll('nav input,nav select,nav button,#time,.debris-toggle,#lens-samples,#render-still,#bake,#cancel-bake,#bake-duration,#export-start')];controls.forEach(x=>x.disabled=true);
 const display=document.querySelector('#export-status'),capture=document.createElement('canvas');capture.width=960;capture.height=540;const ctx=capture.getContext('2d');
 const pixels=new Uint8Array(960*540*4),flipped=new Uint8ClampedArray(pixels.length);let wake;
 try{
  try{wake=await navigator.wakeLock.request('screen');}catch(_){}
  const checkpoint=await fetch('/export/status',{cache:'no-store'}).then(r=>r.json()),start=checkpoint.frames,started=performance.now();
  for(let frame=start;frame<5184&&!exportStop;frame++){
   slider.value=frame/24;
   for(let sample=0;sample<256;sample+=2){
    if(exportStop)break;
    lensBatch={start:sample,count:2,total:256};draw();gl.finish();
    display.textContent=`Frame ${frame+1}/5184 · sample ${sample+2}/256 · soundtrack will be muxed automatically`;
    if(sample===254)gl.readPixels(0,0,960,540,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    await new Promise(requestAnimationFrame);
   }
   lensBatch=null;if(exportStop)break;
   for(let y=0;y<540;y++)flipped.set(pixels.subarray((539-y)*960*4,(540-y)*960*4),y*960*4);
   ctx.putImageData(new ImageData(flipped,960,540),0,0);
   const blob=await new Promise(resolve=>capture.toBlob(resolve,'image/png'));if(!blob)throw Error('Frame encoding failed');
   const result=await fetch('/export/frame/'+frame,{method:'POST',body:blob});if(!result.ok)throw Error('Checkpoint failed: '+result.status);
   const seconds=(performance.now()-started)/1000/(frame-start+1);display.textContent=`Saved ${frame+1}/5184 · ${seconds.toFixed(1)} seconds/frame · estimated ${((5183-frame)*seconds/3600).toFixed(1)} hours remaining`;
  }
  display.textContent=exportStop?'Paused. Saved frames are preserved; Start / resume continues.':'All frames saved. Encoding H.264 + AAC soundtrack; check /export/status, then download /export.mp4.';
 }catch(e){display.textContent='Export stopped: '+e.message+'. Saved frames are preserved.';}
 finally{lensBatch=null;exportRunning=false;baking=false;controls.forEach(x=>x.disabled=false);if(wake)await wake.release();}
};
