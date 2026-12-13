"""Native evaluated debris, rain and restrained surface runoff geometry."""
import math
import numpy as np

class Particles:
    def __init__(self,scene):
        self.scene=scene;self.meshes=[]
        for p in scene.debris['particles']:
            m=p['mesh'];indices=np.asarray(m['triangles']).reshape(-1)
            self.meshes.append((np.asarray(m['vertices'])[indices],np.asarray(m['normals'])[indices],np.asarray(m['tones'])[indices],np.asarray(m['alpha'])[indices],p))
        self.start=next((i/4 for i,w in enumerate(scene.weather) if w['rate']>0),-1)
        contacts={h['id']:h for h in scene.plants['contacts']}
        self.cues=[]
        for event in scene.cues:
            e=dict(event)
            if e['id'] in contacts:
                h=contacts[e['id']];e.update(impact=h['time'],hit=h['position'][2],contactPosition_m=h['position'])
            self.cues.append(e)
        normals=[]
        def point(a,b):return [math.cos(a)*math.sin(b),math.sin(a)*math.sin(b),math.cos(b)]
        for j in range(4):
            for k in range(8):
                a,A,b,B=k*math.pi/4,(k+1)*math.pi/4,j*math.pi/4,(j+1)*math.pi/4
                normals.extend(point(x,y) for x,y in [(a,b),(A,b),(A,B),(a,b),(A,B),(a,B)])
        self.bead_normals=np.array(normals)
    @staticmethod
    def hash(x):return (math.sin(x*127.1+311.7)*43758.5453)%1
    def evaluate(self,t,c,states):
        vertices=[];normals=[];colours=[]
        f=np.asarray(c['target'])-c['eye'];f/=np.linalg.norm(f);right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,f)
        for state,(v,n,tone,alpha,p) in zip(states,self.meshes):
            x,y,z=state[3:6];cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z)
            matrix=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
            if p['kind']=='dust':world=v[:,0,None]*right+v[:,1,None]*up;normal=np.tile(-f,(len(v),1))
            else:world=v@matrix.T;normal=n@matrix.T
            vertices.append(world+state[:3]);normals.append(normal)
            colours.append(np.column_stack((tone[:,None]*np.asarray(p['colour']),p['opacity']*min(1,state[7]*2)*alpha)))
        def bead(point,radius,stretch,opacity):
            if point[2]<0:return
            vertices.append(self.bead_normals*np.array([radius,radius,radius*stretch])+point);normals.append(self.bead_normals)
            colours.append(np.tile([.36,.46,.49,opacity],(len(self.bead_normals),1)))
        weather=self.scene.weather;rate=sum(weather[max(0,min(len(weather)-1,int((t-j*.5)*4)))]['rate'] for j in range(12))/12
        intensity=min(1,rate/16);wet=min(1,weather[min(len(weather)-1,int(t*4))]['wetness']*3);onset=0 if self.start<0 else np.clip((t-self.start)/2,0,1)
        for i,s in enumerate(x for x in self.scene.runoff if x['kind']=='bottle'):
            for slot in range(2):
                if onset<=0 or slot==1 and intensity<.65:continue
                progress=((t-self.start+self.hash(i*13+slot*97)*7.5)%7.5)/7.5
                fade=min(1,progress*8,(1-progress)*8)*onset*min(1,wet*.7+intensity*.6)
                if fade<.02:continue
                angle=-math.pi/2+(self.hash(i*29+slot*7)-.5)*2.7;h=s['height']*(.82-.70*progress)
                radius=np.interp(h,np.asarray(s['profile'])[:,0],np.asarray(s['profile'])[:,1]);size=.0008+self.hash(i+slot*83)*.00035
                bead([s['position'][0]+math.cos(angle)*(radius+size*.55),s['position'][1]+math.sin(angle)*(radius+size*.55),s['position'][2]+h],size,1.35,.30*fade)
        for i,s in enumerate(x for x in self.scene.runoff if x['kind']=='ledge'):
            if onset<=0 or intensity<.15:continue
            progress=((t-self.start+self.hash(i+207)*9)%9)/9
            if progress>.35:continue
            x=s['lo'][0]+self.hash(i+61)*(s['hi'][0]-s['lo'][0]);z=max(s['lo'][2],s['hi'][2]-progress*9*.03);fade=min(1,progress*18,(.35-progress)*18)*onset*intensity
            bead([x,s['lo'][1]-.0007,z],.0009,1.5,.26*fade)
        rain=[]
        for e in self.cues:
            if e['release']-(.45 if e.get('anchor') else 0)<=t<e['impact']:
                age=max(0,t-e['release']);growth=min(1,(t-e['release']+.45)/.45) if e.get('anchor') else 1
                rain.append([e['x'],e['y'],e['roof']-4.905*age*age,.00035+.0018*growth**(1/3)])
            elif e['impact']<=t<e['impact']+.14:
                age=t-e['impact']
                for k in range(6):
                    a=k*math.pi/3;rain.append([e['x']+math.cos(a)*age*.16,e['y']+math.sin(a)*age*.16,e['hit']+.002+.45*age-4.905*age*age,.0008])
            elif e.get('anchor') and e['impact']<=t<e['impact']+.65:rain.append([e['x'],e['y'],e['hit']+.0008,.0008])
        return [np.concatenate(x).astype('<f4') for x in [vertices,normals,colours]],np.asarray(rain,dtype='<f4').reshape(-1,4)
