"""Chased bronze, tidal growth, soaked oak and the lantern silk of the court."""
from math import atan2, cos, floor, hypot, pi, sin, sqrt
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_surface import clouds, clip
from keep_march_stone import Field, ease


FINISH={
    'oak':('674130',138,4),'black':('281d21',118,13),
    'boards':('805136',137,5),'cord':('937a53',174,2),
    'gold':('e5aa54',93,170),'copper':('ac693e',98,166),
    'lead':('5f686a',99,145),'iron':('38383e',103,167),
    'stone':('98947e',144,4),'shadow':('615d5c',154,3),
    'moss':('5b6956',149,3),'ivory':('e7dec1',127,2),
    'silk':('205460',166,8),'crimson':('782438',159,12),
    'ember':('ffbc6b',67,1),'moon':('9ee4e3',62,4),
    'eelgrass':('3c5941',157,1),'reed':('aa9345',158,3),
    'rust':('813d28',117,97),'wrack':('63512e',153,4),
    'barnacle':('c3bfa3',147,3),'kelp':('2c4030',118,1),
    'river':('467384',92,38),'salt':('799085',131,1),
    'port':('47272d',136,16)}
TILES=tuple(FINISH)
DYES=('silk','crimson','port')
PITCH=256
GRID=5


def maps(sheet,pixels,size):
    """Apply the same height field to all three channels of the surface relief."""
    base,finish=bytearray(),bytearray()
    bump=[]
    for rgb,h,r,m,e in pixels:
        base.extend(map(clip,rgb))
        finish.extend((clip(e),clip(r),clip(m)))
        bump.append(h)
    assert len(bump)==size*size
    normal=bytearray()
    for i in range(len(bump)):
        x=i%size
        a=bump[i-1 if x else i+size-1]-bump[i+1 if x<size-1 else i-size+1]
        b=bump[(i+size)%len(bump)]-bump[i-size]
        r=127/sqrt(1+a*a+b*b)
        normal.extend((clip(128+a*r),clip(128+b*r),clip(128+r)))
    for ext,raw in (('',base),('_normal',normal),('_finish',finish)):
        art.png('inundation_'+sheet+ext,size,size,
                (raw[i:i+3*size] for i in range(0,len(raw),3*size)))


def badge(u,v,mat):
    """Two heraldic fish bend round a pearl. The smaller seal hangs below."""
    x,y=u-.5,(v-.439)*1.59
    r=hypot(x,y)
    a=atan2(y,x)
    stitch=0
    # The long border is held by salt-faded gilt knots.
    thread=(abs(abs(x)-.421)<.008 or abs(abs(x)-.381)<.004
            or abs(v-.108)<.007 or abs(v-.918)<.007)
    if thread or abs(abs(x)-.394-.017*cos(22*pi*v))<.006:
        stitch=1
    if .349<r<.361 or .298<r<.312 or (.323<r<.337 and sin(34*a)>.144):
        stitch=1
    if r<.064 or abs(r-.078)<.006:
        stitch=2
    # Each tail forks away from the head of the opposing fish.
    if r<.296:
        angle=a if mat!='crimson' else -a+.715
        t=((angle+.429)/pi)%1
        radius=.195+.031*sin(4*t)
        height=.081*max(0,sin((t-.028)*pi))**.81
        d=r-radius
        if t<.821 and abs(d)<height:
            stitch=2 if abs(d)>height-.011 else 3
            if t>.276 and abs(d+.026)<.026 and sin(47*t+17*d)>0:
                stitch=1
            if t<.195 and abs(d-.009)<.009:
                stitch=2 if t>.157 else 0
            if .244<t<.266:
                stitch=2
        if .801<t<.996 and abs(d)<.027+(t-.801)*.267:
            if abs(d)>.548*(t-.917):
                stitch=1
        if .30<t<.547 and .055<d<.096+.224*(t-.47) and d<.107:
            stitch=1
    if abs(x)+abs(v-.782)*1.13<.122:
        radius=hypot(x,(v-.782)*1.71)
        if abs(abs(x)+abs(v-.782)*1.13-.107)<.009 or abs(radius-.061)<.008:
            stitch=1
        if radius<.025:
            stitch=2
    if .755<v<.793 and .116<abs(x)<.31 and abs(v-.776-.012*sin(x*67))<.005:
        stitch=1
    if r>.365 and .137<v<.884:
        stitch=1 if (abs(x)>.179 and abs(x)<.307 and
            abs(((abs(x)*8)%1)-.5)+abs((v*11)%1-.5)<.131) else stitch
    if mat=='port':
        stitch=(abs(r-.227)<.01 or abs(abs(x)-.396)<.012 or
                abs(v-.134)<.018 or abs(v-.849)<.017 or
                (r<.196 and abs(sin(a*6))<.221))
    return stitch


def mix(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def finishes():
    n=PITCH
    size=n*GRID
    rng=Random(31183)
    base={k:bytes.fromhex(v[0]) for k,v in FINISH.items()}
    runoff=Field(rng,189,19)
    layers=(clouds(rng,size,k) for k in (21,53,123,354))
    for i,(a,b,c,d) in enumerate(zip(*layers)):
        x,y=i%size,i//size
        mat=TILES[x//n+GRID*(y//n)]
        x,y=x%n,y%n
        u,v=(x+.5)/n,(y+.5)/n
        wear=.48*a+.426*b+.271*c+.19*d
        fine=rng.uniform(-1,1)
        edge=max(0,1-7*min(u,v,1-u,1-v))
        damp=ease(.926*wear+.406*c+.177*d+.511*v+.092*fine-.037)
        tone=13*a+15*b+9*c+8*d+7*fine-15*edge-23*damp
        h=.159*b+.21*c+.093*d+.06*fine
        rgb=base[mat]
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
                hot=min(u,1-u)
                nail=hypot(hot-.073,(line-.5)/5)
                if nail<.019:
                    tone-=41
                    metal=156
                    h-=.239
        elif mat=='cord':
            fibre=sin(x*.394+y*.419+.962*d)
            tone+=19*fibre+5*sin(y*1.434)
            h+=.317*fibre
        elif mat in ('gold','copper','lead','iron','rust'):
            crust=ease(2.43*(.88*wear+.314*c+.325*d+.446*v-.403+.163*fine))
            if mat=='lead':
                crust*=.49
            if mat=='gold':
                crust*=.63
            oxide=(42,124,111) if mat in ('gold','copper') else (119,59,39)
            rgb=mix(rgb,oxide,crust)
            metal*=1-.76*crust
            rough+=74*crust
            h=h*.486+.27*crust
            tone+=9*sin(x*.441+1.86*b)*min(1.,damp)
        elif mat in DYES:
            dye=badge(u,v,mat)
            if dye:
                thread=ease(1.81-.806*a-.523*b-.542*d-.297*fine-.496*v)
                shade=(214,164,76) if dye==1 else (252,215,146) if dye==2 else (
                       (179,84,66) if mat=='silk' else (69,113,123))
                rgb=mix(rgb,shade,thread)
                h+=.178*thread
                metal=73*thread
            weave=.137*sin(2*x)+.095*cos(2*y)
            tone+=62*weave
            h+=weave
        elif mat=='ivory':
            # Wax, parchment and bleached inlay are sheltered from the flood.
            drip=runoff(u*.639+.018*fine,v*.251)
            foxing=ease(.87*wear+.267*d+.127*drip+.127*v-.139)
            rgb=mix(rgb,(173,136,94),foxing*.784)
            tone=.417*tone+6*drip
            h=h*.421+.043*drip
            rough+=23*foxing
        elif mat in ('ember','moon'):
            tone*=.37
            h*=.398
            mask=214+28*wear
        elif mat in ('eelgrass','kelp','reed','wrack'):
            vein=.5+.5*sin(u*66+1.2*a+.713*b+.43*sin(v*19))
            seam=ease(.88-31*abs(u-.5+.019*b))
            tip=ease(.85+wear-2*v)
            tone+=37*tip-22*v+14*vein+19*seam
            h+=.18*vein+.35*seam
        else:
            gravity=runoff(u*.31+.009*b,v*.36)
            halo=ease(1.24*wear+.317*c+.35*gravity+.551*v-.112)
            salt=ease(1.83*(.53*gravity-.57*wear+.33*d+.15*fine-.221))
            rgb=mix(rgb,(41,71,49) if mat!='barnacle' else (92,97,77),halo*.79)
            tone+=33*salt-11*halo+13*gravity
            h+=.189*c+.093*salt-.093*halo
            rough+=21*salt-29*halo
            if mat=='river':
                channels=abs(sin(19*u+2.44*a+.436*b+.37*d))
                tone+=19*channels
                h+=.183*channels
        yield tuple(k+tone for k in rgb),h,rough,metal,mask


def bake():
    maps('alloy',finishes(),GRID*PITCH)


class Carver(Mason):
    def __init__(self):
        super().__init__()
        self.sheet='inundation_alloy'
        self.mesh=art.Mesh(self.sheet)

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        tile=TILES.index(mat)
        coords=uvs or [(0,1),(1,1),(1,0),(0,0)]
        if uvs is None and mat not in DYES:
            a=hypot(*art.sub(points[0],points[1]))
            b=hypot(*art.sub(points[0],points[-1]))
            if a<b:
                coords=[(v,u) for u,v in coords]
            t=min(1.,min(a,b)/.675)
            drift=(1-t)*(.5+.414*sin(27*points[0][0]+11*points[0][1]))
            coords=[(u,v*t+drift) for u,v in coords]
        uv=[((tile%GRID+.031+.938*u)/GRID,(tile//GRID+.031+.938*v)/GRID) for u,v in coords]
        pts=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
        if normals:
            normals=[art.yaw(self.turn,p) for p in normals]
        self.mesh.face(pts,uv=uv,normals=normals)


def bezel(m,x,y,profile,n):
    """Sweep from the outside of a chased rim inward. Keep its relief facing out."""
    rings=[(r,z,profile[min(i+1,len(profile)-1)][2]) for i,(r,z,mat) in enumerate(profile)]
    m.ring(x,y,rings[::-1],n)


def install(s):
    for ext in ('','_normal','_finish'):
        name='inundation_alloy'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(name),s.keep.models/name)


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    bake()
