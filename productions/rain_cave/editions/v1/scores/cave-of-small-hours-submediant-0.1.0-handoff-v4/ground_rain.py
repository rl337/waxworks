"""Authored procedural wet-ground rain, independently timed from the music."""
import numpy as np
from scipy import signal
from luthier_vessel_study import rng,pan
RATE=24000
CLOCK=48000

def resolve_rain(seed):
    # Intensity is mostly density; individual drops remain quiet beneath the containers.
    controls=[(0,2,.020),(12,3,.020),(20,5,.021),(60,10,.022),(84,28,.024),(110,55,.025),(132,85,.026),(148,45,.024),(164,18,.022),(184,9,.021),(196,5,.019),(204,1.2,.015),(211,0,.010)]
    knots=[dict(frame=round(t*CLOCK),dropsPerSecond=d,strength=a) for t,d,a in controls]
    g=rng(seed,'ground-rain-arrivals-v2'); at=.4; events=[]
    while True:
        at+=float(g.exponential(1/85))
        if at>=211: break
        rate=float(np.interp(at,[r[0] for r in controls],[r[1] for r in controls]))
        if g.random()>rate/85: continue
        strength=float(np.interp(at,[r[0] for r in controls],[r[2] for r in controls]))
        x=float(g.uniform(-1.8,1.8)); y=float(g.uniform(-2.8,-.65))
        events.append(dict(id=f'ground_rain_{len(events):05}',surfaceId='wet_stone' if g.random()<.72 else 'damp_soil',impactFrame=round(at*RATE)*2,strength=strength*float(g.uniform(.55,1.35)),seed=int(g.integers(0,2**32)),pan=x/2,contactPosition_m=[x,y,0.]))
    return dict(format='submediant.ground-rain',version=1,seed=seed,controls=knots,interpolation='linear dropsPerSecond and per-drop strength between sample-frame knots',arrivalProcess='seeded inhomogeneous Poisson thinning; realized events authoritative',surfaces=[dict(id='wet_stone',description='wet cave-entrance stone, authored filtered-noise impact and short splatter'),dict(id='damp_soil',description='soft damp ground, authored duller noise impact')],events=events,caveSend=.25,model='Authored stochastic contact/splatter texture, no hydrodynamic or material-calibrated simulation; no tonal resonator.',mix='Background layer: density carries the crescendo; quiet individual drops and softened attacks preserve vessel foreground.')

def response(e):
    g=rng(e['seed'],e['id'])
    if e['surfaceId']=='wet_sand':
        # Short, damped low-frequency patter; absorb the bright papery splatter.
        n=round(.085*RATE); age=np.arange(n)/RATE
        noise=g.standard_normal(n)
        sos=signal.butter(2,[100,1250],btype='bandpass',fs=RATE,output='sos')
        colored=signal.sosfilt(sos,noise)
        colored=signal.sosfilt(signal.butter(2,1400,fs=RATE,output='sos'),colored)
        attack=1-np.exp(-age/.002)
        env=.55*np.exp(-age/.006)+.18*np.exp(-age/.014)
        sound=colored*attack*env*e['strength']
        sound[-96:]*=np.linspace(1,0,96)
        return sound
    wet=e['surfaceId']=='wet_stone'
    n=round((.105 if wet else .075)*RATE); age=np.arange(n)/RATE
    noise=g.standard_normal(n)
    # Broadband patter/splatter, avoiding pitched wooden taps and harsh direct clicks.
    sos=signal.butter(2,[380 if wet else 180,5200 if wet else 2600],btype='bandpass',fs=RATE,output='sos')
    colored=signal.sosfilt(sos,noise)
    attack=1-np.exp(-age/.0007)
    env=.50*np.exp(-age/.0045)+.23*np.exp(-age/(.018 if wet else .012))
    sound=colored*attack*env*e['strength']
    sound[-96:]*=np.linspace(1,0,96)
    return sound

def render_rain(rain,count):
    stem=np.zeros((count,2)); ledger=[]
    for e in rain['events']:
        sound=response(e)*rain.get('mixGain',1.); at=e['impactFrame']//2
        assert at+len(sound)<=count
        stem[at:at+len(sound)]+=pan(sound,e['pan'])
        ledger.append(dict(eventId=e['id'],impactFrame=e['impactFrame'],dryResponseEndFrame=(at+len(sound))*2))
    return stem,ledger

def timeline_rain(rain,ledger):
    cues=[]
    for e,r in zip(rain['events'],ledger):
        assert e['id']==r['eventId']
        p=e['contactPosition_m']; fall=.36
        cues.append(dict(**e,dryResponseEndFrame=r['dryResponseEndFrame'],drop=dict(releaseFrame=e['impactFrame']-round(fall*CLOCK),contactFrame=e['impactFrame'],releasePosition_m=[p[0],p[1],p[2]+.5*9.81*fall**2],contactPosition_m=p,trajectory='ballistic from rest; p(t)=releasePosition+[0,0,-0.5*9.81*t*t], seconds since release; authored')))
    return dict(**{k:v for k,v in rain.items() if k!='events'},events=cues)
