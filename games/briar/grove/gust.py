"""Last windfalls on the Graft Stair. The blade and its curled stalk
tumble as one, catching on a different edge of the paving at each landing.
"""

from collections import defaultdict
import json
from math import ceil, cos, floor, pi, radians, sin, sqrt
from pathlib import Path
from random import Random
import struct

from castle import site

from .carve import Surface, Yard, numbers, stem

FIRST = 46_940

# Squall, delay in ticks, length, starting x / z / bearing. Each following
# hop gives its duration, landing, crest, half rolls, yaw and crosswind bow.
FLIGHTS = (
    (0, 0, .167, (1.39,17.963,-67), (
        (27,.692,18.407,.179,2,-176,.091), (12,.461,18.468,.031,0,-38,-.022),
        (9,.387,18.496,0,0,-12,.014))),
    (0, 11, .129, (1.822,17.494,17), (
        (19,1.211,17.789,.087,-1,109,-.049), (17,.972,17.903,.037,0,66,-.057),
        (6,.866,17.925,0,0,9,.006))),
    (0, 17, .157, (-.933,16.399,122), (
        (32,-1.873,16.753,.192,2,146,.24), (18,-2.36,17.044,.076,1,-57,.048),
        (11,-2.533,17.11,.008,0,-34,-.037))),
    (1, 0, .174, (.824,15.202,-19), (
        (26,1.576,14.567,.134,-2,158,-.114), (16,1.897,14.419,.063,-1,54,-.076),
        (11,2.104,14.431,0,0,29,-.014))),
    (1, 5, .129, (-.547,15.498,9), (
        (23,-1.243,14.944,.115,1,-148,.152), (13,-1.537,14.854,.032,0,-37,.029),
        (13,-1.697,14.848,.012,0,-24,.023))),
    (2, 0, .159, (1.236,12.814,79), (
        (32,2.307,12.314,.207,2,253,-.239), (17,2.75,12.254,.063,1,-31,.041),
        (14,2.967,12.324,.011,0,-21,.027))),
    (2, 14, .143, (2.291,11.709,-73), (
        (24,2.927,11.592,.088,-1,-104,.104), (19,3.257,11.647,.035,0,-52,.048),
        (8,3.317,11.683,0,0,-23,.007))),
    (3, 0, .146, (1.453,8.921,38), (
        (28,2.176,9.341,.152,-2,157,.052), (16,2.594,9.417,.058,1,86,-.031),
        (8,2.672,9.439,0,0,17,-.014))),
    (4, 0, .163, (-.839,7.194,-82), (
        (27,-1.582,7.686,.148,2,114,-.074), (14,-1.894,7.743,.044,0,42,.038),
        (10,-2.002,7.757,.012,0,-21,-.019))),
    (4, 18, .137, (-1.229,5.183,54), (
        (33,-2.227,5.56,.214,-2,-173,-.094), (13,-2.534,5.602,.038,-1,-61,.019),
        (6,-2.604,5.603,.006,0,-15,.004))),
)


class Windfall(Yard):
    """Keep local contact points while constructing each rigid blade."""

    start = FIRST
    limit = FIRST+40

    def face(self,material,points,normals,uv,feature):
        # A raised stone corner can touch halfway along the blade.
        for a,b in zip(points,points[1:]+points[:1]):
            self.skin.add(a)
            self.skin.add(tuple((u+v)*.5 for u,v in zip(a,b)))
        super().face(material,points,normals,uv,feature)

    def curl(self,index,length):
        self.skin = set()
        self.origin = (0,0,0)
        rng = Random(index+41455)
        phase = rng.random()*pi*2
        breadth = rng.uniform(.26,.346)
        curl = rng.uniform(.061,.154)
        roll = rng.uniform(-.082,.074)
        warm = rng.uniform(.61,.893)
        if index in (1,8):
            tile = Surface('crimson',.16,(.77,.834,.426),emission=(.093,.034,.008))
        elif index==4:
            tile = Surface('autumn',.16)
        else:
            tile = Surface('crimson',.16,(1,warm,.489),emission=(.128,.021,.008))
        grid,uv = [],[]
        for t,w in ((0,.013),(.048,.421),(.097,.577),(.224,.851),(.349,.984),
                    (.468,1),(.561,.932),(.696,.738),(.83,.434),(.944,.158),(1,.008)):
            row,coords = [],[]
            for u in (-1,-.619,-.083,0,.071,.536,1):
                wave = 12.21*t+phase+1.36*u
                width = breadth*w*u*(1+abs(u)*(.1*sin(wave)+.074*sin(24.75*t+u)))
                x = .044*sin(4*t+phase)+width
                y = .123*(t-.427)**2 + roll*sin(t*pi)
                y += w*(u*u*(curl+.054*sin(wave))+.029*abs(u)-.021*sin(abs(u)*pi))
                row.append((x*length,y*length,(.438-t)*length))
                coords.append((.5+.493*u*w,t))
            grid.append(row)
            uv.append(coords)
        self.patch(tile,grid,uv,'windfall',both=True)
        x,y,z = grid[0][3]
        stem(self,[(x+.009,y+.011,z+.217*length,.0017),
                   (x+.004,y+.001,z+.13*length,.0012),
                   (x,y,z,.0014),(*grid[1][3],.00064)],4,tile,'stalk',cap=True)
        self.finish()
        return self.files[-1]


def paving(stage, root):
    """Keep the top facets of the first Ilex assembly. The wet stones
    vary in height by more than the thickness of a leaf at the joints."""
    cells = defaultdict(list)
    report = json.loads((stage/'report.json').read_bytes())
    for model in report['models']:
        if model['assembly']!='walk' or model['material']!='walk':
            continue
        path = root/model['model']
        doc = json.loads(path.read_bytes())
        # A local wash can append a colour buffer after the index data.
        # Read exactly the two geometry views the builder declares.
        raw = memoryview(path.with_suffix('.bin').read_bytes())
        vertices,indices = doc['bufferViews'][:2]
        start = indices['byteOffset']
        points = [p[:3] for p in struct.iter_unpack('<8f',raw[:vertices['byteLength']])]
        for i,j,k in struct.iter_unpack('<III',raw[start:start+indices['byteLength']]):
            (x,y,z),(u,v,w),(a,b,c) = points[i],points[j],points[k]
            determinant = (u-x)*(c-z)-(a-x)*(w-z)
            if determinant>=-1e-10 or max(z,w,c)<4.8 or min(z,w,c)>19:
                continue
            plane = (x,y,z,(c-z)/determinant,(x-a)/determinant,
                     (z-w)/determinant,(u-x)/determinant,v-y,b-y)
            for h in range(floor(min(x,u,a)*5),floor(max(x,u,a)*5)+1):
                for l in range(floor(min(z,w,c)*5),floor(max(z,w,c)*5)+1):
                    cells[h,l].append(plane)

    if not cells:
        raise ValueError("the stair leaves need the flagstones from the first walk")

    def height(x,z):
        step = ceil((site.FOOT+.021-z)/site.RUN)
        level = max(0,min(site.RISERS,step))*site.STEP-.023
        for a,b,c,i,j,k,l,m,n in cells[floor(5*x),floor(5*z)]:
            u,v = x-a,z-c
            s,t = i*u+j*v,k*u+l*v
            if s>=0 and t>=0 and s+t<=1:
                level = max(level,b+s*m+t*n)
        return level
    return height


def pose(points,height,px,pz,yaw,pitch,roll):
    # Rotate about the raised spine, tip the blade, then turn into the air.
    a,b,c = yaw*.5,pitch*.5,roll*.5
    x = cos(a)*sin(b)*cos(c)+sin(a)*cos(b)*sin(c)
    y = sin(a)*cos(b)*cos(c)-cos(a)*sin(b)*sin(c)
    z = cos(a)*cos(b)*sin(c)-sin(a)*sin(b)*cos(c)
    w = cos(a)*cos(b)*cos(c)+sin(a)*sin(b)*sin(c)
    i,j,k = 1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)
    l,m,n = 2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)
    r,s,t = 2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)
    support = max(height(px+i*u+j*v+k*d,pz+r*u+s*v+t*d)-(l*u+m*v+n*d)
                  for u,v,d in points)
    return (x,y,z,w),support+.00051


def flight(index,points,height,at,hops):
    """Compile the airborne and rolling parts together at the native clock.
    The tumble pivots on the lowest edge at impact and slows into a slide."""
    x,z,heading = at
    yaw,roll = radians(heading),0
    q,y = pose(points,height,x,z,yaw,0,roll)
    rows = [(x,y,z,*q)]
    for j,(ticks,u,v,crest,turns,swing,bow) in enumerate(hops):
        dx,dz = u-x,v-z
        d = sqrt(dx*dx+dz*dz)
        angle = radians(swing)
        _,target = pose(points,height,u,v,yaw+angle,0,roll+pi*turns)
        for frame in range(1,ticks+1):
            t = frame/ticks
            arch = t*(1-t)
            run = t+arch*(.79 if j else 1.17*t-.663)
            bend = 4*bow*arch
            px = x+run*dx-bend*dz/d
            pz = z+run*dz+bend*dx/d
            flit = sin(9.71*t+index*2.761)
            spin = t+arch*(.092+.048*flit)
            yawing = yaw+angle*(t+arch*.216)+arch*.283*flit
            pitch = arch*(.316+3.073*crest)*cos(t*6.23+index)
            rocking = roll+turns*pi*spin + arch*(.47+1.87*crest)*flit
            q,support = pose(points,height,px,pz,yawing,pitch,rocking)
            py = y+(target-y)*t+4*arch*crest*(1+.133*flit)
            rows.append((px,max(py,support),pz,*q))
        x,y,z = u,target,v
        yaw += angle
        roll += turns*pi
    return rows


def bake(root:Path, stage:Path) -> str:
    """Attach ten static, non-colliding models to the existing grove maps."""
    yard = Windfall(root/'grove',False)
    height = paving(stage,root)
    rows,clips = [],[]
    for i,(group,delay,length,at,hops) in enumerate(FLIGHTS):
        item = yard.curl(i,length)
        frames = flight(i,yard.skin,height,at,hops)
        n,tile = item['id'],item['surface']
        rows += [f'{n}.body static',f'{n}.shape ball .008',f'{n}.collision off',
                 f'{n}.position {numbers(frames[0][:3])}',f'{n}.rotation {numbers(frames[0][3:])}',
                 f"{n}.model {item['model']}",f'{n}.colour {numbers(tile.tint)}']
        if tile.emission:
            rows.append(f'{n}.emission {numbers(tile.emission)}')
        track = ',\n    '.join(','.join(f'{v:.7g}' for v in q) for q in frames)
        clips.append(f'{{id:{n}, release:{group}, delay:{delay}, pose:[\n    {track}]}}')
    for group in sorted({q[0] for q in FLIGHTS if q[0]}):
        rows.append(f'value.gust_{group} 0')
    code = Path(__file__).with_suffix('.ts').read_text(encoding='utf-8')
    data = ',\n'.join(clips)
    lane = f'\nconst briarWest = {site.LEFT}\n'
    (root/'rules'/'gust.ts').write_text(code+lane+f'const briarFlights = [\n{data}]\n',encoding='utf-8')
    return '\n'.join(rows)+'\n'
