"""Parameterized liquid contents for the local bottle study.

Static axisymmetric meniscus approximation, not a fluid dynamics solver.
Colour is linear RGB transmittance through 10 mm; lengths are metres.
Viscosity is retained for future settling/motion and does not alter equilibrium.
"""
from typing import Annotated
from waxworks.models.exhibition import Dependency, Exhibit
from dataclasses import dataclass
import math
from waxworks.mesh_preview.container_mesh import lathe

@Exhibit(gallery=False)
@dataclass(frozen=True)
class LiquidMaterial:
    transmittance_rgb: tuple[float,float,float] = (.80,.95,.98)
    ior: float = 1.333
    viscosity_pa_s: float = .001
    surface_tension_n_m: float = .072
    density_kg_m3: float = 1000.
    contact_angle_deg: float = 35.

    def __post_init__(self):
        if len(self.transmittance_rgb)!=3 or any(not math.isfinite(v) or not 0<v<=1 for v in self.transmittance_rgb):
            raise ValueError('Transmittance must have three values in (0,1]')
        for name,lo,hi in [('ior',1,2.5),('viscosity_pa_s',.000001,100),('surface_tension_n_m',0,.2),('density_kg_m3',100,20000),('contact_angle_deg',15,165)]:
            value=getattr(self,name)
            if not math.isfinite(value) or not lo<=value<=hi: raise ValueError(name+' out of range')

    @property
    def absorption_per_m(self):
        return tuple(-math.log(v)/.01 for v in self.transmittance_rgb)

@Exhibit(gallery=False)
@dataclass(frozen=True)
class LiquidFill:
    material: Annotated[LiquidMaterial, Dependency("Optical and physical properties")] = LiquidMaterial()
    height_fraction: float = .65

    def __post_init__(self):
        if not math.isfinite(self.height_fraction) or not 0<=self.height_fraction<=1:
            raise ValueError('Fill height fraction must be in [0,1]')

    def parameters(self,bottle):
        bottom=max(bottle.wall_m*2,bottle.height_m*.012)
        z=bottom+self.height_fraction*(bottle.height_m-bottom)
        length=max(.0001,math.sqrt(self.material.surface_tension_n_m/(self.material.density_kg_m3*9.81)))
        amplitude=max(-2*length,min(2*length,length/math.tan(math.radians(self.material.contact_angle_deg))))
        amplitude=max(bottom-z,min(bottle.height_m-z,amplitude))
        radius=bottle.radial_profile.evaluate(min(1,(z+amplitude)/bottle.height_m))[0]*bottle.diameter_m/2-bottle.wall_m
        return {'enabled':self.height_fraction>0,'height_m':z,'bottom_m':bottom,'radius_m':radius,'meniscus_m':amplitude,'capillary_length_m':length,'ior':self.material.ior,'absorption_per_m':self.material.absorption_per_m,'viscosity_pa_s':self.material.viscosity_pa_s}

    def mesh(self,bottle,segments):
        if self.height_fraction==0:return []
        p=self.parameters(bottle);z=p['height_m'];R=p['radius_m'];A=p['meniscus_m'];L=p['capillary_length_m'];base=math.exp(-R/L)
        sides=4 if segments<=12 else 8
        rings=8 if segments<=12 else 16
        profile=[(0,p['bottom_m'])]
        for i in range(sides+1):
            h=p['bottom_m']+(z+A-p['bottom_m'])*i/sides
            r=bottle.radial_profile.evaluate(h/bottle.height_m)[0]*bottle.diameter_m/2-bottle.wall_m
            profile.append((r,h))
        for i in range(1,rings+1):
            r=R*(1-i/rings)
            profile.append((r,z+A*(math.exp((r-R)/L)-base)/(1-base)))
        return [lathe('liquid_volume','liquid',profile,segments)]
