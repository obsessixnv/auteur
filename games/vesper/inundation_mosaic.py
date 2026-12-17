"""Cosmatesque work of the drowned hospice, the two tides and the ebbing moon."""
from math import atan2, cos, floor, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_surface import clouds
from keep_march_stone import Field, ease
from inundation_copper import maps, mix


PITCH=320
STONE=(2,3,6,7)
# Tesserae in porphyry, serpentine, black slate and antique yellow glass.
COLOURS={
    0:(42,46,48),1:(198,148,72),2:(194,183,147),3:(99,55,49),
    4:(46,98,90),5:(76,128,134),6:(127,115,98),7:(74,65,57),
}
BASE={
    2:(92,94,94),3:(104,99,94),6:(112,108,97),7:(89,91,92),
    8:(136,131,116),12:(114,94,64),13:(62,78,64),14:(123,136,135),
}


def knot(x,y):
    """The ebb and flood chase one another around a sunken lamp."""
    r=hypot(x,y)
    a=atan2(x,y)
    if r>.953:
        return 0
    if r>.721:
        if .927<r<.946 or .799<r<.816 or .728<r<.756:
            return 1
        if .813<r<.924:
            bend=.033*sin(24*a)
            if abs(abs(r-.866)-abs(bend))<.013:
                return 2
            if abs(r-.866)<abs(bend):
                return 3 if bend<0 else 4
        if .764<r<.793 and cos(48*a)>.276:
            return 2
        return 7 if r<.825 else 0
    if r<.229:
        if .021<r<.041 or .194<r<.221:
            return 1
        if r<.138+.037*cos(12*a):
            return 2 if r<.107 else 1
        return 3
    k=abs((8*a/pi+.5)%1-.5)
    petal=hypot(k*.497,r-.459)
    if petal<.197:
        if petal>.168:
            return 1
        if abs(r-.412)-.007<.137-.497*k:
            return 2 if k>.117 else 4
        return 5
    spike=abs(.5-k)
    if r<.704-.92*spike and r>.211+.677*spike:
        return 1 if spike<.046 else 3
    return 0


def edging(tile,u,v):
    """Geometric key courses assembled at the workshop before laying."""
    if tile==0:
        return knot(2*u-1,2*v-1)
    if tile==9:
        return 1 if abs(abs(u-.5)-.38)<.018 or abs(abs(u-.5)-.288)<.009 else 7
    if tile==10:
        # A shell with thirteen ribs.
        x,z=u-.5,.828-v
        r=hypot(x,z)
        a=atan2(x,z)
        if abs(a)<.96 and r<.547+.023*cos(a*42):
            if r>.498 or abs(a)>.917 or r<.131:
                return 1
            return 2 if sin(a*42)>.2 else 4
        if .319<abs(x)<.461 and abs(v-.523)<.134-abs(abs(x)-.397):
            return 1
        return 0
    if tile==11:
        d=abs(u-.5)
        if abs(d-.411)<.018 or abs(d-.349)<.014:
            return 1
        if abs(d-.214*abs(sin(tau*v)))<.042:
            return 2
        if d<.201*abs(sin(tau*v)):
            return 4 if v>.5 else 3
        return 0
    if tile==15:
        d=abs(u-.5)
        if d>.367:
            return 1
        if d<.331 and .095<(v*7)%1<.76:
            return 0
        return 7
    raise AssertionError(tile)


def material():
    n=PITCH*4
    rng=Random(75233)
    capillary=Field(rng,123,91)
    stain=Field(rng,27,19)
    veins=Field(rng,57,38)
    cells=Field(rng,161,146)
    grain=(clouds(rng,n,k) for k in (7,27,81,233))
    for i,(a,b,c,d) in enumerate(zip(*grain)):
        x,y=i%n,i//n
        tx,tz=x//PITCH,y//PITCH
        tile=tx+tz*4
        if tx<2 and tz<2:
            tile=0
        width=2*PITCH if tile==0 else PITCH
        u,v=(x%width+.5)/width,(y%width+.5)/width
        p,q=x/n,y/n
        dot=rng.uniform(-1,1)
        wear=.643*a+.482*b+.337*c+.264*d+.158*dot
        stream=stain(p+.005*c,q+.009*b)
        salt=ease(1.69*(.671*stream+.53*c+.284*d+.223*dot-.367))
        wet=ease(.433+wear*.672-.419*stream+.178*d)
        # Faults widen and fork where they follow a weaker mineral vein.
        root=capillary(p+.011*b,q+.013*c)
        scar=veins(p,q)+.073*root+.035*d
        seam=ease(.916-abs(scar)*36)*ease(.496+.697*b+.513*root+.481*d)
        crack=ease(.717-abs(scar-.174*c-.035*d)*19)*ease(.483+.819*root)
        pit=ease(5.1*(.429*dot+.397*d+.272*c+.173*b-.622))
        border=min(u,v,1-u,1-v)
        ash=ease((.074-border)*18+wear*.377)
        chips=11*sin(41*u+7*b+3*c+root)*ease(.47+.553*a)
        vein=sin(31*v-19*u+2.614*a+5.183*b+.687*c+.541*d)
        rough=122-53*wet+23*c+18*d+12*dot
        lum=20*a+17*b+10*c+7*d+8*dot+chips+5*vein+27*salt
        lum-=17*ash+13*wet+49*seam+33*crack+36*pit
        h=.183*a+.297*b+.246*c+.123*d+.068*dot+.063*vein-.244*seam-.137*crack-.264*pit
        metal=4
        if tile in BASE:
            moss=ease(1.67*(.51*a+.286*b-.669*stream+.371*d+.243*dot+ash*.438-.567))
            pigment=mix(BASE[tile],(48,64,39),moss)
            if tile==12:
                metal=166-117*moss
            if tile==14:
                lum+=27*vein
            h+=.071*salt+.128*moss
        else:
            # Hand-cut tesserae with seams following the wheel on the medallion.
            jitter=.162*root+.082*d+.039*dot
            if tile==0:
                x0,y0=u-.5,v-.5
                r=hypot(x0,y0)
                k=round(r*54)
                row=max(8,round(k*tau))
                along=atan2(x0,y0)*row/tau+.423*(k%2)+jitter
                over=54*r+.5+.19*c-.077*dot
                if k:
                    theta=tau*(floor(along)+.5-.423*(k%2))/row
                    uu,vv=.5+k*sin(theta)/54,.5+k*cos(theta)/54
                else:
                    uu=vv=.5
            else:
                along=u*33+jitter
                over=v*33+.58*jitter+.102*c
                uu,vv=(floor(along)+.5)/33,(floor(over)+.5)/33
            edge=min(along%1,over%1,1-along%1,1-over%1)
            grout=1-ease((edge-.032)*10.93)
            stone=cells(.473*uu,.394*vv)
            # Fine foils retain their drawn contour over the tile boundaries.
            idx=edging(tile,.43*uu+.57*u,.43*vv+.57*v)
            pigment=COLOURS[idx]
            if idx==1:
                metal=163-82*wet
                rough-=19
            if tile==15:
                metal=166
                if idx==0:
                    pigment=(14,19,21)
                    h-=1.126
            age=ease(.633*wear+.482*stream+.317*dot+.19*ash)
            pigment=mix(pigment,(78,89,73),.598*age)
            pigment=mix(pigment,(51,57,59),grout*.713)
            h+=.183*stone-.262*grout
            lum=lum*.84+19*stone-6*grout
            rough+=23*grout
        yield tuple(k+lum for k in pigment),h,rough,metal,0


class Tessera(Mason):
    """Slate, pierced bronze drains and thin coloured stone inlays."""
    def __init__(self):
        super().__init__()
        self.sheet='inundation_lithic'
        self.mesh=art.Mesh(self.sheet)

    def face(self,points,mat=2,flip=False,normals=None,uvs=None):
        size=2 if mat==0 else 1
        margin=.009 if mat==0 else .015
        frame=uvs or [(0,1),(1,1),(1,0),(0,0)]
        def scaled(t):
            return size*(margin+(1-2*margin)*t)
        uv=[((mat%4+scaled(u))/4,(mat//4+scaled(v))/4) for u,v in frame]
        self.mesh.face(points,uv=uv,normals=normals)


def install(s):
    for ext in ('','_normal','_finish'):
        name='inundation_lithic'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(name),s.keep.models/name)


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('lithic',material(),PITCH*4)
