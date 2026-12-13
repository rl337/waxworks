"""Registered prior-only bottle/can study and cave-entrance listening sketch."""
import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
from hashlib import sha256
import html
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import wave
import zipfile

import numpy as np
import scipy
from scipy import signal
from pyiv import get_injector

from submediant.component_model import RATE, require
from submediant.luthier_vessels import (
    BeverageCan, GlassBottle, HelmholtzCavity, OpenAirColumn, OpenTin,
    VesselMode, VesselStudyConfig, VesselStudyRenderer, vessel_catalog,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('src/submediant/luthier_vessels.py', 'scripts/luthier_vessel_study.py',
           'scripts/luthier.py', 'scripts/instrument_study.py',
           'src/submediant/component_model.py')


def digest(path): return sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def rng(seed, name):
    # Independent named streams; no Python hash or render-order dependence.
    words = np.frombuffer(sha256(name.encode()).digest(), dtype='<u4').tolist()
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,*words])))


def environment():
    return dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                pyiv=version('pyiv'))


def payload(v):
    return dict(family=v.family, cavityType=type(v.cavity).__name__, **asdict(v))


def restore(data):
    d = dict(data)
    family, cavity_type = d.pop('family'), d.pop('cavityType')
    if cavity_type == 'HelmholtzCavity': d['cavity'] = HelmholtzCavity(**d['cavity'])
    elif cavity_type == 'OpenAirColumn': d['cavity'] = OpenAirColumn(**d['cavity'])
    else: raise ValueError('Unsupported cavity topology')
    d['structure'] = tuple(VesselMode(**m) for m in d['structure'])
    if family == GlassBottle.family: return GlassBottle(**d)
    if family == BeverageCan.family: return BeverageCan(**d)
    if family == OpenTin.family: return OpenTin(**d)
    raise ValueError('Unsupported study family')


def run_path(path):
    path = path.resolve()
    require(path.is_relative_to((ROOT/'build').resolve()) and path != (ROOT/'build').resolve(),
            'Study output must be a new directory under build/')
    return path


def register(out, seconds=30, seed=337):
    require(type(seconds) is int and 12<=seconds<=40, 'Choose 12-40 source seconds')
    require(type(seed) is int and 0<=seed<2**32, 'Expected uint32 seed')
    out = run_path(out)
    require(not out.exists(), 'Preserve prior evidence; use a new run')
    bodies = vessel_catalog()
    events = []
    # Onsets and contacts are authored study controls, not inferred weather.
    for source, rate, strength in (('stalactite', .85, .24), ('dew', 1.7, .065)):
        generator = rng(seed, source)
        at = .8 if source=='stalactite' else .2
        while at < seconds-1:
            at += float(generator.uniform(.5,1.5)/rate)
            if at>=seconds-1: break
            target = str(generator.choice([v.id for v in bodies]+['rock']))
            events.append(dict(source=source, target=target, atFrame=round(at*RATE),
                strength=strength*float(generator.uniform(.7,1.25)),
                contactSeconds=.00035 if source=='stalactite' else .00065))
    events.sort(key=lambda e:e['atFrame'])
    protocol = dict(format='submediant.luthier-vessels', version=1,
        purpose='Shared vessel responses under sustained air and impulsive contact drive',
        owner='Luthier bottle/can study', createdUtc=datetime.now(timezone.utc).isoformat(),
        producerCommand=['scripts/instrument_study.py','luthier','vessels','register',str(out),
                         '--seconds',str(seconds),'--seed',str(seed)],
        retention=dict(decision='retained evidence', reason='First sourced vessel priors and cave audition'),
        sourceRate=RATE, sourceSeconds=seconds, seed=seed, bodies=[payload(v) for v in bodies],
        conventions=dict(length='metres; neck length excludes explicit end correction',
            volume='cubic metres of enclosed air', frequency='Hz of damped pole oscillation',
            decay='seconds for amplitude envelope to fall60dB',
            contact='discrete pulse samples sum to1 before event strength',
            gain='dimensionless authored coefficients; no calibrated force/pressure',
            tail='finite cutoff2 amplitudeT60 after end of drive, not infinite support'),
        events=events, airVolumeFractions=[1.,.75,.5],
        sourceFiles={name:digest(ROOT/name) for name in SOURCES}, environment=environment(),
        objective='No fitting or corpus: analytic consistency and listening exploration only',
        roles=dict(training=[], evaluation=[], reserved=[], references='Published dimensions only; no media acquired'),
        budget=dict(maxSourceSeconds=40, maxVessels=6, maxModesPerBody=8,
                    maxDropEvents=200, ringdownSeconds=4, maxRendererSeconds=60),
        stop='Fixed catalog and grid; stop on invalid inputs, drift, nonfinite output or failed checks. No selection/promotion.',
        controls=dict(wind='Shared slow gust with named local turbulent drives; dimensionless forcing. '
                      'Passive filtering, no jet feedback, self-oscillation or wind onset prediction.',
                      drops='Finite authored rim/wall pulses plus wet-rock texture; no hydrodynamics, bubble or liquid impacts.',
                      liquid='Volume sweeps change enclosed air only. No filling during scene; no shell mass loading.',
                      cave='Separate authored sparse/late stereo IR, no measured cave or geometric simulation.',
                      gain='Fixed gains within studies; one common scene/listening gain, no per-object normalization.'),
        uncertainty='Opening conductance, end corrections, damping and all structural modes/coupling are priors. '
                    'External dimensions alone do not predict shell modes. Food-tin quarter-wave proxy is provisional.')
    require(len(events)<=200, 'Drop budget exceeded')
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as archive:
        for name in SOURCES: archive.writestr(name,(ROOT/name).read_bytes())
    save(out/'protocol.json',protocol)
    save(out/'registered.json',dict(protocolSha256=digest(out/'protocol.json'),sourceArchiveSha256=digest(out/'source.zip')))
    return out


def protocol(out):
    p = json.loads((out/'protocol.json').read_text())
    registration = json.loads((out/'registered.json').read_text())
    require(p['format']=='submediant.luthier-vessels' and type(p['version']) is int and
            p['version']==1, 'Unsupported protocol')
    require(digest(out/'protocol.json')==registration['protocolSha256'] and
            digest(out/'source.zip')==registration['sourceArchiveSha256'], 'Registration changed')
    with zipfile.ZipFile(out/'source.zip') as archive:
        require(set(archive.namelist())==set(p['sourceFiles']) and
                len(archive.namelist())==len(p['sourceFiles']), 'Source snapshot inventory changed')
        for name,pin in p['sourceFiles'].items():
            require(sha256(archive.read(name)).hexdigest()==pin, 'Archived source changed: '+name)
    return p


def check_runtime(p):
    require(p['environment']==environment(), 'Registered numerical environment changed')
    for name, pin in p['sourceFiles'].items():
        require(name in SOURCES and digest(ROOT/name)==pin, 'Registered source changed: '+name)


def pan(mono, position):
    angle = (position+1)*np.pi/4
    return mono[:,None]*np.array([np.cos(angle), np.sin(angle)])


def put(destination, values, at=0):
    require(at>=0 and at+len(values)<=len(destination), 'Would truncate response')
    destination[at:at+len(values)] += values


def cave_ir(seed):
    n = round(2.7*RATE)
    impulse = np.zeros((n,2))
    for channel in range(2):
        generator = rng(seed, f'cave-{channel}')
        for delay,gain in ((.043,.23),(.091,.16),(.157,.13),(.263,.09)):
            impulse[round((delay+channel*.006)*RATE),channel] = gain
        late = generator.standard_normal(n)
        late = signal.sosfilt(signal.butter(2,3200,fs=RATE,output='sos'),late)
        t = np.arange(n)/RATE
        late *= .003*np.exp(-np.log(1000)*t/1.8)
        late[:round(.08*RATE)] = 0
        # Authored finite taper after the nominal decay, not a solved cave tail.
        late[-round(.15*RATE):] *= np.linspace(1,0,round(.15*RATE))
        impulse[:,channel] += late
    return impulse


def render_scene(p, bodies, renderer):
    frames = p['sourceSeconds']*RATE
    tail = round(max(v.cavity.amplitude_t60_s for v in bodies)*2*RATE)
    dry_frames = frames+max(tail,round(max(m.amplitude_t60_s for v in bodies for m in v.structure)*2*RATE))
    components = {name:np.zeros((dry_frames,2)) for name in ('air','vessel-wind','stalactite','dew')}
    t = np.arange(frames)/RATE
    gust = .35+.32*(1+np.sin(2*np.pi*t/9.7))*.5+.18*np.sin(2*np.pi*t/4.3)**2
    fade = np.minimum(t/2,1)*np.minimum((p['sourceSeconds']-t)/2,1)
    envelope = gust*fade
    air = signal.sosfilt(signal.butter(2,900,fs=RATE,output='sos'),rng(p['seed'],'air').standard_normal(frames))
    put(components['air'],pan(air*envelope*.009,0))
    vessel_stems = {}
    for index,body in enumerate(bodies):
        wind = rng(p['seed'],body.id+'/wind').standard_normal(frames)
        wind = signal.sosfilt(signal.butter(2,1800,fs=RATE,output='sos'),wind)
        # Differently oriented openings share weather but have local exposure.
        exposure = .25+.75*np.maximum(0,np.sin(2*np.pi*t/(11+index)+index*.9))**2
        drive = wind*envelope*exposure*(.0012 if isinstance(body,GlassBottle) else .00055)
        values = renderer.response((body.cavity.mode(),),drive)
        stem = np.zeros((dry_frames,2)); put(stem,pan(values,body.pan))
        vessel_stems[body.id] = stem
        components['vessel-wind'] += stem
    by_id = {body.id:body for body in bodies}
    for index,event in enumerate(p['events']):
        n = max(4,round(event['contactSeconds']*RATE))
        pulse = np.sin(np.linspace(0,np.pi,n))
        pulse /= pulse.sum()  # Constant discrete impulse area for each contact duration.
        if event['target']=='rock':
            count = round(.025*RATE)
            age = np.arange(count)/RATE
            values = rng(p['seed'],f'rock-{index}').standard_normal(count)*np.exp(-age/.003)
            values = signal.sosfilt(signal.butter(2,3500,fs=RATE,output='sos'),values)
            values *= event['strength']*.08
            position = .8 if event['source']=='dew' else -.6
        else:
            body = by_id[event['target']]
            contact_seed = int.from_bytes(sha256(
                f"{p['seed']}:{event['source']}:{event['target']}:{event['atFrame']}".encode()).digest()[:4],'little')
            values = renderer.contact_response(body,pulse,contact_seed)*event['strength']
            position = body.pan
        put(components[event['source']],pan(values,position),event['atFrame'])
    dry = sum(components.values())
    impulse = cave_ir(p['seed'])
    wet = np.stack([signal.fftconvolve(dry[:,c],impulse[:,c]) for c in range(2)],axis=1)
    dry_padded = np.pad(dry,((0,len(wet)-len(dry)),(0,0)))
    scene = dry_padded+wet
    return components,vessel_stems,impulse,dry_padded,wet,scene,gust


def pcm16(path, values, gain):
    values = np.asarray(values)*gain
    require(np.isfinite(values).all() and np.max(abs(values),initial=0)<.96, 'Listening output exceeds headroom')
    with path.open('xb') as file, wave.open(file,'wb') as stream:
        stream.setnchannels(1 if values.ndim==1 else values.shape[1])
        stream.setsampwidth(2); stream.setframerate(RATE)
        stream.writeframes(np.rint(values*32767).astype('<i2').tobytes())


def ringdown_measure(values):
    peaks,_ = signal.find_peaks(values)
    peaks = peaks[(peaks>RATE*.01)&(values[peaks]>np.max(abs(values))*1e-3)]
    slope = np.polyfit(peaks/RATE,20*np.log10(values[peaks]),1)[0]
    crossing = np.flatnonzero((values[:-1]<=0)&(values[1:]>0))
    # Interpolate upward crossings; pole oscillation frequency differs from forced peak.
    times = crossing-values[crossing]/(values[crossing+1]-values[crossing])
    return dict(measuredOscillationHz=float(RATE/np.mean(np.diff(times[:100]))),
                measuredAmplitudeT60Seconds=float(-60/slope))


def run(out):
    out = run_path(out); p = protocol(out); check_runtime(p)
    require(p.get('experimentType','vessel-scene')=='vessel-scene', 'Use the owning experiment command')
    require(not (out/'complete.json').exists(), 'Completed evidence is immutable')
    save(out/'started.json',dict(startedUtc=datetime.now(timezone.utc).isoformat()))
    bodies = tuple(restore(d) for d in p['bodies'])
    renderer = get_injector(VesselStudyConfig()).inject(VesselStudyRenderer)
    clips = {}; rows = []
    impulse = np.zeros(RATE); impulse[0] = 1
    for body in bodies:
        for kind,modes in (('air',(body.cavity.mode(),)),('structure',body.structure)):
            clips[f'{body.id}-{kind}'] = renderer.response(modes,impulse)
        for fraction in p['airVolumeFractions']:
            if not isinstance(body.cavity,HelmholtzCavity): continue
            cavity = replace(body.cavity,air_volume_m3=body.cavity.air_volume_m3*fraction)
            values = renderer.response((cavity.mode(),),impulse)
            observed = ringdown_measure(values)
            require(abs(observed['measuredOscillationHz']/cavity.frequency_hz-1)<.001, 'Cavity frequency check failed')
            require(abs(observed['measuredAmplitudeT60Seconds']/cavity.amplitude_t60_s-1)<.002, 'Cavity decay check failed')
            rows.append(dict(vessel=body.id,airVolumeFraction=fraction,predictedHz=cavity.frequency_hz,
                             predictedAmplitudeT60Seconds=cavity.amplitude_t60_s,**observed))
            clips[f'{body.id}-air-volume-{round(fraction*100)}'] = values
    components,stems,ir,dry,wet,scene,gust = render_scene(p,bodies,renderer)
    peak = max(np.max(abs(v)) for v in [scene,dry,wet,*components.values(),*stems.values(),*clips.values()])
    # One gain across ALL artifacts preserves object and strength relationships.
    gain = min(1., .85/peak)
    audio = out/'audio';audio.mkdir()
    for name,values in {**clips,**components,**{'wind-'+k:v for k,v in stems.items()},
                        'scene-dry':dry,'scene-cave-only':wet,'scene':scene}.items():
        pcm16(audio/(name+'.wav'),values,gain)
    np.savez_compressed(out/'scene-float.npz',dry=dry,cave=wet,scene=scene,
                        caveIr=ir,gust=gust,**components)
    checks = dict(cavitySweeps=rows,sceneFrames=len(scene),sourceFrames=p['sourceSeconds']*RATE,
        sceneSeconds=len(scene)/RATE,commonListeningGain=gain,rawPeak=float(peak),
        sceneLast20msPeak=float(np.max(abs(scene[-480:]))),
        renderer=renderer.implementation_id,environment=environment(),
        qualification='Synthetic consistency only; uncalibrated prior models, no reference match or listening acceptance.')
    save(out/'report.json',checks)
    cards = []
    for body in bodies:
        cards.append(f'<article><h3>{html.escape(body.label)}</h3><p>{body.cavity.frequency_hz:.1f} Hz air-mode estimate</p>'
                     f'<p>{html.escape(body.published_dimensions)}</p>'
                     f'<a href="{html.escape(body.evidence_url,quote=True)}">Dimension source</a>'
                     f'<p>Air ringdown</p><audio controls src="audio/{body.id}-air.wav"></audio>'
                     f'<p>Structural prior</p><audio controls src="audio/{body.id}-structure.wav"></audio></article>')
    page = '<!doctype html><meta charset="utf-8"><title>Bottles at the cave entrance</title>'
    page += '<style>body{max-width:1000px;margin:40px auto;padding:0 20px;background:#10232a;color:#e2eceb;font:17px system-ui}a{color:#a9e5d2}article{padding:20px;background:#19343b;border-radius:12px;margin:15px 0}audio{width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:15px}</style>'
    page += '<h1>Bottles at the cave entrance</h1><p>First Luthier vessel study · uncalibrated synthesized priors</p><p>Wind leaves the cave across six open vessels. Stalactite drops and smaller entrance-dew contacts strike their rims and walls. Liquid plinks are not modeled in this pass.</p>'
    for name,label in (('scene','Cave entrance'),('scene-dry','Dry objects'),('vessel-wind','Wind through vessels'),('stalactite','Stalactite contacts'),('dew','Entrance dew'),('scene-cave-only','Cave response only')):
        page += f'<h2>{label}</h2><audio controls src="audio/{name}.wav"></audio>'
    page += '<p>The wind drive is passive turbulence, not a simulated blowing instability. Body modes and cave response are authored hypotheses. All clips share one gain. No recorded samples, acoustic calibration or physical-fidelity claim.</p><div class="grid">'+''.join(cards)+'</div><p><a href="report.json">Numerical checks</a> · <a href="protocol.json">Registered parameters</a></p>'
    with (out/'index.html').open('x') as stream: stream.write(page)
    check_runtime(p)
    files = {str(path.relative_to(out)):digest(path) for path in sorted(out.rglob('*')) if path.is_file()}
    save(out/'.complete.pending.json',dict(completedUtc=datetime.now(timezone.utc).isoformat(),
        files=files,status='completed synthetic study; listening acceptance pending'))
    # Validate the complete inventory and decoded WAVs before publishing success.
    audit(out,pending=True)
    os.link(out/'.complete.pending.json',out/'complete.json')
    (out/'.complete.pending.json').unlink()
    return checks


def audit(out,pending=False):
    out = run_path(out); protocol(out)
    marker = '.complete.pending.json' if pending else 'complete.json'
    completion = json.loads((out/marker).read_text())
    expected = set(completion['files'])|{marker}
    actual = {str(p.relative_to(out)) for p in out.rglob('*') if p.is_file()}
    require(actual==expected, 'Output inventory changed')
    for name,pin in completion['files'].items():
        path = out/name
        require(path.resolve().is_relative_to(out) and not path.is_symlink() and digest(path)==pin,
                'Artifact changed: '+name)
    for path in (out/'audio').glob('*.wav'):
        with wave.open(str(path),'rb') as stream:
            require(stream.getframerate()==RATE and stream.getsampwidth()==2 and
                    stream.getnchannels() in (1,2), 'Invalid listening format')
            data = stream.readframes(stream.getnframes())
            require(len(data)==stream.getnframes()*stream.getnchannels()*2,'Truncated listening WAV')
            require(np.max(abs(np.frombuffer(data,dtype='<i2').astype(float)),initial=0)<32767,
                    'Clipped listening WAV')
    return dict(filesVerified=len(completion['files']),status=completion['status'])


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    registration = commands.add_parser('register')
    registration.add_argument('out',type=Path)
    registration.add_argument('--seconds',type=int,default=30)
    registration.add_argument('--seed',type=int,default=337)
    for name in ('run','audit'): commands.add_parser(name).add_argument('out',type=Path)
    args = parser.parse_args(arguments)
    if args.action=='register': print(register(args.out,args.seconds,args.seed))
    elif args.action=='run': print(json.dumps(run(args.out),indent=2))
    else: print(json.dumps(audit(args.out),indent=2))


if __name__=='__main__': main()
