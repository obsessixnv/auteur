"""Chased bronze, green copper, soaked oak and the lantern silk of the court."""
from math import cos, floor, hypot, sin, sqrt
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_surface import noise, clip


FINISH={
    'oak':('663829',138,4),'black':('24191d',118,13),
    'boards':('805136',137,5),'cord':('937a53',174,2),
    'gold':('e5aa54',93,170),'copper':('a76239',98,166),
    'lead':('5f686a',99,145),'iron':('38383e',103,167),
    'stone':('98947e',144,4),'shadow':('615d5c',154,3),
    'moss':('5b6956',149,3),'ivory':('e7dec1',127,2),
    'silk':('2f5356',166,8),'crimson':('732330',159,12),
    'ember':('ffbc6b',67,1),'moon':('9ee4e3',62,4)}
TILES=tuple(FINISH)


def bake():
    n=192
    size=n*4
    rng=Random(31183)
    base={k:bytes.fromhex(v[0]) for k,v in FINISH.items()}
    albedo,finish=bytearray(),bytearray()
    bump=[]
    for i,(a,b,c,d) in enumerate(noise(rng,size)):
        x,y=i%size,i//size
        mat=TILES[x//n+4*(y//n)]
        x,y=x%n,y%n
        u,v=(x+.5)/n,(y+.5)/n
        wear=.42*a+.49*b+.206*c+.087*d
        fine=rng.uniform(-1,1)
        edge=max(0,1-7*min(u,v,1-u,1-v))
        damp=max(0,.71*wear+.28*c+.147*d+.41*v-.079)
        tone=11*a+16*b+7*c+8*d+7*fine-15*edge-19*damp
        h=.159*b+.21*c+.093*d+.06*fine
        r,g,z=base[mat]
        _,rough,metal=FINISH[mat]
        rough+=18*c-78*damp
        mask=0
        if mat in ('oak','black','boards'):
            grain=sin(y*.816+2.617*a+1.228*sin(17*u+13*v)+d*.74)
            split=abs(sin(y*.132+1.7*a+.036*c))
            tone+=11*grain+4*sin(8*grain)-23*(split<.048)
            h=h*.684+.128*grain-.246*(split<.048)
            if mat=='boards':
                line=(v*5+.021*d)%1
                face=min(1.,18*min(line,1-line))
                h+=.789*face
                tone+=45*(face-1)+11*sin(floor(v*5)*13)
        elif mat=='cord':
            fibre=sin(x*.394+y*.419+.962*d)
            tone+=19*fibre+5*sin(y*1.434)
            h+=.317*fibre
        elif mat in ('gold','copper','lead','iron'):
            crust=min(1.,max(0.,2.8*(.75*wear+.221*c+.16*d+.413*v-.613)))
            if mat=='lead':
                crust*=.49
            if mat=='gold':
                crust*=.57
            r,g,z=[k*(1-crust)+v*crust for k,v in zip((r,g,z),(42,119,108))]
            metal*=1-.76*crust
            rough+=74*crust
            h=h*.486+.27*crust
            tone+=9*sin(x*.441+1.86*b)*min(1.,damp)
        elif mat in ('silk','crimson'):
            u0=abs(u-.5)
            v0=abs(v-.433)
            arc=hypot(u0,v0)
            sun=abs(arc-.221)<.011 or abs(u0+v0-.289)<.014
            woven=abs(u0-.412)<.013 or abs(u0-.372)<.006
            trim=abs(v-.928)<.009 or abs(v-.878)<.008
            if sun or woven or trim:
                r,g,z=196,144,61
                h+=.183
                metal=73
            h+=.084*sin(2*x)+.095*cos(2*y)
            tone+=6*sin(2*x)
        elif mat in ('ember','moon'):
            tone*=.37
            h*=.398
            mask=214+28*wear
        else:
            h+=.189*c
            halo=max(0,.58*wear+.321*c+.27*d+.49*v-.477)
            r,g,z=r-56*halo,g-27*halo,z-46*halo
        albedo.extend((clip(r+tone),clip(g+tone),clip(z+tone)))
        finish.extend((clip(mask),clip(rough),clip(metal)))
        bump.append(h)
    normal=bytearray()
    for i in range(len(bump)):
        x=i%size
        a=bump[i-1 if x else i+size-1]-bump[i+1 if x<size-1 else i-size+1]
        b=bump[(i+size)%len(bump)]-bump[i-size]
        r=127/sqrt(1+a*a+b*b)
        normal.extend((clip(128+a*r),clip(128+b*r),clip(128+r)))
    for ext,raw in (('',albedo),('_normal',normal),('_finish',finish)):
        art.png('inundation_alloy'+ext,size,size,
                (raw[i:i+3*size] for i in range(0,len(raw),3*size)))


class Carver(Mason):
    def __init__(self):
        super().__init__()
        self.sheet='inundation_alloy'
        self.mesh=art.Mesh(self.sheet)

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        tile=TILES.index(mat)
        coords=uvs or [(0,1),(1,1),(1,0),(0,0)]
        if uvs is None and mat not in ('silk','crimson'):
            a=hypot(*art.sub(points[0],points[1]))
            b=hypot(*art.sub(points[0],points[-1]))
            if a<b:
                coords=[(v,u) for u,v in coords]
            t=min(1.,min(a,b)/.675)
            drift=(1-t)*(.5+.414*sin(27*points[0][0]+11*points[0][1]))
            coords=[(u,v*t+drift) for u,v in coords]
        uv=[((tile%4+.031+.938*u)/4,(tile//4+.031+.938*v)/4) for u,v in coords]
        pts=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
        if normals:
            normals=[art.yaw(self.turn,p) for p in normals]
        self.mesh.face(pts,uv=uv,normals=normals)


def install(s):
    for ext in ('','_normal','_finish'):
        name='inundation_alloy'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(name),s.keep.models/name)


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    bake()
