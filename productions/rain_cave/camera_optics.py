"""Thin-lens shot focus plan. Metres, 36 mm sensor, finite circular aperture."""
from dataclasses import dataclass
from pathlib import Path
import json,math
import numpy as np
@dataclass(frozen=True)
class ThinLens:
    focal_length_mm: float
    focus_distance_m: float
    f_number: float
    sensor_width_mm: float=36.
    def __post_init__(self):
        if not all(math.isfinite(x) and x>0 for x in (self.focal_length_mm,self.focus_distance_m,self.f_number,self.sensor_width_mm)) or self.focus_distance_m<=self.focal_length_mm/1000:raise ValueError('Positive finite lens parameters and focus beyond focal length required')
    @property
    def radius_m(self):return self.focal_length_mm/1000/(2*self.f_number)
    def blur_pixels(self,depth,width=960):
        # Projective thin-lens convention: preserves authored central-ray FOV.
        return 2*self.radius_m*self.focal_length_mm/self.sensor_width_mm*abs(1/depth-1/self.focus_distance_m)*width

def apply_optics(cameras,keys,objects):
    resolved=[]
    for key in keys:
        group=None if key['lens']<40 else ('percussion_tins' if key['target'][1]>1.5 else ('droning_bottles' if key['target'][1]<.1 else 'dinging_bottles'))
        eye=np.array(key['eye']);forward=np.array(key['target'])-eye;forward/=np.linalg.norm(forward)
        depths=[float((np.array(o['position_m'])+[0,0,h]-eye)@forward) for o in objects if group is None or o['instrument_group']==group for h in (0,o['parameters']['height_m'])]
        near,far=min(depths),max(depths);focus=2*near*far/(near+far)
        resolved.append(dict(seconds=key['seconds'],group=group or 'all groups',focus_distance_m=focus,f_number=(.5 if key['seconds']==0 else 1.4) if group is None else 1.0,near_subject_m=near,far_subject_m=far))
    for i,c in enumerate(cameras):
        t=i/24;a,b=next(((a,b) for a,b in zip(resolved,resolved[1:]) if a['seconds']<=t<=b['seconds']),(resolved[-2],resolved[-1]))
        u=np.clip((t-a['seconds'])/(b['seconds']-a['seconds']),0,1);u=u*u*(3-2*u)
        c['focus_distance_m']=float(1/((1-u)/a['focus_distance_m']+u/b['focus_distance_m']))
        c['aperture_f_number']=float(1/((1-u)/a['f_number']+u/b['f_number']))
        c['focus_group']=a['group'] if u<.5 else b['group']
    return resolved

def export_existing(out):
    cameras=json.loads((out/'camera.json').read_text());review=json.loads((out/'review.json').read_text());objects=json.loads((out/'layout.json').read_text())['objects']
    plan=apply_optics(cameras,review['keys'],objects)
    (out/'camera.json').write_text(json.dumps(cameras,separators=(',',':')));(out/'camera-optics.json').write_text(json.dumps(plan,indent=2))
    review['dof']=True;review['aperture_model']='sampled circular thin lens';(out/'review.json').write_text(json.dumps(review))
if __name__=='__main__':export_existing(Path('build/scenes/rain_cave'))
