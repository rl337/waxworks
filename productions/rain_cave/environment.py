"""Layered riverside setting with real scene depth, metres and Z-up."""
import math
import random
from waxworks.mesh_preview.container_mesh import Mesh, tube
from pebbles import topology

def environment_meshes():
    meshes=[]
    # Distant undulating bank: low relief near the shed, rises behind it.
    vertices=[];faces=[]
    nx,ny=64,96
    for j in range(ny+1):
        y=-53.6+j*1.2
        for i in range(nx+1):
            x=-48+i*1.5
            rise=min(1,max(0,(abs(y)-4)/12))
            z=-.07+rise*(.7+.65*math.sin(x*.17+y*.1)+.35*math.cos(y*.3-x*.13))
            vertices.append((x,y,z))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i;b=a+nx+1
            faces.extend([(a,a+1,b),(a+1,b+1,b)])
    meshes.append(Mesh('riverbank_terrain','meadow',vertices,faces))
    # Staggered vegetation masses and trunks; silhouettes overlap at different depths.
    rng=random.Random(6219)
    sphere,triangles=topology(2)
    for band,ybase in enumerate([35,48,-25,-40]):
        for i in range(7):
            x=-27+i*9+rng.uniform(-1.2,1.2);y=ybase+rng.uniform(-2,2)
            base=-.07+min(1,max(0,(abs(y)-4)/12))*(.7+.65*math.sin(x*.17+y*.1)+.35*math.cos(y*.3-x*.13))
            h=base+rng.uniform(2.5,5.5)
            meshes.append(tube(f'bank_trunk_{band}_{i}','bark',[(x,y,base),(x+.12,y,h)],.065,closed=False))
            for k in range(16):
                cx=x+rng.uniform(-1.4,1.4);cy=y+rng.uniform(-1.1,1.1);cz=h+rng.uniform(-1.8,.4)
                radius=rng.uniform(.30,.65)
                v=[(cx+a*radius*(1+.23*math.sin(b*9+c*5)),cy+b*radius,cz+c*radius*.85) for a,b,c in sphere]
                meshes.append(Mesh(f'bank_foliage_{band}_{i}_{k}','foliage',v,list(triangles)))
    from grasses import GrassFamily,GrassSpec,GrassPatch
    grass_rng=random.Random(7319)
    for patch in range(150):
        positions=[]
        family=list(GrassFamily)[patch%3]
        maturity=grass_rng.uniform(.2,1.)
        vitality=0. if patch%7==0 else grass_rng.uniform(.35,1.)
        spec=GrassSpec(family,maturity,vitality,7319+patch)
        for tuft in range(100):
            x=grass_rng.uniform(-24,24);y=grass_rng.uniform(4,34) if patch<90 else grass_rng.uniform(-34,-6)
            base=-.07+min(1,max(0,(abs(y)-4)/12))*(.7+.65*math.sin(x*.17+y*.1)+.35*math.cos(y*.3-x*.13))
            density=.65+.25*math.sin(x*.55+y*.23)
            if grass_rng.random()<density:positions.append((x,y,base))
        meshes.append(GrassPatch(spec).build(f'meadow_grass_{patch}',positions))
    # Enclosing sky geometry participates in aperture projection, no flat photo card.
    sky,faces=topology(3)
    meshes.append(Mesh('overcast_sky','sky',[(x*100,y*100,z*100) for x,y,z in sky],list(faces)))
    return meshes
