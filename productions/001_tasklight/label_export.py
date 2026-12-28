"""Local label texture bake and GLB embedding; SVG remains the editable source."""
import json
import struct
from pathlib import Path
from PIL import Image
from surface_label import ISSUES
from waxworks.asset_pack.glb_export import encode_glb as base_encode

PNG=Path('build/scenes/001_tasklight/labels/issues.png')

def bake():
    import resvg_py
    PNG.parent.mkdir(parents=True,exist_ok=True)
    svg=ISSUES.artwork.path.read_text().replace('width="80mm" height="96mm"','width="600" height="720"')
    PNG.write_bytes(resvg_py.svg_to_bytes(svg_string=svg,width=1200,height=1440,dpi=96))

def pixels():
    im=Image.open(PNG).convert('RGB').resize((512,512))
    return {'size':512,'pixels':list(im.tobytes())}

def encode_glb(meshes,shaders,attribution,**kwargs):
    blob=base_encode(meshes,shaders,attribution,**kwargs)
    size=struct.unpack_from('<I',blob,12)[0]
    doc=json.loads(blob[20:20+size]);binary=bytearray(blob[28+size:])
    matches=[m for m in doc['meshes'] if 'issues_label' in m['name']]
    if not matches:return blob
    def view(data,target=None):
        binary.extend(b'\0'*(-len(binary)%4));idx=len(doc['bufferViews'])
        item={'buffer':0,'byteOffset':len(binary),'byteLength':len(data)}
        if target:item['target']=target
        doc['bufferViews'].append(item);binary.extend(data);return idx
    image_index=len(doc.setdefault('images',[]));doc['images'].append({'bufferView':view(PNG.read_bytes()),'mimeType':'image/png'})
    texture_index=len(doc.setdefault('textures',[]));doc['textures'].append({'source':image_index,'sampler':0})
    for mesh in matches:
        primitive=mesh['primitives'][0];accessor=doc['accessors'][primitive['attributes']['POSITION']];v=doc['bufferViews'][accessor['bufferView']]
        points=[struct.unpack_from('<fff',binary,v.get('byteOffset',0)+accessor.get('byteOffset',0)+i*12) for i in range(accessor['count'])]
        # Export coordinates are Y-up; recover source Z-up for surface mapping.
        uv=[ISSUES.uv((x,-z,y)) for x,y,z in points]
        idx=len(doc['accessors']);doc['accessors'].append({'bufferView':view(b''.join(struct.pack('<ff',*p) for p in uv),34962),'componentType':5126,'count':len(uv),'type':'VEC2'})
        primitive['attributes']['TEXCOORD_0']=idx
        mat=doc['materials'][primitive['material']];mat['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1];mat['pbrMetallicRoughness']['baseColorTexture']={'index':texture_index};mat['doubleSided']=True
    binary.extend(b'\0'*(-len(binary)%4));doc['buffers'][0]['byteLength']=len(binary)
    meta=json.dumps(doc,separators=(',',':')).encode();meta+=b' '*(-len(meta)%4)
    return struct.pack('<4sII',b'glTF',2,28+len(meta)+len(binary))+struct.pack('<I4s',len(meta),b'JSON')+meta+struct.pack('<I4s',len(binary),b'BIN\0')+binary
