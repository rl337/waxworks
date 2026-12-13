"""Independent delivery checks; run after compose.py."""
from pathlib import Path
import sys,json,math,zipfile
import numpy as np
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from submediant.mastering_dsp import independent_true_peak
from submediant.luthier_vessels import VesselStudyOptions
from submediant.luthier_can_contact import CanContactRenderer,CanContactOptions
from luthier_vessel_study import restore,digest
P=ROOT/'build/music/cave-of-small-hours/v4'
s=json.loads((P/'composition.json').read_text()); t=json.loads((P/'animation-timeline.json').read_text())
from ground_rain import response
old=json.loads((P.parent/'v1/composition.json').read_text())
assert all(s[k]==old[k] for k in old)
assert len(s['groundRain']['events'])==len(t['groundRain']['events'])
rledger=json.loads((P/'ground-rain-renderer-ledger.json').read_text())
assert len(rledger)==len(s['groundRain']['events'])
for e,c,r in zip(s['groundRain']['events'],t['groundRain']['events'],rledger):
 assert all(c[k]==v for k,v in e.items())
 assert r['eventId']==e['id'] and r['impactFrame']==e['impactFrame']
 assert r['dryResponseEndFrame']==e['impactFrame']+len(response(e))*2==c['dryResponseEndFrame']
 assert 0<=c['drop']['releaseFrame']<e['impactFrame']<r['dryResponseEndFrame']<216*48000
 p=np.array(c['drop']['releasePosition_m']); q=np.array(e['contactPosition_m'])
 assert np.allclose(p+[0,0,-.5*9.81*.36**2],q,atol=1e-12)
 assert -1.8<=q[0]<=1.8 and -2.8<=q[1]<=-.65 and q[2]==0
assert len({e['id'] for e in s['groundRain']['events']})==len(rledger)
assert s['groundRain']['controls']==t['groundRain']['controls']
prior=json.loads((P.parent/'v3/composition.json').read_text())
assert s['groundRain']['controls']==prior['groundRain']['controls']
for new,old in zip(s['groundRain']['events'],prior['groundRain']['events']):
 assert new['surfaceId']=='wet_sand'
 assert all(new[k]==v for k,v in old.items() if k!='surfaceId')
assert len(s['groundRain']['events'])==len(prior['groundRain']['events'])
objects={o['id']:o for o in s['objects']}
renderer=CanContactRenderer(VesselStudyOptions(),CanContactOptions(enabled=True))
ledger=[]
for e,c in zip(s['impacts'],t['impacts']):
 assert all(c[k]==v for k,v in e.items())
 b=restore(objects[e['objectId']]['body']); n=12
 pulse=np.sin(np.pi*(np.arange(n)+.5)/n); pulse/=pulse.sum()
 sound=renderer.contact_response(b,pulse,e['seed'])
 end=e['impactFrame']+len(sound)*2
 assert c['audioEndFrame']==end
 drop=c['drop']; start=np.array(drop['releasePosition_m']); contact=np.array(drop['contactPosition_m'])
 assert np.allclose(start+[0,0,-.5*9.81*.32**2],contact,atol=1e-12)
 assert drop['releaseFrame']>=0
 ledger.append(dict(eventId=e['id'],objectId=e['objectId'],impactFrame=e['impactFrame'],dryResponseEndFrame=end,caveResponseEndFrame=end+round(2.7*48000)-2))
assert t['wind']==s['wind']
for w in s['wind']:
 knots=w['knots']; assert knots[0][1]==knots[-1][1]==0
 assert all(a[0]<b[0] for a,b in zip(knots,knots[1:]))
for pos in [0,32,128]:
 x=np.zeros(129); x[pos]=1; y=resample_poly(x,2,1)
 assert len(y)==258 and np.argmax(abs(y))==pos*2
# Unchanged original source audio, allowing only the common master-gain change and TPDF.
newgain=json.loads((P/'validation.json').read_text())['commonGain']
oldgain=json.loads((P.parent/'v1/validation.json').read_text())['commonGain']
def decode_block(f,frames):
 raw=np.frombuffer(f.read(frames*6),dtype=np.uint8).reshape(-1,3).astype(np.int32)
 v=raw[:,0]|raw[:,1]<<8|raw[:,2]<<16
 return np.where(v>=2**23,v-2**24,v)/2**23
original_audio_error=0.
for name in ['glass','tins','wind']:
 with (P/f'{name}.wav').open('rb') as new,(P.parent/f'v1/{name}.wav').open('rb') as previous:
  new.seek(68); previous.seek(68)
  while True:
   a=decode_block(new,4096); b=decode_block(previous,4096)
   if not len(a): break
   original_audio_error=max(original_audio_error,float(np.max(abs(a/newgain-b/oldgain))))
assert original_audio_error<1e-6
levels=[]
for start,end in [(0,12),(20,84),(84,148),(148,196),(196,211)]:
 def section(name):
  with (P/f'{name}.wav').open('rb') as f:
   f.seek(68+start*48000*6)
   return decode_block(f,(end-start)*48000)
 rain=section('rain'); foreground=sum(section(n) for n in ['glass','tins','wind'])
 db=float(10*np.log10(np.mean(rain*rain)/np.mean(foreground*foreground)))
 assert db < -12
 levels.append(dict(startSeconds=start,endSeconds=end,rainRelativeToForegroundDb=db))
from scipy.signal import welch
spectra={}
for version in ['v3','v4']:
 with (P.parent/version/'rain.wav').open('rb') as f:
  f.seek(68+100*48000*6)
  audio=decode_block(f,20*48000).reshape(-1,2).mean(axis=1)
 frequencies,power=welch(audio,48000,nperseg=4096)
 spectra[version]=dict(centroidHz=float(np.sum(frequencies*power)/np.sum(power)),energyAbove2500Fraction=float(np.sum(power[frequencies>2500])/np.sum(power)))
assert spectra['v4']['centroidHz']<spectra['v3']['centroidHz']*.6
assert spectra['v4']['energyAbove2500Fraction']<spectra['v3']['energyAbove2500Fraction']*.1
peaks={}
for name in ['master','glass','tins','wind','rain','cave']:
 p=P/f'{name}.wav'
 with p.open('rb') as f:
  header=f.read(68)
  assert header[:4]==b'RIFF' and header[60:64]==b'data'
  assert p.stat().st_size==68+10368000*6
  raw=np.frombuffer(f.read(),dtype=np.uint8).reshape(-1,3).astype(np.int32)
  v=raw[:,0]|raw[:,1]<<8|raw[:,2]<<16
  signed=np.where(v>=2**23,v-2**24,v)
  assert not np.any((signed==-2**23)|(signed==2**23-1))
  data=(signed/2**23).reshape(-1,2)
  assert len(data)==10368000
  peaks[name]=dict(samplePeak=float(np.max(abs(data))),estimatedTruePeak8x=independent_true_peak(data))
  del raw,v,signed,data
assert peaks['master']['estimatedTruePeak8x']<.9
with (P/'master.wav').open('rb') as f:
 f.seek(68+(10368000-24000)*6)
 final=decode_block(f,24000)
 assert np.max(abs(final))<=2/2**23

# Explicitly distinguish dry finite modal support from reflections in the consumer contract.
t['clock']['audioEndFrameMeaning']='per-impact dry finite modal response end; cave response may continue for a further 129598 frames (2.7s minus one native sample)'
(P/'animation-timeline.json').write_text(json.dumps(t,indent=2)+'\n')
(P/'renderer-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
audit=dict(rainSpectralComparison=spectra,unchangedRainTimingAndDensity=True,reconstructionWorstCaseTolerance=9/2**23,reconstructionBoundReason='Five stems plus master; each TPDF quantization error bounded by 1.5 LSB: 6 times 1.5 = 9 LSB.',originalDryAudioErrorAfterUndoingCommonGain=original_audio_error,rainRelativeLevels=levels,finalHalfSecondBelowMinus132dB=True,groundRainImpactCount=len(rledger),unchangedOriginalComposition=True,status='passed',decodedPeaks=peaks,decodedFrameCount=10368000,trajectoryChecks=len(ledger),exactRendererEventCorrespondence=True,windCurveIdentity=True,srcBoundaryImpulseChecks=[0,32,128],finiteModalCutoff='2 amplitude T60 after drive end: -120dB envelope relative to onset; not infinite-support physics',staticSceneSchema='Waxworks actual SceneComposition parser round-trip passed separately, 30 placements',auditionStatus='User audition required for emotional reading; numerical section levels and scored harmony/rhythm checked')
(P/'delivery-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
(P/'validate.py').write_bytes(Path(__file__).read_bytes())
run=json.loads((P/'run.json').read_text()); run['additionalValidationCommand']='.venv/bin/python local-music/songs/cave-of-small-hours/validate.py'
run['files']={p.name:dict(sha256=digest(p),bytes=p.stat().st_size) for p in P.iterdir() if p.is_file() and p.name!='run.json'}
(P/'run.json').write_text(json.dumps(run,indent=2)+'\n')
archive=P.parent/'cave-of-small-hours-v4-waxworks.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for p in sorted(P.iterdir()): z.write(p,p.name)
print(json.dumps(audit),flush=True)
