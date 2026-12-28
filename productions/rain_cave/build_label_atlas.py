"""Original label assets packed for one hardware sampler; no external imagery."""
from pathlib import Path
import re
root=Path(__file__).parent
files=['subtidal-amber-ale.svg','tidemark-pilsner.svg','lantern-lager.svg','tins/towpath.svg','tins/lowbank.svg','tins/nightshift.svg','tins/shallows.svg']
def build(out):
 parts=['<svg xmlns="http://www.w3.org/2000/svg" width="3584" height="768" viewBox="0 0 3584 768">']
 for i,name in enumerate(files):
  s=(root/name).read_text();head=s[:s.index('>')+1];body=s[s.index('>')+1:s.rindex('</svg>')]
  vb=re.search(r'viewBox="([^"]+)"',head).group(1)
  for id in re.findall(r'id="([^"]+)"',body):body=body.replace(f'id="{id}"',f'id="l{i}_{id}"').replace(f'#{id}',f'#l{i}_{id}')
  parts.append(f'<svg x="{i*512}" width="512" height="768" viewBox="{vb}" preserveAspectRatio="none">{body}</svg>')
 parts.append('</svg>');(out/'label-atlas.svg').write_text(''.join(parts))
if __name__=='__main__':build(root)
