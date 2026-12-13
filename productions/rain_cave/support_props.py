"""Reference-sized explicit support meshes. Metres; no CSG or load rating."""
from dataclasses import dataclass
import math
import numpy as np
from waxworks.mesh_preview.container_mesh import Mesh

@dataclass(frozen=True)
class ConcreteBlock:
    length: float=.396875
    width: float=.193675
    height: float=.193675
    shell: float=.0333375
    web: float=.0254
    end_shell: float=.0254
    core_radius: float=.018
    bevel: float=.002
    seed: int=1997
    def __post_init__(self):
        if min(self.length,self.width,self.height,self.shell,self.web,self.bevel)<=0 or self.shell*2>=self.width or 2*self.shell+self.web>=self.length:raise ValueError('Invalid block dimensions')
    def mesh(self,name,position=(0,0,0),orientation='side'):
        if orientation not in ('side','upright','normal'):raise ValueError('Block orientation')
        L,W,H=self.length,self.width,self.height;b=self.bevel
        vertices=[];faces=[]
        def place(x,y,z):
            if orientation=='side':p=(x,-z+H/2,y+W/2)
            elif orientation=='upright':p=(y,-z+H/2,-x+L/2)
            else:p=(x,y,z)
            return tuple(a+c for a,c in zip(p,position))
        def quad(points,reverse=False):
            k=len(vertices);vertices.extend(points)
            for tri in [(0,1,2),(0,2,3)]:
                a,c,d=(points[t] for t in tri)
                if np.linalg.norm(np.cross(np.subtract(c,a),np.subtract(d,a)))<1e-12:continue
                faces.append(tuple(k+t for t in (tri[::-1] if reverse else tri)))
        # Two explicit annular cells share the central web. No interior divider
        # wall is emitted at their seam. Rounded cores use a sampled SDF contour.
        for cell in range(2):
            left,right=(-L/2,0) if cell==0 else (0,L/2)
            hole_left,hole_right=(-L/2+self.end_shell,-self.web/2) if cell==0 else (self.web/2,L/2-self.end_shell)
            cx=(hole_left+hole_right)/2;hx=(hole_right-hole_left)/2;hy=W/2-self.shell
            angles=sorted(set([i*math.tau/64 for i in range(64)]+[math.atan2(y,x-cx)%math.tau for x in [left,right] for y in [-W/2,W/2]]))
            layers=[(0,1),(b,0),(H-b,0),(H,1)]
            outer=[];inner=[]
            for z,end in layers:
                outside=[];inside=[]
                for angle in angles:
                    dx,dy=math.cos(angle),math.sin(angle)
                    low=left+(b*end if cell==0 else 0);high=right-(b*end if cell==1 else 0)
                    t=min((high-cx)/dx if dx>1e-9 else ((low-cx)/dx if dx< -1e-9 else 1e9),(W/2-b*end)/max(abs(dy),1e-9))
                    x,y=cx+t*dx,t*dy
                    # Shallow recessed end, leaving raised mortar/grip ribs.
                    if (cell==0 and x<left+.004) or (cell==1 and x>right-.004):
                        recess=.006*max(0.,min(1.,(W/2-abs(y)-.013)/.008))
                        x+=recess if cell==0 else -recess
                    outside.append(place(x,y,z))
                    radius=self.core_radius;half=np.array([hx+b*end,hy+b*end]);direction=np.array([dx,dy]);lo,hi=0.,float(np.linalg.norm(half))
                    for _ in range(28):
                        mid=(lo+hi)/2;q=np.abs(direction*mid)-(half-radius)
                        distance=np.linalg.norm(np.maximum(q,0))+min(max(q),0)-radius
                        if distance>0:hi=mid
                        else:lo=mid
                    inside.append(place(cx+dx*(lo+hi)/2,dy*(lo+hi)/2,z))
                outer.append(outside);inner.append(inside)
            count=len(angles)
            for j in range(count):
                k=(j+1)%count
                quad([outer[3][j],outer[3][k],inner[3][k],inner[3][j]])
                quad([outer[0][j],outer[0][k],inner[0][k],inner[0][j]],True)
                # Determine seam before orientation by angular ray endpoints.
                seam_angles=[math.atan2(y,-cx)%math.tau for y in [-W/2,W/2]]
                middle=(angles[j]+((angles[k]-angles[j])%math.tau)/2)%math.tau
                seam=(math.cos(middle)>0 if cell==0 else math.cos(middle)<0) and abs(math.tan(middle)*cx)<W/2
                for layer in range(3):
                    if not seam:quad([outer[layer][j],outer[layer][k],outer[layer+1][k],outer[layer+1][j]])
                    quad([inner[layer][j],inner[layer+1][j],inner[layer+1][k],inner[layer][k]])
        return Mesh(name,'concrete',vertices,faces)

@dataclass(frozen=True)
class WoodenPlank:
    length: float=1.65
    width: float=.28575
    thickness: float=.0381
    months: float=120
    seed: int=1997
    def mesh(self,name,position):
        from scaffold_assembly import Exposure,plank
        v,f=plank(Exposure(self.months,shelter=.4,seed=self.seed))
        v[:,0]*=self.length/1.1;v[:,1]*=self.width/.24;v[:,2]*=self.thickness/.04
        v[:,2]-=v[:,2].min();v+=np.array(position)
        return Mesh(name,'wood',v.tolist(),f.tolist())

def top_height(mesh,x,y):
    v=np.asarray(mesh.vertices);f=np.asarray(mesh.triangles);a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]
    det=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1]);safe=np.where(abs(det)<1e-12,1,det)
    u=((b[:,1]-c[:,1])*(x-c[:,0])+(c[:,0]-b[:,0])*(y-c[:,1]))/safe
    w=((c[:,1]-a[:,1])*(x-c[:,0])+(a[:,0]-c[:,0])*(y-c[:,1]))/safe
    z=u*a[:,2]+w*b[:,2]+(1-u-w)*c[:,2]
    valid=(abs(det)>1e-12)&(u>=-1e-7)&(w>=-1e-7)&(u+w<=1+1e-7)
    if not valid.any():raise ValueError('No support under placement')
    return float(z[valid].max())
