"""Deterministic airborne debris, injected wind and authored local eddies."""
from dataclasses import dataclass
from pathlib import Path
import json
import numpy as np

@dataclass(frozen=True)
class Eddy:
    centre: tuple
    radius: float
    angular_speed: float
    lift: float=0.
    axis: tuple=(0.,0.,1.)
    strength_keys: tuple=((0.,1.),(216.,1.))
    def __post_init__(self):
        values=(*self.centre,self.radius,self.angular_speed,self.lift,*self.axis)
        if not np.isfinite(values).all() or self.radius<=0 or np.linalg.norm(self.axis)<1e-6:raise ValueError('Finite eddy values, positive radius and nonzero axis required')
        if not self.strength_keys or any(b[0]<=a[0] for a,b in zip(self.strength_keys,self.strength_keys[1:])):raise ValueError('Ordered strength keys required')
    def sample(self,points,time):
        axis=np.asarray(self.axis)/np.linalg.norm(self.axis);offset=points-self.centre
        radial=offset-np.outer(offset@axis,axis)
        envelope=np.exp(-np.sum(offset**2,axis=1)/(self.radius*self.radius))
        strength=np.interp(time,*np.asarray(self.strength_keys).T)
        return (np.cross(axis,radial)*self.angular_speed+axis*self.lift)*envelope[:,None]*strength

@dataclass(frozen=True)
class ParticleFamily:
    kind: str
    count: int
    drag: float
    gravity: float
    settling_speed: float
    spin: float
    bounce: float
    length_range: tuple
    width_range: tuple
    opacity: float=1.
    def __post_init__(self):
        if self.kind not in ('leaf','fragment','dust') or self.count<1 or self.drag<=0 or not 0<=self.opacity<=1:raise ValueError('Invalid particle family')
        if not np.isfinite([self.drag,self.gravity,self.settling_speed,self.spin,self.bounce,*self.length_range,*self.width_range]).all():raise ValueError('Finite particle parameters required')
        if self.gravity<0 or self.settling_speed<0 or self.spin<0 or not 0<=self.bounce<=1:raise ValueError('Nonnegative response and bounded bounce required')
        if any(len(r)!=2 or not 0<r[0]<=r[1] for r in [self.length_range,self.width_range]):raise ValueError('Positive ordered size ranges required')

class DebrisParticles:
    def __init__(self,wind,families,eddies=(),seed=71097,preroll=12.,wind_speed_scale=1.8,maximum_speed=3.):
        count=sum(f.count for f in families)
        if not 1<=count<=512 or not 0<=preroll<=30 or len(eddies)>12:raise ValueError('Particle/eddy/preroll budget exceeded')
        self.wind_speed_scale=wind_speed_scale;self.maximum_speed=maximum_speed
        self.families=tuple(families);self.wind=wind;self.eddies=tuple(eddies);self.count=count;self.seed=seed;self.preroll=preroll
    def simulate(self,duration=216,fps=24):
        if not 0<duration<=216 or fps not in (12,24,30,60,120):raise ValueError('Duration/fps outside bake budget')
        rng=np.random.default_rng(self.seed);n=self.count;dt=1/120
        p=rng.uniform([-3.5,-1.5,.15],[3.2,3.,2.5],(n,3));v=np.zeros_like(p)
        angles=rng.uniform(-np.pi,np.pi,(n,3));spin=rng.uniform(-5,5,(n,3));generation=np.zeros(n)
        age=rng.uniform(0,8,n);lifetime=rng.uniform(14,24,n)
        family=[f for f in self.families for _ in range(f.count)]
        drag=np.array([f.drag for f in family])*rng.uniform(.85,1.15,n)
        gravity=np.array([f.gravity for f in family]);settling=np.array([f.settling_speed for f in family]);bounce=np.array([f.bounce for f in family])
        spin*=np.array([f.spin/5 for f in family])[:,None]
        is_leaf=np.array([f.kind=='leaf' for f in family]);is_dust=np.array([f.kind=='dust' for f in family])
        frames=[];start=-round(self.preroll/dt);steps=round(duration/dt)
        for step in range(start,steps+1):
            t=step*dt
            if step>=0 and step%(120//fps)==0:frames.append(np.column_stack([p,angles,generation,age]).astype('<f4'))
            if step==steps:break
            if step==start or step%6==0:
                wind=self.wind.sample(p,max(t,0));target=np.column_stack([wind*self.wind_speed_scale,-settling])
                for eddy in self.eddies:target+=eddy.sample(p,max(t,0))
            v+=(target-v)*drag[:,None]*dt;v[:,2]-=gravity*dt
            # Broad leaves shed lift as they tumble; fine dust has no flutter force.
            v[is_leaf,2]+=.65*np.sin(angles[is_leaf,0]*2+t*5)*dt
            speed=np.linalg.norm(v,axis=1);v*=np.minimum(1,self.maximum_speed/np.maximum(speed,1e-9))[:,None]
            p+=v*dt;age+=dt
            angles+=(spin+np.column_stack([v[:,1],v[:,0],v[:,2]])) * dt
            # Ground contact is a light bounce, followed by brief sliding/settling.
            hit=p[:,2]<.025;p[hit,2]=.025;v[hit,2]=abs(v[hit,2])*bounce[hit];v[hit,:2]*=.94
            dead=(age>lifetime)|(is_dust&hit)|(p[:,0]>4.)|(p[:,1]<-4.)|(p[:,1]>4.)|(p[:,2]>3.5)
            k=int(dead.sum())
            if k:
                p[dead]=rng.uniform([-3.8,-.6,.3],[-3.1,3.5,2.6],(k,3));v[dead]=0;age[dead]=0;generation[dead]+=1
                angles[dead]=rng.uniform(-np.pi,np.pi,(k,3))
        return np.stack(frames),spin
    def export(self,out,duration=216,fps=60):
        frames,spin=self.simulate(duration,fps);frames.tofile(out/'debris-motion.bin')
        rng=np.random.default_rng(self.seed+1)
        from debris_shapes import Leaf,PlantFragment,DustMote
        particles=[]
        for family in self.families:
            for _ in range(family.count):
                colour=[.51,.44,.32] if family.kind=='dust' else [float(rng.uniform(.28,.48)),float(rng.uniform(.18,.32)),.07]
                length=float(rng.uniform(*family.length_range))*2;width=float(rng.uniform(*family.width_range))*2
                shape={'leaf':Leaf,'fragment':PlantFragment,'dust':DustMote}[family.kind](length,width,self.seed+len(particles))
                particles.append(dict(kind=family.kind,length=length,width=width,colour=colour,opacity=family.opacity,mesh=shape.mesh()))
        (out/'debris-motion.json').write_text(json.dumps(dict(count=self.count,stride=8,fps=fps,frames=len(frames),preroll_seconds=self.preroll,seed=self.seed,particles=particles,fields=['x','y','z','roll','pitch','yaw','generation','age'],collision='ground only; scene obstacle collisions not yet implemented')))
        print('Debris particles:',frames.shape,'bytes',frames.nbytes,'initial airborne',int((frames[0,:,2]>.05).sum()))

def export_debris(out):
    from plant_motion import NoiseWind
    root=Path(__file__).parent;config=json.loads((root/'debris-effects.json').read_text())
    track=json.loads((out/'wind-motion.json').read_text())
    eddies=[Eddy(**{k:v for k,v in e.items() if k!='name'}) for e in config['eddies']]
    families=[ParticleFamily(**f) for f in config['families']]
    DebrisParticles(NoiseWind(pitch_cues=tuple(tuple(c) for c in track['cues'])),families,eddies,seed=config['seed'],preroll=config['preroll_seconds'],wind_speed_scale=config['wind_speed_scale'],maximum_speed=config['maximum_speed_m_s']).export(out,fps=config['cache_fps'])
    (out/'debris-effects.json').write_text(json.dumps(config,indent=2))
if __name__=='__main__':export_debris(Path('build/scenes/rain_cave'))
