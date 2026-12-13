"""Art-directed exposure study, not calibrated deterioration or structural prediction."""
from dataclasses import dataclass, asdict
from pathlib import Path
import math, random, json

@dataclass(frozen=True)
class Exposure:
    months: float
    sunlight: float = .8
    wet_cycles: float = .8
    shelter: float = 0.
    coating_integrity: float = 0.
    current_wetness: float = 0.
    seed: int = 1997
    def __post_init__(self):
        if not math.isfinite(self.months) or self.months<0:raise ValueError('months must be nonnegative and finite')
        for k in ['sunlight','wet_cycles','shelter','coating_integrity','current_wetness']:
            if not 0<=getattr(self,k)<=1:raise ValueError(k+' must be in [0,1]')

class Timber:
    def response(self,e):
        dose=e.months*(1-e.shelter)*(1-.8*e.coating_integrity)
        return dict(fade=1-math.exp(-dose*e.sunlight/24),checks=1-math.exp(-dose*e.wet_cycles/90),rust=0.)

class BareSteel:
    def response(self,e):
        dose=e.months*e.wet_cycles*(1-e.shelter)*(1-e.coating_integrity)
        return dict(fade=0.,checks=0.,rust=1-math.exp(-dose/36))

class GalvanizedSteel:
    def response(self,e):
        dose=e.months*e.wet_cycles*(1-e.shelter)
        return dict(fade=1-math.exp(-dose/18),checks=0.,rust=(1-e.coating_integrity)*(1-math.exp(-dose/100)))

class AgingStudy:
    def __init__(self, material):self.material=material
    def render(self,e):
        r=self.material.response(e);rng=random.Random(e.seed)
        if isinstance(self.material,Timber):
            f=r['fade'];colour=tuple(int(a*(1-f)+b*f) for a,b in zip((157,119,76),(123,125,116)))
        else:
            f=r['fade'];colour=tuple(int(a*(1-f)+b*f) for a,b in zip((138,148,154),(111,119,121)))
        colour=tuple(int(c*(1-.25*e.current_wetness)) for c in colour)
        svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="280" height="140" viewBox="0 0 280 140"><rect width="280" height="140" fill="rgb{colour}"/>']
        for i in range(100):
            x,y=rng.random()*280,rng.random()*140
            if isinstance(self.material,Timber):
                svg.append(f'<path d="M{x:.2f} {y:.2f} q25 -3 55 1" stroke="#423e32" opacity="{.08+r["checks"]*.23:.3f}" fill="none" stroke-width="{.3+r["checks"]:.2f}"/>')
            else:
                radius=2+rng.random()*14
                svg.append(f'<ellipse cx="{x}" cy="{y}" rx="{radius}" ry="{radius*.6}" fill="#87451f" opacity="{r["rust"]*.65}"/>')
        svg.append('</svg>');return ''.join(svg),r

def build():
    out=Path('build/scenes/rain_cave/aging');out.mkdir(parents=True,exist_ok=True)
    html=['<meta charset="utf-8"><title>Exposure study</title><style>body{background:#20272a;color:#eee;font:16px system-ui;margin:30px}table{border-spacing:12px}img{width:240px}a{color:#edbe81}</style><a href="../">Scene preview</a><h1>Exposure study · first response curves</h1><p><a href="components/">Open modeled component renders</a></p><p>Art-directed material swatches, not final rendered textures or measured aging predictions. Same seed and lighting-free swatch layout. No automatic missing parts or structural collapse.</p><table><tr><th>Component / exposure</th>']
    ages=[0,6,24,120,240];html += [f'<th>{m} months</th>' for m in ages];html+=['</tr>'];records=[]
    for name,material in [('timber',Timber()),('bare-steel',BareSteel()),('galvanized',GalvanizedSteel())]:
        for shelter in [0.,.8]:
            html.append(f'<tr><th>{name}<br>{"sheltered" if shelter else "exposed"}</th>')
            for months in ages:
                e=Exposure(months,shelter=shelter,coating_integrity=.85 if name=='galvanized' else 0)
                svg,response=AgingStudy(material).render(e);filename=f'{name}-{shelter}-{months}.svg';(out/filename).write_text(svg)
                html.append(f'<td><img src="{filename}" alt="{name}, {months} months"><br>{json.dumps({k:round(v,2) for k,v in response.items()})}</td>')
                records.append(dict(material=name,exposure=asdict(e),response=response))
            html.append('</tr>')
    html.append('</table><p>Months × sunlight × wet/dry cycling × local shelter × coating condition. Current wetness is independent. Decay, loss of sections, loosened joints and missing boards need separate controls and reference review.</p>')
    (out/'index.html').write_text(''.join(html));(out/'responses.json').write_text(json.dumps(records,indent=2))
    for material in [Timber(),BareSteel(),GalvanizedSteel()]:
        a=material.response(Exposure(120));b=material.response(Exposure(120,shelter=.8));assert all(a[k]>=b[k] for k in a)
        assert material.response(Exposure(120))==material.response(Exposure(120,current_wetness=1))
    print('30 swatches generated; shelter and wetness-independence checks passed')
if __name__=='__main__':build()
