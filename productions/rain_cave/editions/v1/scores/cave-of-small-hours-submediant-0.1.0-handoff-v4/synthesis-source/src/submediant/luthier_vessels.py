"""Study-local vessel definitions and finite passive responses.

Geometry predicts an approximate air resonance, not shell modes or wind onset.
Structural modes, losses, coupling and radiation levels are explicit priors.
This is a Luthier experiment, not a second equipment or instrument hierarchy.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import math

import numpy as np
from pyiv import Config
from scipy.signal import lfilter

from .component_model import RATE, identifier, integer, number, require


@dataclass(frozen=True)
class VesselMode:
    frequency_hz: float
    amplitude_t60_s: float
    gain: float

    def __post_init__(self):
        number(self.frequency_hz, 30, 10000, 'mode frequency')
        number(self.amplitude_t60_s, .02, 2, 'amplitude T60')
        number(self.gain, -2, 2, 'dimensionless modal gain')

    def coefficients(self):
        theta = 2*math.pi*self.frequency_hz/RATE
        radius = 10**(-3/(RATE*self.amplitude_t60_s))
        # h[n] = gain * radius**n * sin(theta*n), n >= 0.
        return ([0., self.gain*radius*math.sin(theta)],
                [1., -2*radius*math.cos(theta), radius*radius])


class AirResonance(ABC):
    @property
    @abstractmethod
    def frequency_hz(self): ...

    def mode(self):
        return VesselMode(self.frequency_hz, self.amplitude_t60_s, 1.)


@dataclass(frozen=True)
class HelmholtzCavity(AirResonance):
    air_volume_m3: float
    neck_radius_m: float
    neck_length_m: float
    end_correction_m: float
    amplitude_t60_s: float
    sound_speed_m_s: float = 343.

    def __post_init__(self):
        number(self.air_volume_m3, .00002, .005, 'air volume')
        number(self.neck_radius_m, .002, .02, 'equivalent circular opening radius')
        number(self.neck_length_m, .0001, .15, 'neck length excluding correction')
        number(self.end_correction_m, .001, .06, 'effective end correction')
        number(self.sound_speed_m_s, 300, 370, 'sound speed')
        self.mode()

    @property
    def frequency_hz(self):
        area = math.pi*self.neck_radius_m**2
        return self.sound_speed_m_s/(2*math.pi)*math.sqrt(
            area/(self.air_volume_m3*(self.neck_length_m+self.end_correction_m)))


@dataclass(frozen=True)
class OpenAirColumn(AirResonance):
    depth_m: float
    mouth_radius_m: float
    end_correction_radius_factor: float
    amplitude_t60_s: float
    sound_speed_m_s: float = 343.

    def __post_init__(self):
        number(self.depth_m, .03, .4, 'effective internal air depth')
        number(self.mouth_radius_m, .01, .1, 'mouth radius')
        number(self.end_correction_radius_factor, .1, 1, 'open-end correction factor')
        number(self.sound_speed_m_s, 300, 370, 'sound speed')
        self.mode()

    @property
    def frequency_hz(self):
        return self.sound_speed_m_s/(4*(self.depth_m+
            self.end_correction_radius_factor*self.mouth_radius_m))


@dataclass(frozen=True)
class StudyVessel(ABC):
    id: str
    label: str
    material: str
    height_m: float
    outer_diameter_m: float
    nominal_capacity_ml: float | None
    cavity: AirResonance
    structure: tuple[VesselMode, ...]
    evidence_url: str
    published_dimensions: str
    assumptions: str
    pan: float

    def __post_init__(self):
        identifier(self.id)
        number(self.height_m, .05, .5, 'external height')
        number(self.outer_diameter_m, .03, .2, 'external diameter')
        if self.nominal_capacity_ml is not None:
            number(self.nominal_capacity_ml, 50, 2000, 'nominal capacity')
        number(self.pan, -1, 1, 'pan')
        require(isinstance(self.cavity, AirResonance), 'Typed air response required')
        require(isinstance(self.structure, tuple) and 1<=len(self.structure)<=8 and
                all(isinstance(m, VesselMode) for m in self.structure), 'Bounded modal prior required')
        require(self.evidence_url.startswith('https://') and bool(self.assumptions), 'Evidence and limitations required')

    @property
    @abstractmethod
    def family(self): ...


@dataclass(frozen=True)
class GlassBottle(StudyVessel):
    family = 'necked-glass-vessel'

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.cavity, HelmholtzCavity) and self.material=='glass',
                'Glass bottle requires necked cavity')


@dataclass(frozen=True)
class BeverageCan(StudyVessel):
    family = 'small-aperture-aluminum-vessel'

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.cavity, HelmholtzCavity) and self.material=='aluminum',
                'Beverage can requires small-aperture cavity')


@dataclass(frozen=True)
class OpenTin(StudyVessel):
    family = 'open-topped-tinplate-vessel'

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.cavity, OpenAirColumn) and self.material=='tinplate steel',
                'Food tin requires its own open air-column approximation')


def vessel_catalog():
    """Supplier-sized examples; no measured acoustic profile is implied."""
    def modes(rows): return tuple(VesselMode(*row) for row in rows)
    common = ('Uncapped and upright on a lossy support. All structural frequencies, '
              'T60, coupling and radiation gains are authored, not measured or '
              'predicted from external dimensions. No water/glass mass coupling.')
    return (
        GlassBottle('longneck-330', '330 mL longneck glass bottle', 'glass', .225, .058, 330,
            HelmholtzCavity(.000346, .0085, .050, .01275, .55),
            modes(((3100,.48,.65),(4350,.32,.3),(5600,.2,.18))),
            'https://berlinpackagingapac.com/product/330ml-beer-bottle-bpd-874-2/',
            'BPD-874: nominal330mL, brim346mL, height225mm, diameter58mm, mass205g.',
            common+' Air volume approximated by brimful capacity; bore and effective neck authored.', -.7),
        GlassBottle('swingtop-500', '500 mL broad swing-top glass bottle', 'glass', .236, .080, 500,
            HelmholtzCavity(.000520, .010, .030, .015, .65),
            modes(((2050,.60,.6),(3120,.4,.3),(4700,.25,.14))),
            'https://www.berlinpackaging.com/content/files/Beer-Brocuhure_Digital.pdf',
            'Product412235: nominal500mL, height236mm, diameter80mm, mass415g.',
            common+' Closure removed; assumed empty air volume520mL, bore and neck authored.', -.25),
        GlassBottle('bordeaux-750', '750 mL Bordeaux glass bottle', 'glass', .300, .076, 750,
            HelmholtzCavity(.000770, .00925, .055, .013875, .75),
            modes(((2350,.65,.6),(3550,.42,.27),(5100,.25,.14))),
            'https://berlinpackagingapac.com/product/750ml-bordeaux-bottle-bp2752/',
            'BP2752: nominal750mL, brim770mL, height300mm, diameter76mm, mass520g.',
            common+' Empty air volume approximated by brimful capacity; bore and neck authored.', .25),
        BeverageCan('slim-250', '250 mL slim aluminum drink can', 'aluminum', .134, .0534, 250,
            HelmholtzCavity(.000270, .008, .0002, .014, .20),
            modes(((820,.13,.6),(1460,.09,.38),(2640,.055,.21))),
            'https://help.nomoq.com/hubfs/Product%20Specifications/04_5_1_53_250_1_01_en.pdf?hsLang=en',
            'Ardagh250mL slim: height134mm; outside body diameter53.4mm maximum, used as envelope.',
            common+' Pull-tab open; assumed air270mL; equal-area circular aperture and corrections authored.', .65),
        BeverageCan('standard-330', '330 mL standard aluminum drink can', 'aluminum', .1152, .066, 330,
            HelmholtzCavity(.000350, .008, .0002, .014, .23),
            modes(((620,.17,.6),(1120,.11,.4),(2080,.07,.23))),
            'https://a-glass.co/products/aluminum/beverage-cans/330-ml-standard-beverage-can-ag-16-m700-0330-66',
            'AG-16-M700-0330-66: nominal330mL, nominal height115.2mm, diameter66mm.',
            common+' Pull-tab open; assumed air350mL; equal-area circular aperture and corrections authored.', .05),
        OpenTin('food-tin-73', 'Open 73 x 110 mm food tin', 'tinplate steel', .110, .073, None,
            OpenAirColumn(.105, .035, .6, .16),
            modes(((460,.22,.65),(970,.13,.36),(1830,.08,.2))),
            'https://www.siddiqsonstinplate.com/tinplate/packedfoodcans.php',
            '400g product format:70/73x110mm. Food mass is not an internal volume measurement.',
            common+' Lid removed; assumed internal air depth105mm, mouth radius35mm. '
            'Quarter-wave proxy for a squat open vessel; uncertain, not a Helmholtz neck.', -.45),
    )


@dataclass(frozen=True)
class VesselStudyOptions:
    max_frames: int = 60*RATE
    tail_t60_multiple: float = 2.

    def __post_init__(self):
        integer(self.max_frames, RATE, 120*RATE, 'study frame budget')
        number(self.tail_t60_multiple, 2, 3, 'finite tail in amplitude T60 units')


class VesselStudyRenderer:
    implementation_id = 'submediant.luthier-vessel-passive-prior-v1'

    def __init__(self, options: VesselStudyOptions):
        self.options = options

    def contact_response(self, body, pulse, seed):
        """Default wall/rim contact; experimental interactions may override it."""
        return self.response(body.structure, pulse)

    def response(self, modes, drive):
        require(isinstance(modes, tuple) and 1<=len(modes)<=8 and
                all(isinstance(m, VesselMode) for m in modes), 'Bounded typed modes required')
        drive = np.asarray(drive, dtype=np.float64)
        require(drive.ndim==1 and 0<len(drive)<=self.options.max_frames and
                np.isfinite(drive).all(), 'Bounded finite mono drive required')
        tail = round(max(m.amplitude_t60_s for m in modes)*self.options.tail_t60_multiple*RATE)
        require(len(drive)+tail<=self.options.max_frames, 'Response and tail exceed study budget')
        source = np.pad(drive, (0,tail))
        result = np.zeros_like(source)
        for mode in modes:
            b,a = mode.coefficients()
            result += lfilter(b,a,source)
        require(np.isfinite(result).all(), 'Nonfinite vessel response')
        return result


class VesselStudyConfig(Config):
    def get_options(self): return VesselStudyOptions()
    def get_renderer_class(self): return VesselStudyRenderer

    def configure(self):
        super().configure()
        self.register_instance(VesselStudyOptions, self.get_options())
        self.register(VesselStudyRenderer, self.get_renderer_class(), singleton=True)
