"""Original local Foley composition; resolved score drives audio and animation cues."""
from pathlib import Path
import sys, json, math, wave, shutil, zipfile
from dataclasses import replace
from datetime import datetime, timezone
import numpy as np
from scipy import signal
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from luthier_vessel_study import payload, restore, rng, pan, cave_ir, digest, environment
from submediant.luthier_vessels import vessel_catalog, VesselMode, VesselStudyOptions
from submediant.luthier_can_contact import CanContactRenderer, CanContactOptions, shell_candidate, shell_candidates, CanStructuralVariation
from submediant.mastering_dsp import write_pcm24, independent_true_peak
from submediant.production_model import BusLayout
from ground_rain import resolve_rain, render_rain, timeline_rain
RATE=24000
CLOCK=48000
DURATION=216
SEED=924711
HERE=Path(__file__).resolve().parent
OUT=ROOT/'build/music/cave-of-small-hours/v4'

def save(p,d):
    with p.open('x') as f: json.dump(d,f,indent=2,allow_nan=False); f.write('\n')
def frame(t): return round(t*RATE)*2

def compose():
    bodies={b.id:b for b in vessel_catalog()}
    objects=[]
    # Every voice has its own physical instance. Pitch is authored effective shell tuning.
    for i,midi in enumerate([50,53,55,57,58,60,62,64,65,67,69,70,72,74,76,77,79,81]):
        note=440*2**((midi-69)/12)
        base=bodies[['bordeaux-750','swingtop-500','longneck-330'][i%3]]
        fraction=[.12,.28,.45,.61][i%4]
        cavity=replace(base.cavity,air_volume_m3=base.cavity.air_volume_m3-base.nominal_capacity_ml*1e-6*fraction)
        # Low notes use a glass harmonic as their audible primary, retaining brighter overtones.
        primary=note*(2 if midi<62 else 1)
        modes=tuple(VesselMode(primary*r,t,g) for r,t,g in [(1,.95,.65),(2.01,.66,.24),(2.73,.42,.13),(4.12,.23,.07)])
        body=replace(base,id=f'glass-{midi}',structure=modes,cavity=cavity,pan=-.85+1.7*i/17)
        objects.append(dict(id=f'glass_{midi}',role='pitched-glass',midi=midi,voicing='authored effective struck-glass modes; not predicted from liquid',body=payload(body),fill=dict(liquid='water',volume_m3=base.nominal_capacity_ml*1e-6*fraction,nominalFraction=fraction,density_kg_m3=998.2,dynamicViscosity_pa_s=.001002,temperature_c=20),location_m=[round(-1.55+(i%6)*.57,3),round(.35+(i//6)*.62,3),.12],cavityHz=cavity.frequency_hz))
    for i,(name,baseid) in enumerate([('tin_low','food-tin-73'),('tin_back','standard-330'),('tin_tick','slim-250'),('tin_answer','food-tin-73')]):
        b=bodies[baseid]
        if baseid in shell_candidates(): b=CanStructuralVariation(.5,1.6).apply(shell_candidate(b,shell_candidates()[baseid]))
        if name=='tin_answer': b=replace(b,structure=tuple(replace(m,frequency_hz=m.frequency_hz*1.23) for m in b.structure))
        objects.append(dict(id=name,role='tin-percussion',body=payload(b),location_m=[-.9+i*.6,2.65,.1],fill=None))
    # Additional bottles provide voiced airflow. Geometry is independently filled; harmonic voicing is authored.
    for i,midi in enumerate([50,53,57,58,60,62,65,64]):
        f=440*2**((midi-69)/12)
        choices=[]
        for base in list(bodies.values())[:3]:
            volume=base.cavity.air_volume_m3*(base.cavity.frequency_hz/f)**2
            fill=base.cavity.air_volume_m3-volume
            if 0<=fill<=base.nominal_capacity_ml*1e-6*.75: choices.append((fill,base,volume))
        _,base,volume=min(choices,key=lambda row:row[0])
        cavity=replace(base.cavity,air_volume_m3=volume)
        b=replace(base,id=f'wind-{midi}',cavity=cavity,pan=-.7+1.4*i/7)
        objects.append(dict(id=f'wind_{midi}',role='wind-glass',midi=midi,body=payload(b),location_m=[-1.4+i*.4,-.1,.5],fill=dict(liquid='water',volume_m3=base.cavity.air_volume_m3-volume,density_kg_m3=998.2,dynamicViscosity_pa_s=.001002,temperature_c=20),cavityHz=cavity.frequency_hz))
    events=[]; generator=rng(SEED,'composition')
    def hit(t,target,strength,section):
        if not .5<=t<=210.5: return
        events.append(dict(id=f'impact_{len(events):05}',objectId=target,impactFrame=frame(t),strength=round(float(strength),6),seed=int(generator.integers(0,2**32)),section=section,contactSurface='outer rim / shell',propagationDelayFrames=0))
    glass=[o['id'] for o in objects if o['role']=='pitched-glass']
    for t in np.cumsum(generator.uniform(.4,1.7,24)):
        if t<12: hit(t,str(generator.choice(glass+['tin_tick','tin_low'])),generator.uniform(.08,.22),'scattered')
    # Eight-bar minor-key phrases; motif descends and leaves breathing room.
    chords=[[62,65,69],[58,62,65],[53,57,60],[57,60,64]]
    motif=[74,69,65,62,65,69,72,69,65,62,60,57]
    for bar in range(92):
        t=12+2*bar
        if t>=196: break
        angry=84<=t<148
        sad_return=t>=148
        section='anger' if angry else ('sad-return' if sad_return else ('emergence' if t<20 else 'sad'))
        density=.45 if t<20 else (1 if angry else (.62 if sad_return else .78))
        chord=chords[(bar//2)%4]
        for j,note in enumerate(chord):
            if j==0 or bar%2==0: hit(t+j*.035,f'glass_{note}',(.23 if angry else .16)*(1-.12*j),section)
        for step in range(6):
            if generator.random()>density: continue
            note=motif[(bar*3+step)%len(motif)]
            if angry and step in (2,5): note=76 if bar%2 else 70
            if sad_return and step%2: continue
            hit(t+step/3+float(generator.uniform(-.013,.013)),f'glass_{note}',generator.uniform(.14,.26)* (1.25 if angry else 1),section)
        if t>=14:
            for beat,target,amp in [(0,'tin_low',.30),(2/3,'tin_tick',.11),(4/3,'tin_back',.23)]:
                hit(t+beat,target,amp*(1.6 if angry else (.65 if sad_return else 1)),section)
        if angry:
            for step in [1,3,5,7,9,11]: hit(t+step/6,'tin_tick',.12+generator.random()*.08,section)
            if bar%4==3:
                for step in range(4): hit(t+1.5+step/9,'tin_answer',.18+step*.025,section)
        if not angry and bar%8==7: hit(t+1.75,'tin_answer',.11,section)
    # Random intervals widen as the remembered pulse dissolves. Last excitation at 210.3s.
    for i,t in enumerate([196.1,196.7,197.6,198.1,199.3,200.7,202.4,204.6,207.2,210.3]):
        target=['glass_74','tin_tick','glass_69','glass_65','tin_low','glass_62','glass_65','tin_answer','glass_57','glass_62'][i]
        hit(t,target,.18*(1-i/13),'dissolving')
    wind=[]
    windchords=[[50,53,57],[58,62,65],[53,57,60],[57,60,64]]
    for k,start in enumerate(range(0,208,8)):
        angry=84<=start<148
        for j,n in enumerate(windchords[k%4]):
            end=min(start+9,211)
            level=(.0019 if angry else .0012)*(1 if start<196 else max(0,(211-start)/15))
            knots=[[frame(start),0],[frame(start+2),level*(1-.12*j)],[frame(end-2),level*(1-.12*j)],[frame(end),0]]
            wind.append(dict(id=f'breath_{k:02}_{j}',objectId=f'wind_{n}',seed=SEED+k*7+j,knots=knots,interpolation='linear amplitude',harmonicRatios=[1,2,3,4],harmonicGains=[1,.18,.07,.025],voicing='authored harmonic resonator bank, not a Helmholtz harmonic prediction'))
    events.sort(key=lambda e:(e['impactFrame'],e['id']))
    return dict(format='submediant.local-foley-composition',version=1,title='Cave of Small Hours',seed=SEED,clockHz=CLOCK,durationFrames=DURATION*CLOCK,tempoBpm=90,meter=[3,4],key='D minor',sections=[dict(name=n,startFrame=frame(a),endFrame=frame(b)) for n,a,b in [('scattered',0,12),('emergence',12,20),('sad',20,84),('anger',84,148),('sad-return',148,196),('dissolving',196,216)]],objects=objects,impacts=events,wind=wind,modelLimits=['All levels and structural modes are authored, uncalibrated coefficients.', 'Liquid fill predicts cavity frequency only; no water-loaded shell solve, slosh or viscosity damping.', 'Wind is noise-driven passive filtering with authored harmonic voicing; no aerodynamic feedback.', 'Drops contact rim/shell, not water surface. Cave IR is authored, not geometric.'])

def render(score):
    renderer=CanContactRenderer(VesselStudyOptions(),CanContactOptions(enabled=True))
    objects={o['id']:o for o in score['objects']}
    bodies={k:restore(o['body']) for k,o in objects.items()}
    count=score['durationFrames']//2
    stems={k:np.zeros((count,2)) for k in ['glass','tins','wind']}
    rendered=[]
    for e in score['impacts']:
        b=bodies[e['objectId']]; n=12
        pulse=np.sin(np.pi*(np.arange(n)+.5)/n); pulse/=pulse.sum()
        sound=renderer.contact_response(b,pulse,e['seed'])*e['strength']
        at=e['impactFrame']//2
        assert at+len(sound)<=count
        track='glass' if objects[e['objectId']]['role']=='pitched-glass' else 'tins'
        stems[track][at:at+len(sound)]+=pan(sound,b.pan)
        rendered.append(dict(eventId=e['id'],endFrame=(at+len(sound))*2))
    for w in score['wind']:
        b=bodies[w['objectId']]; knots=np.array(w['knots']); start=int(knots[0,0]//2); end=int(knots[-1,0]//2)
        envelope=np.interp(np.arange(start,end)*2,knots[:,0],knots[:,1])
        drive=rng(w['seed'],w['id']).standard_normal(end-start)*envelope
        modes=tuple(VesselMode(b.cavity.frequency_hz*r,b.cavity.amplitude_t60_s,g) for r,g in zip(w['harmonicRatios'],w['harmonicGains']))
        sound=renderer.response(modes,drive)
        assert start+len(sound)<=count
        stems['wind'][start:start+len(sound)]+=pan(sound,b.pan)
    print('contacts and wind rendered',flush=True)
    existing_dry=sum(stems.values())
    rain,rain_ledger=render_rain(score['groundRain'],count)
    stems['rain']=rain
    dry=existing_dry+score['groundRain']['caveSend']*rain
    ir=cave_ir(SEED)
    full=np.column_stack([signal.fftconvolve(dry[:,c],ir[:,c]) for c in range(2)])
    discarded=float(np.max(abs(full[count:]),initial=0))
    assert discarded<1e-14,discarded
    stems['cave']=full[:count]
    mix=sum(stems.values())
    # Common scalar only. No per-event normalization, compression, limiting or timing changes.
    peak=independent_true_peak(mix)
    gain=.82/max(peak,1e-20)
    return stems,gain,rendered,dict(preGainTruePeak=peak,commonGain=gain,discardedTailPeak=discarded)

def export(score,stems,gain,rendered,stats):
    OUT.mkdir(parents=True,exist_ok=False)
    save(OUT/'composition.json',score)
    paths={}; decoded=[]
    for i,(name,data) in enumerate(stems.items()):
        up=signal.resample_poly(data*gain,2,1,axis=0)
        assert len(up)==score['durationFrames']
        meta=write_pcm24(OUT/f'{name}.wav',up,CLOCK,BusLayout.STEREO,SEED+i)
        assert meta['clippedSamples']==0
        paths[name]=f'{name}.wav'
        # Simultaneous master summing uses the same floating exports before final quantization.
        if i==0: master=up.copy()
        else: master+=up
        del up
    meta=write_pcm24(OUT/'master.wav',master,CLOCK,BusLayout.STEREO,SEED+99)
    assert meta['clippedSamples']==0
    with wave.open(str(OUT/'listen.wav'),'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(CLOCK)
        f.writeframes(np.rint(master*32767).astype('<i2').tobytes())
    # Impulse verifies the chosen SRC aligns native sample centres at factor-two output indices.
    impulse=np.zeros(129); impulse[32]=1
    assert np.argmax(signal.resample_poly(impulse,2,1))==64
    placements=[]
    amap={'bordeaux-750':'bottle_bordeaux_750','longneck-330':'bottle_longneck_330','swingtop-500':'bottle_swing_500','standard-330':'can_standard_330','slim-250':'can_slim_250','food-tin-73':'tin_open_73_110'}
    for o in score['objects']:
        b=o['body']; base=b['id']
        if o['role']!='tin-percussion':
            base=min(vessel_catalog()[:3],key=lambda v:abs(v.height_m-b['height_m'])).id
        placements.append(dict(placement_id=o['id'],asset_id='waxworks.'+amap[base],parameters=dict(diameter_m=b['outer_diameter_m'],height_m=b['height_m'],wall_m=.0025 if o['role']!='tin-percussion' else .0002),location_m=o['location_m'],rotation_deg=[0,0,0]))
    save(OUT/'waxworks-scene.json',dict(scene_id='waxworks.cave_small_hours',label=score['title'],summary='Thirty individually bound glass and metal vessels. Cave environment and liquid geometry to be authored by consumer.',placements=placements))
    objects={o['id']:o for o in score['objects']}
    cues=[]
    for e,r in zip(score['impacts'],rendered):
        o=objects[e['objectId']]; p=o['location_m']; b=o['body']
        contact=[p[0]+b['outer_diameter_m']*.48,p[1],p[2]+b['height_m']]
        fall=.32; release=e['impactFrame']-frame(fall)
        assert release>=0
        cues.append(dict(**e,audioEndFrame=r['endFrame'],nearestPictureFrame=math.floor(e['impactFrame']/2000+.5)+1,drop=dict(releaseFrame=release,contactFrame=e['impactFrame'],releasePosition_m=[contact[0],contact[1],contact[2]+.5*9.81*fall**2],contactPosition_m=contact,trajectory='p(t)=releasePosition + [0,0,-0.5*9.81*t*t]; seconds since release; authored ballistic path'),fill=o['fill']))
    timeline=dict(format='submediant.waxworks-foley-proposal',version=1,status='proposed interchange; no Waxworks animation importer implemented',clock=dict(sampleRateHz=CLOCK,durationFrames=score['durationFrames'],timeOrigin='sample frame 0 = picture frame 1',intervals='half-open [startFrame,endFrame); durations count frames',pictureRate=[24,1],pictureFrameCount=5184,pictureMapping='sampleFrame=(pictureFrame-1)*2000; preserve subframes',rounding='nearest picture frame, half up; informational only',contactAnchor='excitation/contact, not waveform peak; no propagation delay',src='24kHz to 48kHz scipy.signal.resample_poly(2,1), compensated centred FIR; impulse alignment verified'),coordinates=dict(units='metres',up='+Z',caveEntranceY=0,caveInterior='+Y',positions='world coordinates, object origins at bottom'),composition=dict(path='composition.json',sha256=digest(OUT/'composition.json')),master=dict(path='master.wav',sha256=digest(OUT/'master.wav')),staticScene='waxworks-scene.json',sections=score['sections'],impacts=cues,wind=score['wind'],audioStems=paths,modelLimits=score['modelLimits'])
    rain,rain_ledger=render_rain(score['groundRain'],score['durationFrames']//2)
    timeline['groundRain']=timeline_rain(score['groundRain'],rain_ledger)
    del rain
    save(OUT/'ground-rain-renderer-ledger.json',rain_ledger)
    save(OUT/'animation-timeline.json',timeline)
    assert len(cues)==len({e['id'] for e in cues})
    assert {e['id'] for e in cues}=={e['id'] for e in score['impacts']}
    assert all(e['objectId'] in objects for e in cues+score['wind'])
    # Compare actual PCM exports, chunk-wise, against decoded master within TPDF bounds.
    def chunks(path):
        with path.open('rb') as f:
            f.seek(68)
            while raw:=f.read(3*2*4096):
                x=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int32)
                v=x[:,0]|x[:,1]<<8|x[:,2]<<16
                yield np.where(v>=2**23,v-2**24,v)/2**23
    readers=[chunks(OUT/f'{n}.wav') for n in paths]
    error=0
    for block in chunks(OUT/'master.wav'):
        total=sum(next(g) for g in readers)
        error=max(error,float(np.max(abs(block-total))))
    assert error<=8/2**23,error
    stats.update(groundRainImpactCount=len(score['groundRain']['events']),groundRainCaveSend=score['groundRain']['caveSend'],stemReconstructionMaxError=error,stemReconstructionTolerance=8/2**23,impactCount=len(cues),objectCount=len(objects),windCurveCount=len(score['wind']),srcImpulsePeakFrame=64,durationSeconds=216,masterSamplePeak=float(np.max(abs(master))))
    save(OUT/'validation.json',stats)
    shutil.copy2(__file__,OUT/'compose.py')
    shutil.copy2(HERE/'ground_rain.py',OUT/'ground_rain.py')
    sources=['src/submediant/luthier_vessels.py','src/submediant/luthier_can_contact.py','scripts/luthier_vessel_study.py','src/submediant/mastering_dsp.py','src/submediant/component_model.py','src/submediant/vessel_liquids.py']
    with zipfile.ZipFile(OUT/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name in sources: z.write(ROOT/name,name)
    (OUT/'README.md').write_text('''# Cave of Small Hours — Waxworks handoff\n\n216 seconds, D minor, 90 BPM, 3/4. Scattered 0–12s; song emerges 12–20s; sad 20–84s; angry 84–148s; sad return 148–196s; dissolves 196–216s.\n\nStart with animation-timeline.json. composition.json is the exact resolved score used by the renderer. Every impact has a stable object ID, contact sample, seed, strength, release and contact coordinates. Wind curves are the exact linear envelopes used in synthesis. All integer sample frames use 48 kHz. Picture frame 1 is time zero, at 24fps. Do not round contact times to video frames; evaluate trajectories at subframes. Contact is excitation time; modal peaks and echoes follow it. FIR sample-rate conversion has compensated alignment and small symmetric pre-ringing.\n\nmaster.wav is the stereo 48kHz/24-bit delivery, listen.wav its PCM16 audition. All stems start at zero and are full duration; glass/tins/wind/rain are dry, cave contains reflections only. Sum the five stems; do not add reverb again. A single common gain is used, no limiter. Quantization/dither gives a bounded tiny reconstruction difference (validation.json). Full tails fit before the 216s endpoint; zero source support continues after the last rings, apart from final TPDF quantizer noise.\n\nwaxworks-scene.json uses the existing static SceneComposition schema. The animation timeline is a proposed interchange, not an existing Waxworks importer. It requires consumer integration, cave/environment creation and visual liquid fill surfaces. Geometric wall thickness and drop paths are authored visual assumptions. Acoustic geometry overrides asset defaults. These are bottle forms, not modeled wide-mouth jars. Thirty containers allow unrestricted composed voicings.\n\nThis new musical scene supersedes the earlier rain_cave brief's 24-second/no-music proposal. Object IDs here are new, explicit musical placements; do not reuse unrelated old brief IDs automatically. Contacts are rim/shell contacts, not simulated water-surface splashes. No detached lids are sounded. Water changes air volume/cavity pitch only: struck notes and wind harmonic banks are authored voicings, not a solved water-loaded shell or wind-jet model. Viscosity is retained as a parameter but does not drive damping.\n\nReproduction: from the Submediant root, run .venv/bin/python local-music/songs/cave-of-small-hours/compose.py in the recorded environment. Outputs are exclusive; change OUT for a new run. The retained composition is authoritative; rendering reads it through render(score), which never regenerates timing. Source snapshots and manifest hashes pin the implementation.\n''')
    with (OUT/'README.md').open('a') as f:
        f.write('\nGround rain v4: muffled wet-sand patter; density follows the intensity arc. rain.wav is direct sound. Cave receives existing dry plus 0.25 times rain; the master adds existing dry, direct rain and that wet return. Rain controls, realized contacts and trajectories are in groundRain in the timeline. Ground patches lie outside the entrance, Z=0, X -1.8 to 1.8m, Y -2.8 to -0.65m; cave/ground geometry remains for Waxworks. Original vessel and wind score data are unchanged from v1.\n')
    (OUT/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Cave of Small Hours</title><style>body{background:#121923;color:#e0e7ef;max-width:780px;margin:70px auto;font:18px system-ui}audio{width:100%}a{color:#99d8ef}</style><h1>Cave of Small Hours</h1><p>A cave learns a sad song, grows angry, and remembers the quiet.</p><audio controls src="listen.wav"></audio><p>0:00 scattered · 0:12 emergence · 0:20 sad · 1:24 anger · 2:28 sad return · 3:16 dissolving · 3:36 silence</p><p><a href="animation-timeline.json">Exact animation timeline</a> · <a href="composition.json">Composition</a> · <a href="README.md">Waxworks handoff notes</a></p>')
    files={p.name:dict(sha256=digest(p),bytes=p.stat().st_size) for p in OUT.iterdir() if p.is_file()}
    save(OUT/'run.json',dict(owner='Richard / local Submediant composition',purpose='Original Foley music and sample-exact Waxworks handoff',command='.venv/bin/python local-music/songs/cave-of-small-hours/compose.py',createdUtc=datetime.now(timezone.utc).isoformat(),status='complete',retention='Keep original musical render and exact animation handoff',environment=environment(),sourceSha256=digest(Path(__file__)),inputs={n:digest(ROOT/n) for n in sources},files=files))
    archive=OUT.parent/'cave-of-small-hours-v4-waxworks.zip'
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(OUT.iterdir()): z.write(p,p.name)
    print(json.dumps(dict(output=str(OUT),archive=str(archive),validation=stats)),flush=True)

if __name__=='__main__':
    score=compose()
    source=HERE/'composition-v4.json'
    if source.exists():
        score=json.loads(source.read_text())
    else:
        score=json.loads((HERE/'composition.json').read_text())
        score['groundRain']=resolve_rain(SEED)
        score['revision']='v2: ground-rain crescendo beneath unchanged vessel composition'
        save(source,score)
    print(f"Resolved {len(score['impacts'])} impacts, {len(score['objects'])} objects",flush=True)
    stems,gain,rendered,stats=render(score)
    export(score,stems,gain,rendered,stats)
