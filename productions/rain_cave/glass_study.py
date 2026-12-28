"""Shared local glass-study geometry and light tracing; metres, linear RGB.

Smooth long-neck radii use the catalog's 330 ml envelope; absorption matches Tasklight.
The bottle is empty, sideways, with its axis along world X.
"""
from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

@dataclass(frozen=True)
class GlassStudy:
    radius: float = .0302
    height: float = .2265
    wall: float = .002
    bottom: float = .004
    body_end: float = .113
    shoulder_end: float = .165
    neck_base: float = .017
    finish_height: float = .018
    label_height: float = .079

    @property
    def axis_offset(self):
        return self.height*.4
    absorption: tuple = (18.,75.,210.)
    light_direction: tuple = (-.3,-.55,1.)

    def field(self, points):
        x,y,z=np.moveaxis(np.asarray(points),-1,0)
        h=x+self.axis_offset
        smooth=lambda t: np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
        heel=smooth(h/(self.height*.035))
        shoulder=smooth((h-self.body_end)/(self.shoulder_end-self.body_end))
        r=self.radius*(.87+.13*heel)-(self.radius-self.neck_base)*shoulder
        taper=smooth((h-self.shoulder_end)/(self.height-self.finish_height-self.shoulder_end))
        r-= (self.neck_base-.0115)*taper
        depth=(self.height-h)/self.finish_height
        knots=[0,.06,.17,.24,.78,.91,1.]
        radii=[.012,.0133,.0133,.0125,.0141,.0141,.0115]
        finish=np.full_like(h,radii[-1])
        for lo,hi,ra,rb in zip(knots,knots[1:],radii,radii[1:]):
            v=smooth((depth-lo)/(hi-lo))
            finish=np.where((depth>=lo)&(depth<=hi),ra+(rb-ra)*v,finish)
        r=np.where((depth>=0)&(depth<=1),finish,r)
        rho=np.hypot(y,z-self.radius)
        outer=np.maximum(rho-r,np.maximum(-h,h-self.height))
        # The crown glass thickens around a bore, rather than keeping the bead hollow.
        bore=np.where(depth<=1,.009,np.minimum(r-self.wall,.009+(r-self.wall-.009)*smooth(depth-1)))
        inner=np.maximum(rho-bore,self.bottom-h)
        # Round the exposed sealing-edge intersection without smoothing wall thickness away.
        blend=np.clip(.5+.5*(outer+inner)/.00035,0,1)
        return (-inner)*(1-blend)+outer*blend+.00035*blend*(1-blend)

    def normal(self, p):
        eps=1e-6
        n=np.stack([self.field(p+np.eye(3)[i]*eps)-self.field(p-np.eye(3)[i]*eps) for i in range(3)],axis=-1)
        return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12)

    def export(self, output, variant="classic-brown"):
        output=Path(output)
        # Stratified parallel light rays projected onto a horizontal emission plane.
        N=240; size=256; extent=np.array([.48,.36])
        grid=(np.arange(N)+.5)/N
        xx,yy=np.meshgrid((grid-.5)*.26,(grid-.5)*.14)
        ld=np.array(self.light_direction);ld/=np.linalg.norm(ld)
        direction=np.broadcast_to(-ld,(N*N,3)).copy()
        origins=np.stack([xx.ravel(),yy.ravel(),np.full(N*N,.08)],axis=-1)+ld*.18
        power=np.ones_like(origins); touched=np.zeros(N*N,dtype=bool)
        flux=np.zeros((size,size,3));deposits=0
        for bounce in range(12):
            if len(origins)==0:break
            distance=np.full(len(origins),.000025)
            floor=-origins[:,2]/direction[:,2]
            floor=np.where(floor>.00002,floor,10.)
            limit=np.minimum(floor,.8)
            active=np.ones(len(origins),bool)
            for step in range(220):
                ids=np.flatnonzero(active)
                if not len(ids):break
                sd=np.abs(self.field(origins[ids]+direction[ids]*distance[ids,None]))
                done=(sd<.000004)|(distance[ids]>=limit[ids])
                active[ids[done]]=False
                move=ids[~done]
                distance[move]+=np.maximum(.000002,sd[~done]*.50)
            hit=origins+direction*distance[:,None]
            isglass=(np.abs(self.field(hit))<.00001)&(distance<limit)
            h=hit[:,0]+self.axis_offset
            angle=np.arctan2(hit[:,2]-self.radius,hit[:,1])
            delta=np.arctan2(np.sin(angle-np.pi),np.cos(angle-np.pi))
            label=(h>.020)&(h<.020+self.label_height)&(np.abs(delta)<.8)&(np.hypot(hit[:,1],hit[:,2]-self.radius)>self.radius-.001)
            isglass &= ~label
            onfloor=(~isglass)&(~label)&(floor<.8)&touched
            q=origins[onfloor]+direction[onfloor]*floor[onfloor,None]
            tex=((q[:,:2]/extent+.5)*size).astype(int)
            valid=(tex>=0).all(axis=1)&(tex<size).all(axis=1)
            # Power per emitted ray relative to ground texel area; approximate density.
            energy=power[onfloor][valid]*(.26*.14/N**2)/(np.prod(extent)/size**2)
            np.add.at(flux,(tex[valid,1],tex[valid,0]),energy)
            deposits+=int(valid.sum())
            if not isglass.any():break
            origins=origins[isglass];direction=direction[isglass];power=power[isglass]
            hit=hit[isglass];distance=distance[isglass]
            inside=self.field(origins)<0
            power*=np.exp(-np.asarray(self.absorption)*distance[:,None]*inside[:,None])
            normal=self.normal(hit)
            enter=(direction*normal).sum(axis=1)<0
            nn=np.where(enter[:,None],normal,-normal)
            eta=np.where(enter,1/1.5,1.5)
            cosine=-(direction*nn).sum(axis=1)
            discriminant=1-eta*eta*(1-cosine*cosine)
            tir=discriminant<0
            refracted=eta[:,None]*direction+(eta*cosine-np.sqrt(np.maximum(discriminant,0)))[:,None]*nn
            reflected=direction+2*cosine[:,None]*nn
            direction=np.where(tir[:,None],reflected,refracted)
            fresnel=.04+.96*(1-cosine)**5
            power*=np.where(tir,1,1-fresnel)[:,None]
            origins=hit+direction*.000025
            touched=np.ones(len(origins),bool)
        # Store fixed scale, not frame-dependent normalization, so energy comparisons survive.
        pixels=np.uint8(np.clip(flux/5,0,1)*255)
        Image.fromarray(pixels).filter(ImageFilter.GaussianBlur(1.3)).save(output/f'glass-caustics-{variant}.png')
        (output/f'glass-study-{variant}.json').write_text(json.dumps(dict(radius=self.radius,height=self.height,wall=self.wall,absorption_per_m=self.absorption,light_direction=self.light_direction,caustic_extent_m=extent.tolist(),photon_deposits=deposits,emitted_rays=N*N,backend='CPU light paths + WebGL camera rays',limitations='Directional emitter, filtered photon density, environment reflection approximation; not production Metal'),indent=2))
        assert deposits>100
        print('Glass light-path deposits:',deposits)

SHAPES = {
    'classic': dict(radius=.0302,height=.2265,body_end=.113,shoulder_end=.165,neck_base=.017,finish_height=.018,label_height=.079),
    'returnable': dict(radius=.0305,height=.238,body_end=.125,shoulder_end=.172,neck_base=.016,finish_height=.018,label_height=.103),
    'giraf': dict(radius=.0302,height=.2265,body_end=.105,shoulder_end=.148,neck_base=.018,finish_height=.0126,label_height=.088),
}
COLOURS = {'brown':(18.,75.,210.),'green':(850.,180.,1100.),'clear':(.5,.2,.1)}

def export_all(output):
    for name,shape in SHAPES.items():
        for colour,absorption in COLOURS.items():
            GlassStudy(**shape,absorption=absorption).export(output,name+'-'+colour)
    (Path(output)/'glass-shapes.json').write_text(json.dumps(SHAPES,indent=2))

if __name__=='__main__':
    export_all('build/scenes/rain_cave')
