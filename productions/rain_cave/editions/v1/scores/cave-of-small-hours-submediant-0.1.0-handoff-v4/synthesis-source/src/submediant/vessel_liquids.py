"""Typed liquid/load snapshots and a bounded bottle-study matrix.

Only displaced-air resonance is resolved here. Liquid parameters do not silently
change wall modes, decay, sloshing, bubbles, or wind feedback.
"""
from dataclasses import dataclass, replace

from pyiv import Config

from .component_model import identifier, number, integer, require, record
from .luthier_vessels import GlassBottle, HelmholtzCavity, VesselStudyConfig

PROPERTY_NAMES = ('density_kg_m3','dynamic_viscosity_pa_s','surface_tension_n_m','temperature_c')
WATER_SOURCE = 'https://assets.cambridge.org/97813165/13095/excerpt/9781316513095_excerpt.pdf'
MIXTURE_SOURCE = 'https://ilasseurope.org/ICLASS/iclass2012_Heidelberg/Contributions/Paper-pdfs/Contribution1140_b.pdf'
GLYCEROL_SOURCE = 'https://hpvchemicals.oecd.org/ui/handler.axd?id=4b0a2d87-3183-40d4-84f5-0e118c647b19'


@dataclass(frozen=True)
class LiquidEvidence:
    properties: tuple[str,...]
    origin: str
    source_url: str | None
    locator: str
    qualification: str

    def __post_init__(self):
        require(isinstance(self.properties,(tuple,list)), 'Expected property inventory')
        object.__setattr__(self,'properties',tuple(self.properties))
        require(bool(self.properties) and len(set(self.properties))==len(self.properties) and
                set(self.properties)<=set(PROPERTY_NAMES), 'Invalid evidence property inventory')
        require(self.origin in ('reported','supplier-reported','authored-control'), 'Unknown evidence origin')
        require((self.source_url is None and self.origin=='authored-control') or
                (isinstance(self.source_url,str) and self.source_url.startswith('https://')),
                'Reference evidence needs a source URL')
        require(isinstance(self.locator,str) and bool(self.locator) and
                isinstance(self.qualification,str) and bool(self.qualification), 'Describe evidence and limitations')


@dataclass(frozen=True)
class LiquidProperties:
    id: str
    label: str
    kind: str
    density_kg_m3: float
    dynamic_viscosity_pa_s: float
    surface_tension_n_m: float
    temperature_c: float
    composition: str
    evidence: tuple[LiquidEvidence,...]
    rheology: str = 'newtonian-assumption'

    def __post_init__(self):
        identifier(self.id)
        require(self.kind in ('reported-reference','hypothetical-control','authored'), 'Unknown liquid kind')
        require(isinstance(self.label,str) and bool(self.label) and
                isinstance(self.composition,str) and bool(self.composition), 'Describe liquid and composition basis')
        number(self.density_kg_m3,100,2500,'liquid density kg/m3')
        number(self.dynamic_viscosity_pa_s,1e-5,100,'dynamic viscosity Pa s')
        number(self.surface_tension_n_m,.001,.5,'liquid-air surface tension N/m')
        number(self.temperature_c,-20,100,'property temperature C')
        require(self.rheology=='newtonian-assumption','Unsupported rheology; no shear-dependent law implemented')
        require(isinstance(self.evidence,(tuple,list)) and bool(self.evidence) and
                all(isinstance(e,LiquidEvidence) for e in self.evidence),'Typed evidence required')
        object.__setattr__(self,'evidence',tuple(self.evidence))
        covered=[name for evidence in self.evidence for name in evidence.properties]
        require(len(covered)==len(PROPERTY_NAMES) and set(covered)==set(PROPERTY_NAMES),
                'Each property needs exactly one provenance record')
        if self.kind=='reported-reference':
            require(all(e.origin!='authored-control' for e in self.evidence),'A reference cannot contain synthetic controls')

    @property
    def kinematic_viscosity_m2_s(self):
        return self.dynamic_viscosity_pa_s/self.density_kg_m3


def parse_liquid(raw):
    require(isinstance(raw,dict),'Expected liquid record')
    record(raw,tuple(LiquidProperties.__dataclass_fields__))
    require(isinstance(raw['evidence'],(list,tuple)), 'Expected evidence records')
    evidence=[]
    for item in raw['evidence']:
        require(isinstance(item,dict),'Expected evidence record')
        record(item,tuple(LiquidEvidence.__dataclass_fields__))
        evidence.append(LiquidEvidence(**item))
    return LiquidProperties(**{**raw,'evidence':tuple(evidence)})


@dataclass(frozen=True)
class LiquidFill:
    liquid: LiquidProperties | None
    volume_m3: float

    def __post_init__(self):
        number(self.volume_m3,0,.01,'liquid volume m3')
        require(self.liquid is None or isinstance(self.liquid,LiquidProperties),'Expected typed liquid or empty load')
        if self.volume_m3==0:
            object.__setattr__(self,'volume_m3',0.)
            object.__setattr__(self,'liquid',None)
        else:
            require(isinstance(self.liquid,LiquidProperties),'Positive fill needs typed liquid properties')

    @property
    def mass_kg(self):
        return 0. if self.liquid is None else self.volume_m3*self.liquid.density_kg_m3


@dataclass(frozen=True)
class FilledGlassBottle:
    bottle: GlassBottle
    fill: LiquidFill

    def __post_init__(self):
        require(isinstance(self.bottle,GlassBottle) and isinstance(self.fill,LiquidFill),
                'Compose a glass bottle with a typed liquid load')
        require(self.bottle.nominal_capacity_ml is not None,'Nominal capacity required')
        require(self.fill.volume_m3<=self.bottle.nominal_capacity_ml*1e-6+1e-15,
                'Liquid exceeds nominal bottle capacity')

    @property
    def nominal_fill_fraction(self):
        return self.fill.volume_m3/(self.bottle.nominal_capacity_ml*1e-6)


@dataclass(frozen=True)
class FilledAirOptions:
    max_nominal_fill_fraction: float = .75
    minimum_air_volume_m3: float = .00002

    def __post_init__(self):
        number(self.max_nominal_fill_fraction,.01,.75,'maximum supported study fill fraction')
        number(self.minimum_air_volume_m3,.00001,.0001,'minimum modeled air volume')


class FilledAirResolver:
    implementation_id = 'submediant.vessel-liquid-displaced-air-v1'

    def __init__(self,options: FilledAirOptions):
        self.options=options

    def resolve(self,state: FilledGlassBottle) -> HelmholtzCavity:
        require(isinstance(state,FilledGlassBottle),'Expected filled glass bottle')
        require(state.nominal_fill_fraction<=self.options.max_nominal_fill_fraction+1e-12,
                'Fill exceeds supported study envelope; neck clearance is not established')
        if state.fill.volume_m3==0:return state.bottle.cavity
        volume=state.bottle.cavity.air_volume_m3-state.fill.volume_m3
        require(volume>=self.options.minimum_air_volume_m3,'Insufficient modeled air volume')
        return replace(state.bottle.cavity,air_volume_m3=volume)


def reference_liquids():
    def evidence(url,locator,qualification,properties=PROPERTY_NAMES,origin='reported'):
        return LiquidEvidence(properties,origin,url,locator,qualification)
    liquids=[LiquidProperties('water-20c','Water at20 C','reported-reference',998.2,.001002,.0728,20.,
        'Ordinary water; approximate atmospheric-pressure table values',
        (evidence(WATER_SOURCE,'Julien, Essentials of Hydraulics, Table1.3,20C row',
                  'Rounded reference properties, not measurements of a study specimen.'),))]
    for fraction,rho,mu,sigma in ((20,1047.9,.00176,.0707),(50,1126.,.006,.0686),(60,1153.8,.0108,.068)):
        liquids.append(LiquidProperties(f'glycerol-{fraction}wt-20c',f'Glycerol-water {fraction}% by mass',
            'reported-reference',rho,mu,sigma,20.,f'{fraction}% glycerol by mass; aqueous balance',
            (evidence(MIXTURE_SOURCE,'Planchette et al., ICLASS2012, Table1 left',
                'Reported experimental-mixture properties; source mentions dyed aqueous solutions. Not an exact formulation guarantee.'),)))
    liquids.append(LiquidProperties('glycerol-reference-20c','Glycerol reference at20 C','reported-reference',
        1260.,1.410,.0634,20.,'OECD reference material; stated purity95-99.5%, not a specified pure specimen',
        (evidence(GLYCEROL_SOURCE,'OECD SIDS glycerol, p5, Table1',
            'Approximate density from relative density1.26; compiled viscosity/tension values; source purity range retained.'),)))
    liquids.append(LiquidProperties('silicone-som10-20c','Silicone oil SOM10 at20 C','reported-reference',
        937.2,.00937,.0201,20.,'SOM10 silicone oil as described in the source; no assumed substitution of another product',
        (evidence(MIXTURE_SOURCE,'ICLASS2012, Table1 right, SOM10 row',
            'Reported oil properties at20C; liquid-air surface tension, not liquid-liquid interfacial tension.',
            ('density_kg_m3','surface_tension_n_m','temperature_c')),
         evidence(MIXTURE_SOURCE,'ICLASS2012, Table1 SOM10 asterisk footnote',
            'Viscosity attributed by the authors to supplier Carl Roth data sheet.',
            ('dynamic_viscosity_pa_s',),'supplier-reported'))))
    return tuple(liquids)


def viscosity_controls(viscosities):
    water=reference_liquids()[0]
    result=[]
    for index,mu in enumerate(viscosities):
        retained=LiquidEvidence(('density_kg_m3','surface_tension_n_m','temperature_c'),'authored-control',
            WATER_SOURCE,'Controlled sweep anchored to the water20C reference',
            'Held values are hypothetical test constraints, not evidence of a realizable formulation.')
        changed=LiquidEvidence(('dynamic_viscosity_pa_s',),'authored-control',None,'Registered viscosity-only sweep',
            'Authored dynamic viscosity, independent of density and surface tension; no real liquid identity.')
        result.append(replace(water,id=f'viscosity-control-{index+1}',label=f'Viscosity-only control: {mu:g} Pa s',
            kind='hypothetical-control',dynamic_viscosity_pa_s=mu,
            composition='Counterfactual Newtonian fluid; not water, glycerol or a physical mixture recipe',
            evidence=(retained,changed)))
    return tuple(result)


@dataclass(frozen=True)
class LiquidMatrixOptions:
    fill_fractions: tuple[float,...] = (.25,.5,.75)
    control_viscosities_pa_s: tuple[float,...] = (.001,.01,.1,1.,10.)
    max_conditions: int = 300

    def __post_init__(self):
        for field in ('fill_fractions','control_viscosities_pa_s'):
            require(isinstance(getattr(self,field),(list,tuple)),'Expected finite matrix axis')
            object.__setattr__(self,field,tuple(getattr(self,field)))
            require(0<len(getattr(self,field))<=8 and len(set(getattr(self,field)))==len(getattr(self,field)),
                    'Expected bounded unique matrix axis')
        for value in self.fill_fractions:number(value,.01,.75,'matrix fill fraction of nominal capacity')
        for value in self.control_viscosities_pa_s:number(value,1e-5,100,'matrix dynamic viscosity Pa s')
        integer(self.max_conditions,1,1000,'matrix condition budget')


@dataclass(frozen=True)
class LiquidMatrixCondition:
    id: str
    series: str
    state: FilledGlassBottle

    def __post_init__(self):
        identifier(self.id)
        require(self.series in ('empty','reference-liquid','viscosity-control'),'Unknown matrix series')
        require(isinstance(self.state,FilledGlassBottle),'Expected typed filled bottle condition')
        liquid=self.state.fill.liquid
        require((self.series=='empty' and liquid is None) or
                (self.series=='reference-liquid' and liquid is not None and liquid.kind=='reported-reference') or
                (self.series=='viscosity-control' and liquid is not None and liquid.kind=='hypothetical-control'),
                'Matrix series and liquid provenance disagree')


class LiquidMatrixBuilder:
    def __init__(self, options: LiquidMatrixOptions, resolver: FilledAirResolver):
        self.options,self.resolver=options,resolver

    def build(self,bottles,liquids):
        require(isinstance(bottles,(tuple,list)) and 1<=len(bottles)<=8 and
                all(isinstance(b,GlassBottle) for b in bottles),'Expected bounded glass bottle inventory')
        require(isinstance(liquids,(tuple,list)) and 1<=len(liquids)<=16 and
                all(isinstance(l,LiquidProperties) and l.kind=='reported-reference' for l in liquids),
                'Expected bounded reference-liquid inventory')
        require(len({b.id for b in bottles})==len(bottles) and
                len({l.id for l in liquids})==len(liquids),'Duplicate matrix definition IDs')
        controls=viscosity_controls(self.options.control_viscosities_pa_s)
        count=len(bottles)*(1+(len(liquids)+len(controls))*len(self.options.fill_fractions))
        require(count<=self.options.max_conditions,'Matrix exceeds registered condition budget')
        result=[]
        for bottle in bottles:
            result.append(LiquidMatrixCondition(bottle.id+'-empty','empty',FilledGlassBottle(bottle,LiquidFill(None,0))))
            for series,profiles in (('reference-liquid',liquids),('viscosity-control',controls)):
                for liquid in profiles:
                    for index,fraction in enumerate(self.options.fill_fractions):
                        state=FilledGlassBottle(bottle,LiquidFill(liquid,bottle.nominal_capacity_ml*1e-6*fraction))
                        self.resolver.resolve(state)
                        result.append(LiquidMatrixCondition(f'{bottle.id}-{liquid.id}-fill{index+1}',series,state))
        require(len({row.id for row in result})==len(result),'Matrix condition ID collision')
        return tuple(result)


class LiquidMatrixConfig(VesselStudyConfig):
    def get_filled_air_options(self):return FilledAirOptions()
    def get_matrix_options(self):return LiquidMatrixOptions()
    def get_resolver_class(self):return FilledAirResolver
    def get_builder_class(self):return LiquidMatrixBuilder

    def configure(self):
        super().configure()
        self.register_instance(FilledAirOptions,self.get_filled_air_options())
        self.register_instance(LiquidMatrixOptions,self.get_matrix_options())
        self.register(FilledAirResolver,self.get_resolver_class(),singleton=True)
        self.register(LiquidMatrixBuilder,self.get_builder_class(),singleton=True)
