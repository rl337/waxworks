"""Resumable localhost-only PNG sequence receiver and automatic H.264/AAC mux."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import json, re, threading, subprocess, time, os
from PIL import Image
import imageio_ffmpeg
ROOT=repo_root()
WEB=ROOT/'build/scenes/rain_cave'
OUT=ROOT/'build/renders/rain-cave-v11'
FRAMES=OUT/'frames'
TOTAL=5184
STATE={'phase':'ready','frames':0,'total':TOTAL,'fps':24,'samples':256,'width':960,'height':540}
LOCK=threading.Lock()
def save():
    tmp=OUT/'status.tmp';tmp.write_text(json.dumps(STATE,indent=2));tmp.replace(OUT/'status.json')
def encode():
    with LOCK:STATE['phase']='encoding';save()
    command=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-framerate','24','-i',str(FRAMES/'%06d.png'),'-i',str(WEB/'listen.wav'),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-af','apad','-t','216','-movflags','+faststart',str(OUT/'rain-cave.mp4')]
    with (OUT/'encode.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=log)
    with LOCK:STATE['phase']='complete' if result.returncode==0 else 'encode_failed';save()
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(WEB),**kw)
    def do_GET(self):
        if self.path=='/export/status':
            with LOCK:body=json.dumps(STATE).encode()
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        elif self.path=='/export.mp4' and (OUT/'rain-cave.mp4').exists():
            self.send_response(200);self.send_header('Content-Type','video/mp4');self.send_header('Content-Length',str((OUT/'rain-cave.mp4').stat().st_size));self.end_headers()
            with (OUT/'rain-cave.mp4').open('rb') as f:
                while chunk:=f.read(1048576):self.wfile.write(chunk)
        else:super().do_GET()
    def do_POST(self):
        if self.headers.get('Origin')!='http://127.0.0.1:8773':self.send_error(403);return
        match=re.fullmatch(r'/export/frame/(\d+)',self.path)
        if not match:self.send_error(404);return
        index=int(match[1]);length=int(self.headers.get('Content-Length','0'))
        if not 0<=index<TOTAL or not 0<length<8_000_000:self.send_error(400);return
        with LOCK:
            if index!=STATE['frames']:self.send_error(409);return
            tmp=FRAMES/f'{index:06d}.tmp';tmp.write_bytes(self.rfile.read(length))
            try:
                with Image.open(tmp) as image:
                    if image.format!='PNG' or image.size!=(960,540):raise ValueError('wrong frame format')
                    image.verify()
            except Exception:tmp.unlink(missing_ok=True);self.send_error(400);return
            tmp.replace(FRAMES/f'{index:06d}.png')
            STATE.setdefault('started',time.time());STATE['updated']=time.time();STATE['frames']=index+1;STATE['phase']='rendering';save()
        self.send_response(200);self.end_headers();self.wfile.write(b'ok')
        if index+1==TOTAL:threading.Thread(target=encode,daemon=True).start()
if __name__=='__main__':
    FRAMES.mkdir(parents=True,exist_ok=True)
    while (FRAMES/f"{STATE['frames']:06d}.png").exists():STATE['frames']+=1
    save()
    subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
    if STATE['frames']==TOTAL:threading.Thread(target=encode,daemon=True).start()
    ThreadingHTTPServer(('127.0.0.1',8773),Handler).serve_forever()
