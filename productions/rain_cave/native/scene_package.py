"""Browser-independent scene inputs and subframe animation evaluation.

This module prepares native renderer inputs; it does not claim to render pixels.
All geometry is metres, right-handed Z up; caches retain their authored rates.
"""
from pathlib import Path
import argparse
import json
import math
import wave
import numpy as np

class ScenePackage:
    def __init__(self, root: Path):
        self.root = root
        read = lambda name: json.loads((root/name).read_text())
        self.review = read('review.json')
        self.cameras = read('camera.json')
        self.optical = read('optical-scene.json')
        self.plants = read('plant-motion.json')
        self.debris = read('debris-motion.json')
        self.weather = read('weather.json')
        self.cues = read('drip-cues.json')
        self.runoff = read('runoff-surfaces.json')
        self.geometry = {name: self.map(name+'.bin', '<f4', (self.review['vertices'], width))
                         for name, width in [('positions',3),('normals',3),('colours',3),('materials',4),('motion',4)]}
        self.nodes = self.map('optical-nodes.bin','<f4', (self.optical['nodes'][1],self.optical['nodes'][0],4))
        self.triangles = self.map('optical-triangles.bin','<f4',(self.optical['triangles'][1],self.optical['triangles'][0],4))
        self.plant_frames = self.map('plant-motion.bin','u1',(self.plants['frames'],self.plants['count'],2))
        self.debris_frames = self.map('debris-motion.bin','<f4',(self.debris['frames'],self.debris['count'],8))
        self.wet_frames = self.map('ground-wetness.bin','u1',(433,4096))
        with wave.open(str(root/'listen.wav')) as audio:
            self.audio = dict(channels=audio.getnchannels(),sample_rate=audio.getframerate(),samples=audio.getnframes(),duration=audio.getnframes()/audio.getframerate())
        if len(self.cameras)!=5185 or self.audio['duration']!=216:
            raise ValueError('Scene and soundtrack must cover exactly 216 seconds')

    def map(self, name, dtype, shape):
        path = self.root/name
        if path.stat().st_size != math.prod(shape)*np.dtype(dtype).itemsize:
            raise ValueError(f'{name}: size does not match declared layout')
        return np.memmap(path,dtype=dtype,mode='r',shape=shape)

    @staticmethod
    def pair(time, fps, count):
        frame = min(count-1, max(0., time*fps))
        a = int(frame)
        return a,min(a+1,count-1),frame-a

    def sample(self, time):
        if not math.isfinite(time) or not 0<=time<=216:
            raise ValueError('Sample time must be finite and in [0,216] seconds')
        a,b,u = self.pair(time,24,len(self.cameras));A,B=self.cameras[a],self.cameras[b]
        camera = {k:np.asarray(A[k])*(1-u)+np.asarray(B[k])*u for k in ['eye','target','lens','aperture_f_number']}
        camera['focus_distance_m'] = 1/((1-u)/A['focus_distance_m']+u/B['focus_distance_m'])
        a,b,u = self.pair(time,self.plants['fps'],self.plants['frames'])
        texture = np.zeros((math.ceil(self.plants['count']/128)*128,4),dtype=np.uint8)
        n=self.plants['count']
        texture[:n,:2]=np.floor(self.plant_frames[a].astype(float)*(1-u)+self.plant_frames[b]*u+.5).astype(np.uint8)
        texture[:n,2]=np.floor(np.asarray(self.plants['heights'])/1.5*255+.5).clip(0,255).astype(np.uint8)
        texture[:n,3]=255
        texture[:4096,3]=self.wet_frames[min(432,int(time*2))]
        a,b,u = self.pair(time,self.debris['fps'],self.debris['frames'])
        A,B=self.debris_frames[a],self.debris_frames[b]
        blend=np.where(A[:,6]==B[:,6],u,0)[:,None]
        particles=(A*(1-blend)+B*blend).astype(np.float32)
        return camera,texture.reshape(-1,128,4),particles

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene',type=Path,default=Path('build/scenes/rain_cave'))
    parser.add_argument('--seconds',type=float,default=0)
    parser.add_argument('--output',type=Path,default=Path('build/renders/metal-prepared-frame.npz'))
    args=parser.parse_args();scene=ScenePackage(args.scene)
    camera,plants,debris=scene.sample(args.seconds)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    np.savez(args.output,**camera,plant_texture=plants,debris_state=debris)
    print(json.dumps({'status':'prepared_not_rendered','seconds':args.seconds,'vertices':scene.review['vertices'],'optical_triangles':scene.optical['triangle_count'],'audio':scene.audio,'output':str(args.output)},indent=2))
