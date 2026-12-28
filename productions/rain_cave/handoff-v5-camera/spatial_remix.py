"""Camera-following open-riverbed edition of the frozen Foley performance.

Local creative producer; does not modify Waxworks or any shared studio interface.
"""
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime,timezone
import copy,hashlib,importlib.util,json,math,shutil,subprocess,sys,wave,zipfile
import numpy as np
from scipy import signal
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from luthier_vessel_study import restore,rng,pan,digest,environment
from submediant.luthier_vessels import VesselStudyOptions,VesselMode
from submediant.luthier_can_contact import CanContactRenderer,CanContactOptions
from submediant.mastering_dsp import write_pcm24,independent_true_peak
from submediant.production_model import BusLayout
WAX=Path('/Users/richard/dev/waxworks')
SCENE=WAX/'build/scenes/rain_cave'
ACCEPTED=WAX/'local-assets/scenes/rain-cave/v1'
RECORD=ACCEPTED/'render-record/manifest.json'
PARENT=ROOT/'build/music/cave-of-small-hours/v4'
OUT=ROOT/'build/music/cave-of-small-hours/v5-riverbed-camera-03'
RATE=24000
CLOCK=48000
FRAMES=216*RATE
CONTROL_RATE=240
SEED=924711

def save(path,value):
    with path.open('x') as f: json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def load(path):return json.loads(path.read_text())

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

@dataclass(frozen=True)
class SpatialOptions:
    reference_distance_m:float=2.5
    soft_radius_m:float=1.
    minimum_gain:float=.35
    maximum_gain:float=1.4

OPTIONS=SpatialOptions()

def spatial_gains(eyes,targets,source,options=OPTIONS):
    eyes=np.asarray(eyes,dtype=float); targets=np.asarray(targets,dtype=float)
    forward=targets-eyes
    assert np.all(np.linalg.norm(forward,axis=-1)>1e-8)
    forward=forward/np.linalg.norm(forward,axis=-1)[...,None]
    right=np.cross(forward,[0.,0.,1.]); length=np.linalg.norm(right,axis=-1)
    assert np.all(length>1e-5),'Vertical camera requires an explicit roll/up basis'
    right/=length[...,None]
    delta=np.asarray(source)-eyes
    distance=np.linalg.norm(delta,axis=-1)
    side=np.clip(np.sum(delta*right,axis=-1)/np.maximum(distance,1e-12),-1,1)
    attenuation=np.clip(math.sqrt(options.reference_distance_m**2+options.soft_radius_m**2)/np.sqrt(distance**2+options.soft_radius_m**2),options.minimum_gain,options.maximum_gain)
    angle=(side+1)*np.pi/4
    gains=attenuation[...,None]*np.stack([np.cos(angle),np.sin(angle)],axis=-1)
    return gains,distance,side

class CameraTrack:
    def __init__(self,records):
        assert len(records)==5185
        self.times=np.arange(5185)/24
        self.eyes=np.array([r['eye'] for r in records])
        self.targets=np.array([r['target'] for r in records])
    def sample(self,times):
        times=np.asarray(times)
        assert np.all((times>=0)&(times<=216))
        return tuple(np.column_stack([np.interp(times,self.times,data[:,i]) for i in range(3)]) for data in [self.eyes,self.targets])
    def gains(self,times,source):return spatial_gains(*self.sample(times),source)

def decode(path):
    with path.open('rb') as f:
        header=f.read(68)
        assert header[:4]==b'RIFF' and header[60:64]==b'data'
        assert int.from_bytes(header[24:28],'little')==48000
        raw=np.frombuffer(f.read(),dtype='u1').reshape(-1,3).astype('i4')
    v=raw[:,0]|raw[:,1]<<8|raw[:,2]<<16
    return (np.where(v>=2**23,v-2**24,v)/2**23).reshape(-1,2)

def freeze_inputs():
    assert not OUT.exists(),'Choose a new run; preserve prior renders'
    edition=load(ACCEPTED/'scene.json'); manifest=load(RECORD)
    movie=WAX/edition['movie_output']
    assert digest(movie)==edition['movie_sha256']
    native=WAX/'local-assets/productions/rain_cave/native'
    # Reproduce the accepted renderer sorting: absolute native sources precede
    # scene entries recorded relative to the Waxworks working directory.
    h=hashlib.sha256(); inventory={}
    files=sorted(list(native.glob('*.py'))+list(native.glob('*.metal')))+sorted([p for p in SCENE.iterdir() if p.suffix in ('.bin','.json','.wav','.svg','.glsl','.vert','.frag')])
    for p in files:
        h.update(p.name.encode())
        with p.open('rb') as f:
            while b:=f.read(1048576):h.update(b)
        inventory[str(p.relative_to(WAX))]=digest(p)
    assert h.hexdigest()==manifest['scene_sha256'],'Built scene differs from accepted film'
    provenance=load(ACCEPTED/edition['score_provenance'])
    assert digest(PARENT/'composition.json')==provenance['source_files_sha256']['composition.json']
    # Verify actual loaded modal/contact implementations against the original run.
    original=load(PARENT/'run.json')
    for name,sha in original['inputs'].items():assert digest(ROOT/name)==sha,('Original synthesis source drift',name)
    OUT.mkdir(parents=True)
    inputs=OUT/'inputs';inputs.mkdir()
    for name in ['camera.json','layout.json','drip-cues.json','review.json','instrument-groups.json']:
        shutil.copy2(SCENE/name,inputs/name)
    shutil.copy2(ACCEPTED/'scene.json',inputs/'accepted-scene.json')
    shutil.copy2(RECORD,inputs/'accepted-render-manifest.json')
    shutil.copy2(native/'scene_package.py',inputs/'waxworks-scene-sampler.py')
    for name in ['composition.json','animation-timeline.json','ground_rain.py','run.json','source.zip']:
        shutil.copy2(PARENT/name,inputs/('parent-'+name))
    save(inputs/'verified-film-inputs.json',dict(acceptedSceneFingerprint=h.hexdigest(),movieSha256=digest(movie),movieSource=str(movie),fingerprintedInputs=inventory))
    return movie

def spatial_tests(camera,positions):
    # Independent channel and distance oracles in a +Y-facing, Z-up camera.
    e=np.array([[0.,0.,1.]])
    t=np.array([[0.,1.,1.]])
    left,_,_=spatial_gains(e,t,[-2,2,1]);right,_,_=spatial_gains(e,t,[2,2,1])
    assert left[0,0]>left[0,1] and right[0,1]>right[0,0]
    assert np.allclose(left,right[:,::-1])
    near,_,_=spatial_gains(e,t,[0,2,1]);far,_,_=spatial_gains(e,t,[0,5,1])
    assert np.linalg.norm(near)>np.linalg.norm(far)
    turned,_,_=spatial_gains(e,np.array([[1.,0.,1.]]),[0,2,1])
    assert turned[0,0]>turned[0,1]
    assert np.isclose(np.linalg.norm(spatial_gains(e,t,[0,2.5,1])[0]),1)
    # Compare gain interpolation with exact accepted-camera interpolation during
    # every moving second, including frame boundaries and midpoints.
    control_times=np.arange(216*CONTROL_RATE+1)/CONTROL_RATE
    probe=np.arange(0,216,1/960)+1/1920
    max_error=0.
    for p in positions.values():
        gains,_,_=camera.gains(control_times,p)
        direct,_,_=camera.gains(probe,p)
        interp=np.column_stack([np.interp(probe,control_times,gains[:,i]) for i in range(2)])
        max_error=max(max_error,float(np.max(abs(direct-interp))))
    assert max_error<.001,max_error
    return dict(channelOrientation=True,rotation=True,nearFar=True,referenceDistanceUnity=True,controlRateHz=CONTROL_RATE,maxGainInterpolationError=max_error,comparisonRateHz=960,absoluteGainErrorBudget=.001)

def produce():
    movie=freeze_inputs(); inputs=OUT/'inputs'
    score=load(inputs/'parent-composition.json'); oldtimeline=load(inputs/'parent-animation-timeline.json')
    layout={o['source_id']:o for o in load(inputs/'layout.json')['objects']}
    cues={e['id']:e for e in load(inputs/'drip-cues.json')}
    assert len(cues)==len(score['impacts'])+len(score['groundRain']['events'])
    camera=CameraTrack(load(inputs/'camera.json'))
    positions={}
    for o in score['objects']:
        placed=layout[o['id']]
        if o['role']=='wind-glass':
            p=list(placed['position_m']);p[2]+=placed['parameters']['height_m']
        else:
            matches=[cues[e['id']]['contactPosition_m'] for e in score['impacts'] if e['objectId']==o['id']]
            if matches:
                assert np.max(np.ptp(matches,axis=0))<1e-10
                p=matches[0]
            else:
                # Silent ensemble members still have a documented world binding.
                p=list(placed['position_m'])
                p[0]+=.48*placed['parameters']['diameter_m']
                p[2]+=placed['parameters']['height_m']
        positions[o['id']]=p
    tests=spatial_tests(camera,positions)
    print('Verified accepted film, all source IDs and spatial math',flush=True)
    source_time=np.arange(216*CONTROL_RATE+1)/CONTROL_RATE
    ids=sorted(positions)
    controls=np.stack([camera.gains(source_time,positions[k])[0] for k in ids])
    np.savez_compressed(OUT/'spatial-controls.npz',object_ids=np.array(ids),frames=np.arange(len(source_time),dtype=np.int64)*(CLOCK//CONTROL_RATE),gains=controls)
    control_lookup={k:controls[i] for i,k in enumerate(ids)}
    def apply(sound,at,key=None,point=None):
        times=(np.arange(len(sound))+at)/RATE
        if key is not None:
            control=control_lookup[key]
            gains=np.column_stack([np.interp(times,source_time,control[:,i]) for i in range(2)])
        else:gains=camera.gains(times,point)[0]
        return sound[:,None]*gains
    renderer=CanContactRenderer(VesselStudyOptions(),CanContactOptions(enabled=True))
    bodies={o['id']:restore(o['body']) for o in score['objects']}
    rain_module=module(inputs/'parent-ground_rain.py','frozen_ground_rain')
    stems={name:np.zeros((FRAMES,2)) for name in ['glass','tins','wind','rain']}
    # Diffuse reflection sends are independent of camera direction/dry distance.
    sends=np.zeros(FRAMES)
    ledger=[]; original_errors={}
    parent_gain=load(PARENT/'validation.json')['commonGain']
    for track in ['glass','tins','wind']:
        baseline=np.zeros((FRAMES,2))
        if track in ['glass','tins']:
            for event in score['impacts']:
                oid=event['objectId']; body=bodies[oid]
                if ('glass' if oid.startswith('glass_') else 'tins')!=track:continue
                cue=cues[event['id']]
                assert cue['impactFrame']==event['impactFrame'] and cue['source']==oid
                pulse=np.sin(np.pi*(np.arange(12)+.5)/12);pulse/=pulse.sum()
                sound=renderer.contact_response(body,pulse,event['seed'])*event['strength']
                at=event['impactFrame']//2;end=at+len(sound)
                assert end<=FRAMES
                stems[track][at:end]+=apply(sound,at,key=oid)
                baseline[at:end]+=pan(sound,body.pan)
                sends[at:end]+=sound
                ledger.append(dict(eventId=event['id'],objectId=oid,impactFrame=event['impactFrame'],dryEndFrame=end*2,monoSourceSha256=hashlib.sha256(sound.astype('<f8').tobytes()).hexdigest(),contactPosition_m=positions[oid]))
        else:
            for w in score['wind']:
                oid=w['objectId'];b=bodies[oid];knots=np.array(w['knots']);start=int(knots[0,0]//2);end=int(knots[-1,0]//2)
                env=np.interp(np.arange(start,end)*2,knots[:,0],knots[:,1])
                drive=rng(w['seed'],w['id']).standard_normal(end-start)*env
                modes=tuple(VesselMode(b.cavity.frequency_hz*r,b.cavity.amplitude_t60_s,g) for r,g in zip(w['harmonicRatios'],w['harmonicGains']))
                sound=renderer.response(modes,drive);end=start+len(sound)
                assert end<=FRAMES
                stems[track][start:end]+=apply(sound,start,key=oid)
                baseline[start:end]+=pan(sound,b.pan);sends[start:end]+=sound
                ledger.append(dict(windId=w['id'],objectId=oid,startFrame=start*2,dryEndFrame=end*2,monoSourceSha256=hashlib.sha256(sound.astype('<f8').tobytes()).hexdigest(),sourcePosition_m=positions[oid]))
        # Verify all original dry source audio before spatial processing against
        # the actual v4 PCM. Only the original final TPDF quantizer differs.
        restored=signal.resample_poly(baseline*parent_gain,2,1,axis=0)
        decoded=decode(PARENT/f'{track}.wav')
        err=float(np.max(abs(restored-decoded)))
        assert err<=1.51/2**23,(track,err)
        original_errors[track]=err
        del baseline,restored,decoded
        print('Rendered and source-verified',track,flush=True)
    rain_baseline=np.zeros((FRAMES,2))
    for e in score['groundRain']['events']:
        cue=cues[e['id']]; assert cue['impactFrame']==e['impactFrame']
        sound=rain_module.response(e)*score['groundRain']['mixGain']
        at=e['impactFrame']//2;end=at+len(sound)
        stems['rain'][at:end]+=apply(sound,at,point=cue['contactPosition_m'])
        rain_baseline[at:end]+=pan(sound,e['pan']);sends[at:end]+=.25*sound
        ledger.append(dict(eventId=e['id'],surfaceId='wet_sand',impactFrame=e['impactFrame'],dryEndFrame=end*2,contactPosition_m=cue['contactPosition_m'],monoSourceSha256=hashlib.sha256(sound.astype('<f8').tobytes()).hexdigest()))
    restored=signal.resample_poly(rain_baseline*parent_gain,2,1,axis=0);decoded=decode(PARENT/'rain.wav')
    original_errors['rain']=float(np.max(abs(restored-decoded)))
    assert original_errors['rain']<=1.51/2**23
    del rain_baseline,restored,decoded
    ir=np.zeros((round(.18*RATE),2))
    # Quiet outdoor support/ground scattering hypothesis; no room or cave tail.
    for seconds,gain in [(.018,.028),(.043,.017),(.079,.010),(.13,.005)]:
        ir[round(seconds*RATE),0]=gain
        ir[round((seconds+.004)*RATE),1]=gain*.92
    wet=np.column_stack([signal.fftconvolve(sends/np.sqrt(2),ir[:,c]) for c in range(2)])
    assert np.max(abs(wet[FRAMES:]))<1e-14
    stems['outdoor_reflections']=wet[:FRAMES]
    mix=sum(stems.values());peak=independent_true_peak(mix);gain=.82/peak
    del mix,wet,sends
    print('Spatial mix complete; exporting audio',flush=True)
    master=None
    for i,(name,data) in enumerate(stems.items()):
        audio=signal.resample_poly(data*gain,2,1,axis=0)
        assert len(audio)==216*CLOCK
        meta=write_pcm24(OUT/f'{name}.wav',audio,CLOCK,BusLayout.STEREO,SEED+i)
        assert meta['clippedSamples']==0
        if master is None:master=audio.copy()
        else:master+=audio
        del audio
    assert independent_true_peak(master)<.9
    assert write_pcm24(OUT/'master.wav',master,CLOCK,BusLayout.STEREO,SEED+99)['clippedSamples']==0
    with wave.open(str(OUT/'listen.wav'),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(CLOCK)
        f.writeframes(np.rint(master*32767).astype('<i2').tobytes())
    save(OUT/'composition.json',score)
    save(OUT/'renderer-ledger.json',ledger)
    spatial=dict(environment='open field along a riverbed; historical cave names identify prior files only',cameraFile='inputs/camera.json',cameraHz=24,frameMapping='5185 boundary samples t=i/24, displayed picture frame1=t0, frame5184=t5183/24; endpoint216s',interpolation='linear eye/target between accepted camera samples; no roll, Z-up basis',panning='equal power; side=dot(unit(source-eye), normalized(cross(normalized(target-eye),Zup)))',distance=dict(reference_m=2.5,softRadius_m=1,formula='clamp(sqrt(2.5^2+1)/sqrt(distance^2+1),0.35,1.4)',floor='artistic audibility floor for off-camera music, no calibrated pressure'),controls=dict(path='spatial-controls.npz',rateHz=CONTROL_RATE,interpolation='linear channel amplitude at sample time; arrays object_ids, frames and gains[object,control,channel]',rain='camera interpolated per audio sample at each accepted ground contact'),timing='contacts unchanged; no propagation delay, Doppler, time stretch or lens/focus-dependent gain',reflections='short quiet independent diffuse ground/support taps 18–134ms, no cave tail; not ray-traced',sources=[dict(objectId=k,position_m=positions[k],instrumentGroup=layout[k]['instrument_group']) for k in ids])
    save(OUT/'spatial-mix.json',spatial)
    timeline=copy.deepcopy(oldtimeline)
    timeline['status']='Film-matched spatial remix of accepted Waxworks scene; explicit camera metadata, original music unchanged'
    timeline['composition']=dict(path='composition.json',sha256=digest(OUT/'composition.json'))
    timeline['master']=dict(path='master.wav',sha256=digest(OUT/'master.wav'))
    timeline['spatialMix']=dict(path='spatial-mix.json',sha256=digest(OUT/'spatial-mix.json'))
    timeline['audioStems']={k:k+'.wav' for k in stems}
    timeline['clock']['audioEndFrameMeaning']='per-impact dry finite modal response end; outdoor reflection taps add at most 6432 audio frames (134ms), with no cave tail'
    timeline['groundRain']['outdoorReflectionSend']=timeline['groundRain'].pop('caveSend')
    timeline['staticScene']='waxworks-scene.json'
    for e in timeline['impacts']+timeline['groundRain']['events']:
        cue=cues[e['id']]
        assert e['impactFrame']==cue['impactFrame']
        e['drop']=dict(releaseFrame=cue['releaseFrame'],contactFrame=cue['impactFrame'],releasePosition_m=[cue['x'],cue['y'],cue['roof']],contactPosition_m=cue['contactPosition_m'],trajectory='accepted Waxworks ballistic path from roof/source anchor; original subframe contact retained')
    timeline['modelLimits']=[m.replace('Cave IR is authored, not geometric.','Outdoor short reflections are authored, not geometric.') for m in timeline['modelLimits']]
    timeline['coordinates']=dict(units='metres',up='+Z',positions='world coordinates from accepted Waxworks layout and contact cues',environment='open field along riverbed')
    save(OUT/'animation-timeline.json',timeline)
    static=load(PARENT/'waxworks-scene.json')
    for p in static['placements']:p['location_m']=layout[p['placement_id']]['position_m']
    static['summary']='Accepted riverbed object positions; historical scene ID retained for source identity.'
    save(OUT/'waxworks-scene.json',static)
    # Actual final decoded stem reconstruction, frame counts and peaks.
    decoded=decode(OUT/'master.wav');summed=np.zeros_like(decoded);peaks={}
    for name in stems:
        x=decode(OUT/f'{name}.wav');assert x.shape==decoded.shape
        peaks[name]=float(np.max(abs(x)));summed+=x;del x
    reconstruction=float(np.max(abs(decoded-summed)));assert reconstruction<=9/2**23
    truepeak=independent_true_peak(decoded);assert truepeak<.9
    assert np.max(abs(decoded[-CLOCK//2:]))<=2/2**23
    del decoded,summed,master,stems
    report=dict(status='audio_passed',spatialTests=tests,unchangedSourcePcmMaxErrors=original_errors,sourcePcmTolerance=1.51/2**23,originalCompositionSha256=digest(PARENT/'composition.json'),retainedCompositionSha256=digest(OUT/'composition.json'),vesselImpacts=len(score['impacts']),rainImpacts=len(score['groundRain']['events']),windEnvelopes=len(score['wind']),ledgerEntries=len(ledger),durationSeconds=216,frames=216*CLOCK,commonGain=gain,preGainTruePeak=peak,decodedTruePeak=truepeak,decodedStemPeaks=peaks,decodedReconstructionError=reconstruction,reconstructionTolerance=9/2**23,finalHalfSecondSilentExceptDither=True)
    save(OUT/'audio-validation.json',report)
    shutil.copy2(__file__,OUT/'spatial_remix.py')
    (OUT/'README.md').write_text('''# Riverbed — camera-following audio edition\n\n216s, stereo 48kHz/24-bit. Original title and cave-named filenames are historical: the setting is an open field along a riverbed.\n\nmaster.wav replaces the movie soundtrack at t=0 with no offset. listen.wav is the audition. Direct glass/tins/wind/rain follow the accepted film camera and actual source locations. The wet-sand rain remains underneath the music. outdoor_reflections.wav is a quiet diffuse ground/support reflection layer, replacing the old cave reverberation entirely. Sum all five stems at unity; no additional reverb.\n\nThe original composition is retained byte-equivalent as data. All mono source audio was verified against decoded v4 dry stems before camera processing within original TPDF quantization tolerance. Impacts remain at their exact sample frames; no acoustic propagation delay or Doppler. No new river-water ambience was invented.\n\nspatial-mix.json documents panning, softened distance law and artistic distance floor. Sound continues off camera. Camera focal length and shallow depth of field do not control loudness. The camera basis matches the renderer. spatial-controls.npz carries source gains at 240Hz, tested against dense direct evaluation; rain is evaluated per sample. animation-timeline.json uses accepted contact and release positions. inputs/ retains the exact camera, layout, cues, parent score, source archive and verified film fingerprint. The original accepted video remains untouched in Waxworks.\n\nSource command: .venv/bin/python local-music/songs/cave-of-small-hours/spatial_remix.py. Preserve exclusive output folders and use a new run path for revisions. Spatial rendering is a cinematic stereo approximation, not a calibrated acoustic or terrain-occlusion simulation.\n''')
    remux(movie)
    files={str(p.relative_to(OUT)):dict(sha256=digest(p),bytes=p.stat().st_size) for p in OUT.rglob('*') if p.is_file()}
    save(OUT/'run.json',dict(owner='Richard / Submediant local composition',purpose='Camera-following open-riverbed spatial remix of accepted film',createdUtc=datetime.now(timezone.utc).isoformat(),command='.venv/bin/python local-music/songs/cave-of-small-hours/spatial_remix.py',status='complete',retention='Retain synchronized film/audio edition and camera/source provenance',environment=environment(),parent=str(PARENT),files=files))
    with zipfile.ZipFile(OUT.parent/'cave-of-small-hours-v5-riverbed-waxworks.zip','x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file() and p.suffix!='.mp4':z.write(p,str(p.relative_to(OUT)))
    print(json.dumps(report),flush=True)

def remux(movie):
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    target=OUT/'riverbed-camera-mix.mp4'
    command=[ff,'-nostdin','-n','-i',str(movie),'-i',str(OUT/'master.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-t','216','-movflags','+faststart',str(target)]
    with (OUT/'video-mux.log').open('x') as log:
        subprocess.run(command,stdout=log,stderr=log,check=True)
    # Stream-copy payload identity: hash demuxed compressed video, no re-render.
    hashes=[]
    for p in [movie,target]:
        r=subprocess.run([ff,'-v','error','-i',str(p),'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-'],capture_output=True,text=True,check=True)
        hashes.append(r.stdout.strip())
    assert hashes[0]==hashes[1]
    with (OUT/'movie-decode.log').open('x') as log:
        subprocess.run([ff,'-v','error','-i',str(target),'-f','null','-'],stdout=log,stderr=log,check=True)
    save(OUT/'video-validation.json',dict(status='decode_passed',videoPayloadSha256=hashes[1],picturesUnchanged=True,command=command,audio='AAC 320kbps preview; PCM master is authoritative'))

if __name__=='__main__':produce()
