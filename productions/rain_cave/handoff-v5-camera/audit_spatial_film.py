"""Independent picture clock and AAC alignment checks for the riverbed edition."""
from pathlib import Path
import sys,json,subprocess,hashlib,zipfile,shutil
import numpy as np
from scipy import signal
import imageio_ffmpeg
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from spatial_remix import OUT,decode,digest,load,save
ff=imageio_ffmpeg.get_ffmpeg_exe()
source=Path(load(OUT/'inputs/verified-film-inputs.json')['movieSource'])
target=OUT/'riverbed-camera-mix.mp4'
records=[]
for label,path in [('original',source),('spatial',target)]:
    result=subprocess.run([ff,'-v','error','-i',str(path),'-map','0:v:0','-c:v','copy','-f','framecrc','-'],capture_output=True,text=True,check=True)
    (OUT/f'{label}-video-framecrc.txt').write_text(result.stdout)
    records.append([line.strip() for line in result.stdout.splitlines() if line and not line.startswith('#')])
assert records[0]==records[1] and len(records[0])==5184
# Decode the muxed preview using its edit-list/priming metadata. Correct AAC
# presentation offset should align this PCM to the authoritative master at t=0.
r=subprocess.run([ff,'-v','error','-i',str(target),'-map','0:a:0','-f','f32le','-acodec','pcm_f32le','-'],capture_output=True,check=True)
aac=np.frombuffer(r.stdout,dtype='<f4').reshape(-1,2)
master=decode(OUT/'master.wav')
assert aac.shape==master.shape,(aac.shape,master.shape)
checks=[]
for start,end in [(1,6),(84,89),(148,153),(196,201)]:
    a=master[start*48000:end*48000].mean(axis=1)
    b=aac[start*48000:end*48000].mean(axis=1)
    corr=signal.correlate(b,a,method='fft');lags=signal.correlation_lags(len(b),len(a))
    lag=int(lags[np.argmax(corr)])
    assert abs(lag)<=1,(start,lag)
    checks.append(dict(startSeconds=start,endSeconds=end,decodedAacLagSamples=lag,normalizedCorrelation=float(np.dot(a,b)/np.sqrt(np.dot(a,a)*np.dot(b,b)))))
levels=[]
for start,end in [(0,12),(20,84),(84,148),(148,196),(196,211)]:
    def segment(name):
        # Bounded independent PCM24 reader.
        with (OUT/f'{name}.wav').open('rb') as f:
            f.seek(68+start*48000*6)
            raw=np.frombuffer(f.read((end-start)*48000*6),dtype='u1').reshape(-1,3).astype('i4')
        v=raw[:,0]|raw[:,1]<<8|raw[:,2]<<16
        return np.where(v>=2**23,v-2**24,v)/2**23
    rain=segment('rain');music=sum(segment(k) for k in ['glass','tins','wind'])
    levels.append(dict(startSeconds=start,endSeconds=end,rainRelativeToForegroundDb=float(10*np.log10(np.mean(rain*rain)/np.mean(music*music)))))
assert all(x['rainRelativeToForegroundDb']<-10 for x in levels)
report=dict(status='passed',identicalVideoPacketCrcPtsDtsAndDuration=True,displayedFrames=5184,decodedAacFrames=len(aac),durationSeconds=len(aac)/48000,aacAlignmentChecks=checks,rainBackgroundLevels=levels,notes='Video-copy timestamps, payload checksums and frame durations identical; AAC edit-list-aware decoded samples align with master within one sample. WAV master remains authoritative.')
save(OUT/'film-alignment-validation.json',report)
shutil.copy2(__file__,OUT/'audit_spatial_film.py')
run=load(OUT/'run.json');run['additionalValidationCommand']='.venv/bin/python local-music/songs/cave-of-small-hours/audit_spatial_film.py'
run['files']={str(p.relative_to(OUT)):dict(sha256=digest(p),bytes=p.stat().st_size) for p in OUT.rglob('*') if p.is_file() and p.name!='run.json'}
(OUT/'run.json').write_text(json.dumps(run,indent=2)+'\n')
archive=OUT.parent/'cave-of-small-hours-v5-riverbed-waxworks.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file() and p.suffix!='.mp4':z.write(p,str(p.relative_to(OUT)))
print(json.dumps(report),flush=True)
