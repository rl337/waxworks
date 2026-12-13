"""Deterministic original rain-cave blockout; metres, Z up. Not final collision/optics."""
import json, math, random
from pathlib import Path
from waxworks.mesh_preview.container_mesh import Mesh, lathe, obj_text, build_container
from waxworks.assets.container_catalog import container_shapes
rng=random.Random(1997)
out=Path('build/scenes/rain_cave');out.mkdir(parents=True,exist_ok=True)
meshes=[];objects=[]
def place(m,x,y,z,side=False,yaw=0):
    verts=[]
    for a,b,c in m.vertices:
        if side:a,b,c=c,b,-a
        verts.append((x+a*math.cos(yaw)-b*math.sin(yaw),y+a*math.sin(yaw)+b*math.cos(yaw),z+c))
    return Mesh(m.name,m.role,verts,m.triangles)
meshes.append(Mesh('ground','earth',[(-6,-16,0),(3.5,-16,0),(3.5,5,0),(-6,5,0)],[(0,1,2),(0,2,3)]))
# Open riverside shed: explicit greybox timber, partial sheet roof and shared seating.
def box(name,lo,hi,role='wood'):
 x,y,z=lo;X,Y,Z=hi
 v=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
 f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
 meshes.append(Mesh(name,role,v,f))
from scaffold_assembly import Scaffold,ScaffoldSpec
assembly,components=Scaffold(ScaffoldSpec()).build();meshes.extend(assembly)
(out/'scaffold-components.json').write_text(json.dumps(components,indent=2))
# Explicit connections and spreader feet; visual construction details, not engineering.
from waxworks.mesh_preview.container_mesh import tube
for x in [-2.1,2.1]:
 for j in range(4):
  y=-.4+j*3.5/3
  box(f'sole_{x}_{j}',(x-.18,y-.13,0),(x+.18,y+.13,.035))
  box(f'foot_{x}_{j}',(x-.085,y-.085,.035),(x+.085,y+.085,.047),'metal')
  for z in [1.35,2.7]:
   meshes.append(tube(f'coupler_{x}_{j}_{z}','metal',[(x,y,z-.045),(x,y,z+.045)],.037,closed=False))
   box(f'clamp_bolt_{x}_{j}_{z}',(x+.032,y-.012,z-.012),(x+.065,y+.012,z+.012),'metal')
for y in [.2,2.7]:
 for z in [1.35,2.7]:
  meshes.append(tube(f'wall_tie_{y}_{z}','metal',[(-2.38,y,z),(-2.1,y,z)],.018,closed=False))
  box(f'wall_plate_{y}_{z}',(-2.29,y-.08,z-.08),(-2.265,y+.08,z+.08),'metal')
# Surviving riverside building flank, with a broken loading opening.
box('wall_lower',(-2.52,-1,0),(-2.28,4,.65),'masonry')
box('wall_upper',(-2.52,-1,2.3),(-2.28,4,4.1),'masonry')
box('wall_left_pier',(-2.52,-1,.65),(-2.28,.3,2.3),'masonry')
box('wall_right_pier',(-2.52,1.8,.65),(-2.28,4,2.3),'masonry')
box('sill',(-2.6,.22,.60),(-2.15,1.88,.72),'stone')
box('flood_stain',(-2.275,-1,.36),(-2.27,4,.47),'silt')
# Thin still-water strip indicates the river margin; not simulated water.
box('river_margin',(3.5,-5,-.03),(6,4,-.015),'water')
# Reference-sized loose blocks; cores face the camera, solid side faces support vessels.
from support_props import ConcreteBlock,WoodenPlank,top_height
supports={}
def add_block(name,x,y,orientation='side',seed=1997):
 m=ConcreteBlock(seed=seed).mesh(name,(x,y,0),orientation);meshes.append(m);supports[name]=m;return m
for i,x in enumerate([-1.73,-.47]):add_block(f'bench_block_{i}',x,.97,'upright',1997+i)
plank=WoodenPlank().mesh('bench_plank',(-1.10,.97,.396875));meshes.append(plank);supports['bench_plank']=plank
for i,x in enumerate([.70,1.20,1.70]):add_block(f'tin_block_{i}',x,1.88,seed=2010+i)
for i,(x,y,orient) in enumerate([(.61,-.18,'upright'),(1.01,-.23,'side'),(1.51,-.14,'side'),(1.91,-.18,'upright')]):
 add_block(f'wind_block_{i}',x,y,orient,2020+i)
group_counts={'dinging_bottles':0,'percussion_tins':0,'droning_bottles':0}
placement_rng=random.Random(48200)
# Preserve sound identities/dimensions; art-directed transforms supersede score placement.
handoff=Path(__file__).parent/'handoff-v4'
scene=json.loads((handoff/'waxworks-scene.json').read_text())
roles={o['id']:o['role'] for o in json.loads((handoff/'composition.json').read_text())['objects']}
shapes={s.asset_id:s for s in container_shapes()}
for index,p in enumerate(scene['placements']):
 source=p['placement_id'];shape=shapes[p['asset_id']]
 assert p['rotation_deg']==[0,0,0], 'Rotation support required before importing a rotated handoff'
 # Rejection sampling inside plausible resting areas, independent of music pitch.
 group={'pitched-glass':'dinging_bottles','tin-percussion':'percussion_tins','wind-glass':'droning_bottles'}[roles[source]]
 ordinal=group_counts[group];group_counts[group]+=1
 if group=='dinging_bottles':support='bench_plank'
 elif group=='percussion_tins':
  support={'tin_back':'tin_block_0','tin_low':'tin_block_1','tin_tick':'tin_block_1','tin_answer':'tin_block_2'}[source]
 else:support=f'wind_block_{[0,1,1,1,2,2,2,3][ordinal]}'
 radius=p['parameters']['diameter_m']/2
 # Sample the whole usable platform, not rows or regular slots. Keep a full
 # footprint inset from its chamfer, with independent bounded collision rejection.
 vertices=supports[support].vertices
 margin=radius+.012
 xmin=min(v[0] for v in vertices)+margin;xmax=max(v[0] for v in vertices)-margin
 ymin=min(v[1] for v in vertices)+margin;ymax=max(v[1] for v in vertices)-margin
 for attempt in range(4000):
  x=placement_rng.uniform(xmin,xmax);y=placement_rng.uniform(ymin,ymax)
  previous=[o for o in objects if o['support_id']==support]
  if group=='droning_bottles' and len(previous)==2 and max([y]+[o['position_m'][1] for o in previous])-min([y]+[o['position_m'][1] for o in previous])<.04:continue
  if group=='percussion_tins' and any(abs(x-o['position_m'][0])<.065 for o in objects if o['support_id']==support):continue
  if all(math.hypot(x-o['position_m'][0],y-o['position_m'][1])>radius+o['parameters']['diameter_m']/2+.012 for o in objects if o['support_id']==support):break
 else:raise ValueError(f'No supported non-overlapping placement on {support}')
 # Seat the vessel on the highest support point around its foot, not its centre.
 z=max(top_height(supports[support],x+radius*.92*math.cos(a),y+radius*.92*math.sin(a)) for a in [i*math.tau/24 for i in range(24)])
 yaw=rng.uniform(-math.pi,math.pi)

 for m in build_container(shape,parameters=p['parameters'],segments=32):
  m.name=source+'_'+m.name
  if 'bottle' in shape.key and m.role in ('glass','amber','green'):m.role=['amber','green','clear'][index%3]
  meshes.append(place(m,x,y,z,yaw=yaw))
 objects.append(dict(support_id=support,label_rotation_rad=yaw,instrument_group=group,source_id=source,preset=shape.key,asset_id=p['asset_id'],parameters=p['parameters'],position_m=[x,y,z],original_position_m=p['location_m'],rotation_deg=p['rotation_deg'],glass_variant=['brown','green','clear'][index%3] if 'bottle' in shape.key else None,label_asset=['subtidal-amber-ale.svg','tidemark-pilsner.svg','lantern-lager.svg'][index%3] if 'longneck' in shape.key else None))
from pebbles import pebble
pebble_families={}
# Separate scatter stream: foot traffic changes never move the scored vessels.
stone_rng=random.Random(42097)
# Accumulation at walls, scaffold feet, beneath seating and river margins.
clusters=[(-2.03,.2,.15,.55),(-2.02,1.7,.16,.55),(-1.2,.9,.38,.10),
          (2.05,-.35,.20,.30),(2.05,.85,.20,.35),(2.04,2.6,.22,.45),
          (-.9,3.4,.65,.23),(.8,3.45,.65,.25),
          (2.9,-2.8,.32,1.1),(-3.4,-2.9,.65,1.2),(-1.7,-3.7,.35,.7)]
stone_positions=[]
for n in range(1600):
 cx,cy,sx,sy=stone_rng.choice(clusters)
 x,y=stone_rng.gauss(cx,sx),stone_rng.gauss(cy,sy)
 if not (-5.5<x<3.4 and -5<y<4):continue
 # Broad, gently winding access path and space in front of the shared seats.
 path_x=.10+.16*math.sin(y*1.4)
 in_path=abs(x-path_x)<.62 and y<3.1
 in_standing=(-1.9<x<1.65 and -.55<y<.65)
 if in_path or in_standing:
  if stone_rng.random()>.035:continue
  r=stone_rng.uniform(.005,.011)
 else:
  r=stone_rng.triangular(.008,.035,.015)
 # Keep stones out of vessel contact areas and avoid visibly intersecting piles.
 if any(math.hypot(x-o['position_m'][0],y-o['position_m'][1])<.13 for o in objects):continue
 if any(math.hypot(x-px,y-py)<(r+pr)*1.15 for px,py,pr in stone_positions):continue
 stone_positions.append((x,y,r))
 m,family=pebble(n,r,level=3 if -3.5<y<.5 and abs(x)<2 else 2)
 pebble_families[family]=pebble_families.get(family,0)+1
 meshes.append(place(m,x,y,0,yaw=stone_rng.random()*math.tau))
(out/'pebble-scatter.json').write_text(json.dumps(dict(seed=42097,units='metres',positions=stone_positions,description='Small stones accumulated outside the party access path and standing area'),indent=2))
# Young understory in the spaces between pebbles, not on top of stones.
from grasses import GrassFamily,GrassSpec,GrassPatch
understory_rng=random.Random(42981)
understory=[]
for i,(px,py,pr) in enumerate(stone_positions):
 if understory_rng.random()>.28:continue
 angle=understory_rng.uniform(0,math.tau)
 x=px+math.cos(angle)*(pr*1.5+.04);y=py+math.sin(angle)*(pr*1.5+.04)
 if x< -2.23 and y> -1:continue # solid building flank
 if abs(x-(.10+.16*math.sin(y*1.4)))<.73 and y<3.1:continue
 if -2.<x<1.75 and -.65<y<.68:continue
 if any(math.hypot(x-sx,y-sy)<sr*1.5+.025 for sx,sy,sr in stone_positions):continue
 if any(math.hypot(x-o['position_m'][0],y-o['position_m'][1])<.18 for o in objects):continue
 if any(math.hypot(x-ux,y-uy)<.08 for ux,uy,*_ in understory):continue
 # Shaded seating/scaffold gets the least-developed tufts. Artistic shade mask.
 shade=.85 if (-2.2<x<2.2 and -.4<y<3.1) else .35
 maturity=understory_rng.uniform(.10,.24)*(1.-.45*shade)
 family=GrassFamily.FINE_MEADOW if i%3 else GrassFamily.TUFTED
 spec=GrassSpec(family,maturity,understory_rng.uniform(.65,.95),42981+i,tuft_radius_m=.012)
 meshes.append(GrassPatch(spec).build(f'pebble_understory_{i}',[(x,y,0)]))
 understory.append((x,y,maturity,shade))
(out/'understory-scatter.json').write_text(json.dumps(dict(seed=42981,units='metres',plants=understory,description='Young grass between stones; artistic shade mask, not simulated growth'),indent=2))
# Unscored party debris: fallen empties and caps, separate from musical identities.
for i,(x,y,yaw) in enumerate([(-.65,.2,.6),(.3,.1,2.1),(1.6,.8,-.5),(-1.2,1.5,1.1)]):
 shape=shapes['waxworks.bottle_longneck_330']
 for m in build_container(shape,segments=24):
  m.name=f'decorative_empty_{i}_'+m.name;meshes.append(place(m,x,y,shape.diameter_m/2,True,yaw))
for i in range(12):
 x=rng.uniform(-1.7,1.6);y=rng.uniform(-.6,2.5)
 cap=lathe(f'loose_cap_{i}','metal',[(0,0),(.014,0),(.014,.004),(0,.004)],16);meshes.append(place(cap,x,y,0))
cameras=[dict(section='beach',eye_m=[0,-5,.3],target_m=[0,-9,.2]),dict(section='reveal',eye_m=[0,3,1.1],target_m=[0,-3,.4]),dict(section='ceiling',eye_m=[0,3,1.1],target_m=[0,1.8,2.6])]
from environment import environment_meshes
meshes.extend(environment_meshes())
(out/'blockout.obj').write_text(obj_text(meshes))
(out/'layout.json').write_text(json.dumps(dict(seed=1997,units='metres',up='Z',objects=objects,camera_keys=cameras,status='blockout; no animation, foley or collision acceptance'),indent=2))
# Exact top-down placement diagram for review; coloured circles are vessel centres.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="700" height="1000" viewBox="0 0 700 1000"><rect width="700" height="1000" fill="#eee8d9"/><text x="25" y="35" font-size="24">Rain cave · placement blockout</text><rect x="250" y="730" width="200" height="225" fill="#888"/><text x="265" y="975">Cave · entrance at Y=0</text>']
for o in objects:
 x,y,_=o['position_m'];svg.append(f'<circle cx="{350+x*50}" cy="{730+y*42}" r="4" fill="{"#a25c20" if "bottle" in o["preset"] else "#456d80"}"/>')
svg.append('<path d="M350 520 L350 856" stroke="#ba3030" stroke-width="3" stroke-dasharray="8 5"/><text x="365" y="610">Camera pullback</text></svg>')
(out/'layout.svg').write_text(''.join(svg))
report=dict(pebble_families=pebble_families,meshes=len(meshes),triangles=sum(len(m.triangles) for m in meshes),vessels=len(objects),pebbles=sum(m.name.startswith("pebble_") for m in meshes))
(out/'report.json').write_text(json.dumps(report,indent=2));print(report)
