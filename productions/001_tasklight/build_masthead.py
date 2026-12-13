"""Prepare a bounded browser render of the authored scene for docs artwork.

Run build_scene.py first. Export via masthead.html's PNG download link.
Only still artwork is promoted to docs, never the private scene source/data.
"""
import json
from pathlib import Path
out=Path('build/scenes/001_tasklight')
s=(out/'preview-data.js').read_text()
data=json.loads(s[s.index('=')+1:].strip().rstrip(';'))
(out/'masthead-data.js').write_text('const scene='+json.dumps({'look':data['look'],'rest':data['rest']},separators=(',',':'))+';')
(out/'masthead.html').write_text('''<!doctype html><meta charset="utf-8"><title>Waxworks masthead composition</title><style>body{background:#182128;color:#eee;font:16px system-ui;margin:24px}canvas{width:100%;max-width:1200px;height:auto;display:block}a{color:#f4ba5d}</style><h1>Scene 001 · First light</h1><p>Authored scene geometry · inspection lighting · static documentation masthead</p><canvas id="hero" width="2400" height="1000"></canvas><a id="download" download="masthead-scene001.png">Download masthead PNG</a><script src="masthead-data.js"></script><script src="material_renderer.js"></script><script>
const canvas=document.querySelector('#hero'),ctx=canvas.getContext('2d');const W=1200,H=500,dpr=2;ctx.scale(dpr,dpr);
const bg=ctx.createLinearGradient(0,0,W,H);bg.addColorStop(0,'#111b22');bg.addColorStop(.6,'#24323a');bg.addColorStop(1,'#39434a');ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
const glow=ctx.createRadialGradient(860,230,10,860,230,500);glow.addColorStop(0,'#544a36');glow.addColorStop(1,'#27343c00');ctx.fillStyle=glow;ctx.fillRect(0,0,W,H);
const renderer=createMaterialRenderer(scene);if(!renderer)throw Error('WebGL renderer unavailable');renderer.draw(ctx,[{x:.48,asset:scene.rest}],W,H,dpr,400,550,-.25,.32,false,true,1,-.7);
const fade=ctx.createLinearGradient(0,0,580,0);fade.addColorStop(0,'#111b22');fade.addColorStop(.6,'#111b22f0');fade.addColorStop(1,'#111b2200');ctx.fillStyle=fade;ctx.fillRect(0,0,580,H);
document.querySelector('#download').href=canvas.toDataURL('image/png');
</script>''')
print(out/'masthead.html')
