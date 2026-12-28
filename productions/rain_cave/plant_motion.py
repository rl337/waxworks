"""Fixed-step root/tip particle response to injected wind and rain contact impulses."""
from dataclasses import dataclass
import json
import numpy as np

@dataclass(frozen=True)
class NoiseWind:
    patch_scale_m: float=3.5
    speed: float=1.35
    strength: float=.70
    direction: tuple=(1.,-.15)
    pitch_cues: tuple=()

    def sample(self,points,time):
        p=points/self.patch_scale_m+np.array([time*self.speed, time*.09,0])
        cell=np.floor(p);f=p-cell;f=f*f*(3-2*f)
        def noise(shift):
            result=np.zeros(len(p))
            for x in (0,1):
                for y in (0,1):
                    for z in (0,1):
                        q=cell+np.array([x,y,z])+shift
                        h=np.sin(q@np.array([127.1,311.7,74.7]))*43758.5453
                        weight=np.prod(np.where(np.array([x,y,z]),f,1-f),axis=1)
                        result+=(h-np.floor(h))*weight
            return result*2-1
        direction=np.asarray(self.direction,dtype=float)
        if self.pitch_cues:
            pitch=self.pitch_cues[0][1]
            for start,note in self.pitch_cues[1:]:
                u=np.clip((time-start)/1.2,0,1);u=u*u*(3-2*u)
                pitch=pitch+(note-pitch)*u
            turn=np.clip((pitch-50)/8,0,1)
            direction=np.array([1.,-.15-.85*turn])
        direction=direction/np.linalg.norm(direction)
        # Strictly positive gust envelope: varying strength, no wind reversal.
        intensity=.90+.40*noise(0)+.18*noise(19.7)+.12*np.sin(time*2.3+p[:,0])
        return self.strength*intensity[:,None]*direction

class PlantParticles:
    def __init__(self,plants,wind):
        self.plants=np.asarray(plants,dtype=float);self.wind=wind

    def contacts(self,events):
        hits=[];p=self.plants
        for e in events:
            # Preserve scored vessel hits. Only unscored free rain can hit plants.
            if e['anchor'] is not None:continue
            distance=np.linalg.norm(p[:,:2]-[e['x'],e['y']],axis=1)
            top=p[:,2]+p[:,3]
            candidates=np.flatnonzero((distance<.085)&(top<e['roof'])&(top>e['hit']+.02))
            if not len(candidates):continue
            i=int(candidates[np.argmax(top[candidates])])
            hit_time=e['release']+np.sqrt(2*(e['roof']-top[i])/9.81)
            hits.append(dict(id=e['id'],particle=i,time=float(hit_time),position=[e['x'],e['y'],float(top[i])]))
        return hits

    def export(self,out,events,duration=216,fps=12):
        if fps<=0 or 60%fps:raise ValueError("cache fps must divide 60")
        p=self.plants;n=len(p);dt=1/60
        contacts=self.contacts(events);schedule={}
        for hit in contacts:schedule.setdefault(round(hit['time']/dt),[]).append(hit)
        angle=self.wind.sample(p[:,:3]+np.array([0,0,1]),0).copy();velocity=np.zeros((n,2))
        stiffness=18+20*(1-p[:,4]);damping=5+2*(1-p[:,4])
        frames=[]
        for step in range(round(duration/dt)+1):
            t=step*dt
            if step%6==0:force=self.wind.sample(p[:,:3]+np.array([0,0,1]),t)*stiffness[:,None]
            for hit in schedule.get(step,[]):
                i=hit['particle'];direction=np.array(hit['position'][:2])-p[i,:2]
                direction=direction/max(np.linalg.norm(direction),.01)
                velocity[i]+=direction*.8
            velocity+=(force-stiffness[:,None]*angle-damping[:,None]*velocity)*dt
            angle+=velocity*dt
            length=np.linalg.norm(angle,axis=1);angle*=np.minimum(1,.85/np.maximum(length,1e-9))[:,None]
            if step%(60//fps)==0:frames.append(np.rint(np.clip((angle+.9)/1.8,0,1)*255).astype('uint8'))
        assert all(np.isfinite(frame).all() for frame in frames)
        np.stack(frames).tofile(out/'plant-motion.bin')
        (out/'plant-motion.json').write_text(json.dumps(dict(count=n,fps=fps,frames=len(frames),heights=p[:,3].tolist(),contacts=contacts,decode_scale=1.8,decode_bias=-.9)))
        print(f'Plant motion: {n} root/tip pairs, {len(frames)} frames, {len(contacts)} rain contacts')
