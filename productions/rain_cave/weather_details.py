"""Bounded rain deposition and runoff proxy export, driven by the score event ledger."""
import json
import numpy as np

def export_weather_details(out,events,meshes,objects):
    grid=np.zeros((64,64));frames=[];ordered=sorted((e for e in events if e['hit']<.02),key=lambda e:e['impact']);cursor=0
    for frame in range(433):
        t=frame/2;grid*=np.exp(-.5/180)
        while cursor<len(ordered) and ordered[cursor]['impact']<=t:
            e=ordered[cursor];x=int((e['x']+6)/12*64);y=int((e['y']+6)/12*64)
            if 0<=x<64 and 0<=y<64:grid[y,x]+=1
            cursor+=1
        frames.append(np.rint((1-np.exp(-grid*.7))*255).astype('uint8'))
    np.stack(frames).tofile(out/'ground-wetness.bin')
    surfaces=[]
    for obj in objects:
        if obj['glass_variant'] is None:
            height=obj['parameters']['height_m'];radius=obj['parameters']['diameter_m']/2
            surfaces.append(dict(id=obj['source_id'],kind='bottle',position=obj['position_m'],profile=[[0,radius],[height,radius]],height=height))
            continue
        mesh=next(m for m in meshes if m.name==obj['source_id']+'_hollow_body')
        v=np.asarray(mesh.vertices);base=np.asarray(obj['position_m']);local=v-base
        heights=np.unique(local[:,2]);profile=[[float(z),float(np.linalg.norm(local[np.isclose(local[:,2],z),:2],axis=1).max())] for z in heights]
        surfaces.append(dict(id=obj['source_id'],kind='bottle',position=base.tolist(),profile=profile,height=obj['parameters']['height_m']))
    for mesh in meshes:
        if mesh.name.startswith(('bench_plank','bench_block','low_block_ledge','fallen_board','sill','deck_','tin_block','wind_block')):
            v=np.asarray(mesh.vertices);surfaces.append(dict(id=mesh.name,kind='ledge',lo=v.min(axis=0).tolist(),hi=v.max(axis=0).tolist()))
    (out/'runoff-surfaces.json').write_text(json.dumps(surfaces))
