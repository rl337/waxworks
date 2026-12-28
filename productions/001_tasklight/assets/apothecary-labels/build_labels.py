"""Build editable, self-contained vector label drafts from a user-supplied reference.

No reference photograph is embedded. Original concept and reference artwork by Richard Lee; CC BY 4.0.
SVG text remains editable and uses locally installed Georgia/Times fallbacks.
"""
from pathlib import Path
import html
import json
import shutil

ROOT = Path(__file__).resolve().parent
OUT = Path('build/scenes/001_tasklight/labels')
OUT.mkdir(parents=True, exist_ok=True)


def label(name, lines):
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="96mm" viewBox="0 0 600 720" role="img" aria-labelledby="title desc">
<title id="title">{name} — apothecary label</title>
<desc id="desc">Clean cream paper label with crisp double border and editable serif lettering. Original concept by Richard Lee. CC BY 4.0.</desc>
<rect width="600" height="720" rx="12" fill="#faf6e9"/>
<g id="double-border" fill="none" stroke="#202020">
<rect x="26" y="26" width="548" height="668" rx="8" stroke-width="4"/>
<rect x="37" y="37" width="526" height="646" rx="4" stroke-width="1.5"/>
</g><g id="lettering" fill="#202020" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-weight="bold">''']
    for text,y,size,width,weight in lines:
        attrs=f' textLength="{width}" lengthAdjust="spacingAndGlyphs"' if width else ''
        parts.append(f'<text x="300" y="{y}" font-size="{size}" font-weight="{weight}"{attrs}>{html.escape(text)}</text>')
    parts.append('''</g><g id="rules" fill="none" stroke="#202020" stroke-width="1.5"><path d="M66 360H534"/><path d="M66 603H534"/></g></svg>''')
    return '\n'.join(parts)

specs = {
'concern': [('Concern',218,126,470,700),('REMEDY for',275,37,220,700),('Observing Anything at All',332,40,480,700),('Relieves Perpetual Worry and',407,34,470,700),('Nervous Hand-Wringing.',453,36,440,700),('An Instant Cure for quper',500,35,440,700),('Ignoring Problems.',546,36,340,700),('Take As Soon as You Start Paying Attention.',645,23,450,400)],
'issues': [('Issues',218,126,400,700),('For Dealing',275,37,250,700),('a Life Full of Issues',332,40,470,700),('Addresses Family Drama, Job Stress,',406,31,490,700),('Personal Angst & Existential Dread.',448,31,490,700),("Don’t Suffer in Silence—",490,34,420,700),('JUST DRINK AND IGNORE!',536,34,470,700),('TAKE A SIP TO QUIETLY AVOID IT ALL',645,25,475,700)]}
for index,(name,lines) in enumerate(specs.items()):
    svg=label(name.title(),lines)
    (ROOT/f'{name}.svg').write_text(svg)
    shutil.copyfile(ROOT/f'{name}.svg',OUT/f'{name}.svg')
manifest={'status':'draft — wording review pending','creator':'Richard Lee','source':'Creator-supplied reference: original pencil sketch (1997), subsequently recreated in POV-Ray, Midjourney, and OpenAI image-to-image for lettering correction. Authorship confirmed by creator in conversation.','license':'CC-BY-4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','dimensions_mm':[80,96],'artwork':'Editable SVG text, solid cream stock, rectangular double borders and straight rules. No raster images, ageing, filters or external resources.','fonts':'Georgia bold/regular with Times New Roman and generic serif fallbacks; fonts not embedded.','transcription_notes':['Concern: “quper” retained pending creator correction.'],'modifications':'Reconstructed as clean standard printed labels; removed simulated paper ageing, distorted edges, curved rules and ink wear; normalized Life capitalization and heading hierarchy.'}
(ROOT/'provenance.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Apothecary label drafts</title><style>body{margin:40px;background:#252b2c;color:#eee;font:16px system-ui}main{display:flex;gap:40px;flex-wrap:wrap}img{width:360px;max-width:90vw}p{max-width:800px;line-height:1.5}a{color:#d9bc86}</style><h1>Apothecary label drafts</h1><p>Clean printed labels · 80 × 96 mm · Editable SVG lettering. Original concept: Richard Lee · CC BY 4.0. The uncertain word “quper” is retained for wording review.</p><main><section><h2>Concern</h2><a href="concern.svg"><img src="concern.svg" alt="Concern apothecary label"></a></section><section><h2>Issues</h2><a href="issues.svg"><img src="issues.svg" alt="Issues apothecary label"></a></section></main>''')
print(OUT/'index.html')
