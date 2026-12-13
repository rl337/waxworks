"""Threaded triangle BVH for shared dielectric scene tracing; metres, linear RGB."""
import json
from pathlib import Path
import numpy as np
from waxworks.rendering.dielectric import DielectricMaterial,DIELECTRIC_GLSL,CLEAR_GLASS,AMBER_GLASS,GREEN_GLASS,WATER

class OpticalScene:
    def __init__(self,surfaces,materials=None,objects=()):
        self.surfaces=surfaces
        self.objects=objects
        self.materials=materials or {}

    def export(self,meshes,out):
        records=[];names=[];labels=[]
        for mesh in meshes:
            surface=self.surfaces.resolve(mesh)
            is_glass=3.5<surface.kind<4.5
            # Nearby solid receivers/occluders; distant terrain/vegetation use environment probe.
            if not is_glass and (surface.kind>=6.5 or mesh.name.startswith('pebble_')):continue
            v=np.array(mesh.vertices,float);f=np.array(mesh.triangles,int)
            if not len(f):continue
            fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
            valid=np.linalg.norm(fn,axis=1)>1e-12;f=f[valid];fn=fn[valid]
            if is_glass and np.sum(np.einsum('ij,ij->i',v[f[:,0]],fn))<0:
                f=f[:,[0,2,1]];fn=-fn
            n=np.zeros_like(v)
            for j in range(3):np.add.at(n,f[:,j],fn)
            n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)
            c=surface.colour
            sigma=(AMBER_GLASS if c[0]>c[1]*1.4 else (GREEN_GLASS if c[1]>c[0]*1.4 else CLEAR_GLASS)).absorption_per_m
            material=self.materials.get(mesh.name,DielectricMaterial(absorption_per_m=sigma))
            data=np.zeros((len(f),7,4),np.float32)
            data[:,:3,:3]=v[f];data[:,3:6,:3]=n[f]
            data[:,0,3]=material.ior if is_glass else 0
            data[:,1,3]=len(names)+1
            data[:,2,3]=surface.kind
            data[:,6,:3]=material.absorption_per_m if is_glass else c
            records.extend(data);names.append(dict(name=mesh.name,glass=is_glass,triangles=len(f)))
        # One transport/label proxy per scored upright container, shared across surfaces.
        for i,obj in enumerate(self.objects):
            glass=obj['glass_variant'] is not None
            sigma=({'brown':AMBER_GLASS,'green':GREEN_GLASS,'clear':CLEAR_GLASS}[obj['glass_variant']].absorption_per_m if glass else (0,0,0))
            label=i%3 if glass else {'tin_back':3,'tin_low':4,'tin_tick':5,'tin_answer':6}[obj['source_id']]
            labels.append([obj['position_m']+[obj['parameters']['height_m']],
                           [obj['parameters']['diameter_m']/2,label,obj.get('label_rotation_rad',0),0 if glass else 1],
                           list(sigma)+[obj['parameters']['wall_m'] if glass else 0]])
        tris=np.asarray(records);low=tris[:,:3,:3].min(axis=1);high=tris[:,:3,:3].max(axis=1);centres=(low+high)*.5
        nodes=[];ordered=[]
        def build(ids):
            index=len(nodes);nodes.append(None)
            lo=low[ids].min(axis=0);hi=high[ids].max(axis=0)
            first=-1;count=0
            if len(ids)<=6:
                first=len(ordered);count=len(ids);ordered.extend(ids)
            else:
                axis=int(np.argmax(hi-lo));sort=ids[np.argsort(centres[ids,axis],kind='stable')];mid=len(ids)//2
                build(sort[:mid]);build(sort[mid:])
            nodes[index]=[list(lo)+[len(nodes)],list(hi)+[first],[count,0,0,0]]
        build(np.arange(len(tris)))
        def packed(name,values):
            a=np.asarray(values,np.float32).reshape(-1,4);height=(len(a)+1023)//1024
            result=np.zeros((height*1024,4),np.float32);result[:len(a)]=a;result.tofile(out/name)
            return [1024,height]
        label_base=len(nodes)*3
        node_data=np.concatenate([np.asarray(nodes).reshape(-1,4),np.asarray(labels).reshape(-1,4)])
        meta=dict(label_base=label_base,label_count=len(labels),nodes=packed('optical-nodes.bin',node_data),triangles=packed('optical-triangles.bin',tris[ordered]),node_count=len(nodes),triangle_count=len(tris),meshes=names)
        (out/'optical-scene.json').write_text(json.dumps(meta))
        (out/'dielectric.glsl').write_text(DIELECTRIC_GLSL)
        material_data={name:dict(ior=m.ior,absorption_per_m=m.absorption_per_m) for name,m in [('clear',CLEAR_GLASS),('green',GREEN_GLASS),('amber',AMBER_GLASS),('water',WATER)]}
        (out/'refraction'/'materials.json').write_text(json.dumps(material_data))
        (out/'refraction'/'dielectric.glsl').write_text(DIELECTRIC_GLSL)
        print('Optical BVH:',len(nodes),'nodes,',len(tris),'triangles')
