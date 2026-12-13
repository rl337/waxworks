"""Experimental can contact and modal hypotheses; no measured aluminum fit."""
from dataclasses import dataclass, replace
import numpy as np
from scipy import signal

from .component_model import RATE, number, integer, require
from .luthier_vessels import BeverageCan, VesselMode, VesselStudyRenderer, VesselStudyConfig, VesselStudyOptions


@dataclass(frozen=True)
class CanContactOptions:
    enabled: bool = False
    pulse_duration_scale: float = .2
    burst_gain: float = .055
    burst_t60_s: float = .004
    burst_highpass_hz: float = 1600.
    burst_lowpass_hz: float = 8500.

    def __post_init__(self):
        require(type(self.enabled) is bool, 'Explicit contact arm required')
        number(self.pulse_duration_scale,.1,1,'pulse duration scale')
        number(self.burst_gain,0,.2,'unit-area burst gain')
        number(self.burst_t60_s,.001,.01,'burst amplitude T60')
        number(self.burst_highpass_hz,500,4000,'burst highpass')
        number(self.burst_lowpass_hz,5000,9500,'burst lowpass')


def shell_candidate(body, rows):
    require(isinstance(body,BeverageCan), 'This arm changes aluminum beverage cans only')
    return replace(body,structure=tuple(VesselMode(*row) for row in rows),
        assumptions=body.assumptions+' Experimental eight-mode inharmonic bank with a split pair; '
        'authored response hypothesis, not computed shell modes or a measured aluminum fit.')


def shell_candidates():
    """Explicit prospective priors, not coefficients extracted from literature."""
    return {
        'standard-330': ((620,.075,.08),(1244,.24,.38),(1280,.20,.22),
            (2108,.13,.27),(2963,.09,.20),(4217,.06,.15),(5971,.04,.10),(7800,.025,.06)),
        'slim-250': ((820,.065,.08),(1587,.21,.38),(1623,.18,.22),
            (2539,.11,.27),(3471,.075,.20),(4733,.05,.15),(6389,.035,.10),(8371,.022,.06)),
    }


@dataclass(frozen=True)
class CanStructuralVariation:
    upper_weight_power: float = 0.
    body_decay_scale: float = 1.

    def __post_init__(self):
        number(self.upper_weight_power,0,.75,'upper-mode weighting exponent')
        number(self.body_decay_scale,1,2,'selected body decay scale')

    def apply(self, body):
        require(isinstance(body,BeverageCan) and len(body.structure)==8,
                'This study varies an existing eight-mode can response')
        modes=[]
        for index,mode in enumerate(body.structure):
            # Lower modes stay fixed. This is an upper-mode boost, not a
            # redistribution with hidden compensation or per-mode normalization.
            gain=mode.gain*max(1.,mode.frequency_hz/1800.)**self.upper_weight_power
            decay=mode.amplitude_t60_s*(self.body_decay_scale if index in (1,2,3,4) else 1.)
            modes.append(replace(mode,gain=gain,amplitude_t60_s=decay))
        return replace(body,structure=tuple(modes),assumptions=body.assumptions+
            ' Structural refinement keeps frequencies fixed; upper-mode weights '
            'and selected body-mode losses remain authored hypotheses.')


class CanContactRenderer(VesselStudyRenderer):
    implementation_id = 'submediant.luthier-can-contact-hypothesis-v1'

    def __init__(self, options: VesselStudyOptions, contact_options: CanContactOptions):
        super().__init__(options)
        self.contact_options = contact_options

    def contact_parts(self, body, pulse, seed):
        require(isinstance(pulse,np.ndarray) and pulse.ndim==1 and 4<=len(pulse)<=24 and
                np.isfinite(pulse).all(), 'Expected bounded finite contact pulse')
        integer(seed,0,2**32-1,'contact seed')
        o = self.contact_options
        if not o.enabled or not isinstance(body,BeverageCan):
            ring = self.response(body.structure,pulse)
            return ring, np.zeros_like(ring)
        count = max(3,round(len(pulse)*o.pulse_duration_scale))
        # A compact half-sine sampled at cell centres; total discrete area remains1.
        compact = np.sin(np.pi*(np.arange(count)+.5)/count)
        compact /= compact.sum()
        length = round(2*o.burst_t60_s*RATE)
        force = np.zeros(length); force[:count] = compact
        generator = np.random.Generator(np.random.PCG64(seed))
        burst = signal.sosfilt(signal.butter(2,[o.burst_highpass_hz,o.burst_lowpass_hz],
                              btype='bandpass',fs=RATE,output='sos'),generator.standard_normal(length))
        age = np.arange(length)/RATE
        burst *= np.exp(-np.log(1000)*age/o.burst_t60_s)
        burst[:3] *= np.linspace(0,1,3)
        burst[-12:] *= np.linspace(1,0,12)
        burst *= o.burst_gain/max(np.sum(abs(burst)),1e-30)
        # Both components excite the body. No unfiltered bright click is added.
        return self.response(body.structure,force), self.response(body.structure,burst)

    def contact_response(self, body, pulse, seed):
        if not self.contact_options.enabled or not isinstance(body,BeverageCan):
            return super().contact_response(body,pulse,seed)
        force,burst = self.contact_parts(body,pulse,seed)
        return force+burst


class CanContactConfig(VesselStudyConfig):
    def get_contact_options(self): return CanContactOptions()
    def get_renderer_class(self): return CanContactRenderer

    def configure(self):
        super().configure()
        self.register_instance(CanContactOptions,self.get_contact_options())
