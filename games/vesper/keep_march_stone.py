"""Bake the rain-weathered stone and cut masonry of the Funeral Road."""
from math import cos, floor, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_surface import maps, clouds


def ease(v):
    x=min(1.,max(0.,v))
    return x*x*(3-2*x)


class Field:
    """Periodic scalar field with an independent vertical frequency."""
    def __init__(self,rng,width,height):
        self.w,self.h=width,height
        self.m=[[rng.uniform(-1,1) for i in range(width)] for j in range(height)]

    def __call__(self,u,v):
        x,y=u*self.w,v*self.h
        a,b=floor(x),floor(y)
        t=(x-a)**2*(3-2*(x-a))
        s=(y-b)**2*(3-2*(y-b))
        p,q=self.m[b%self.h],self.m[(b+1)%self.h]
        a,c=a%self.w,(a+1)%self.w
        return (1-s)*(p[a]*(1-t)+p[c]*t)+s*(q[a]*(1-t)+q[c]*t)


class Ashlar(Mason):
    """Continuous courses, dimensioned to the actual piers and wall returns."""
    def __init__(self):
        super().__init__(True)
        self.sheet='keep_march_stone'
        self.mesh=art.Mesh(self.sheet)

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        nx,ny,nz=art.normal(*points[:3])
        if uvs:
            uv=uvs
        elif abs(ny)>.86:
            uv=[(x/8.63,z/6.32) for x,y,z in points]
        else:
            d=hypot(nx,nz)
            uv=[((nz*x-nx*z)/(8.63*d),-y/6.32) for x,y,z in points]
        transformed=points
        if self.turn or self.offset!=(0,0,0):
            transformed=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
            if normals:
                normals=[art.yaw(self.turn,p) for p in normals]
        self.mesh.face(transformed,uv=uv,normals=normals)


def rubble(n):
    rng=Random(3892)
    scale=n/1024
    # Quoins, wide headers and narrow bands of thinly bedded local stone.
    rows=[]
    y=0
    heights=(86,65,57,84,66,79,59,103,49,74,93,83,66,60)
    k=n/sum(heights)
    for row,h in enumerate(heights):
        number=rng.choice((8,9,10))+(2 if h<=60 else 0)
        limits=[0]+[(j+rng.uniform(-.272,.281))*n/number for j in range(1,number)]+[n]
        stones=[(a,b,rng.uniform(-22,19),rng.random()*tau,rng.uniform(-1,1))
                for a,b in zip(limits,limits[1:])]
        rows.append((y,y+h*k,rng.random()*n,stones))
        y+=h*k
    stain=Field(rng,31,5)
    streak=Field(rng,179,12)
    root=Field(rng,76,80)
    flecks=Field(rng,263,217)
    for i,(cloud,sediment,grain,grit) in enumerate(zip(*(clouds(rng,n,j) for j in (5,17,79,246)))):
        x,y=i%n,i//n
        u,v=x/n,y/n
        water=stain(u+.019*cloud,v)
        rain=streak(u+.004*sediment+.0012*grain,v)
        dot=rng.uniform(-1,1)
        p=(y+.64*sediment+.73*grain+.69*grit+.18*dot)%n
        for low,high,shift,stones in rows:
            if p<high:break
        q=(x+shift+.97*sediment+1.16*grain+1.03*grit+.15*dot)%n
        for lo,hi,tone,a,slope in stones:
            if q<hi:break
        dx,dy=min(q-lo,hi-q)/scale,min(p-low,high-p)/scale
        dent=max(0,.82*grit+.43*grain-.42)
        edge=min(dx,dy,dx+dy-3.1-1.6*dot)-9.21*dent*dent
        bevel=ease((edge-.93)*.339)
        fissure=ease((edge-.81)*.633)
        occlude=1-ease((edge-.96)*.104)
        runoff=ease(.53*cloud+.37*sediment+.66*water+.28*rain+.33)
        salt=ease(1.7*(.56*water+.38*rain+sediment*.31+grit*.23+.11*dot-.41))
        moss=ease(.89*grain+.47*sediment+.52*grit+.25*dot+runoff*.81-.71)
        local=((q-lo)*cos(a)+(p-low)*sin(a))/scale
        bands=sin(.0951*local+1.657*cloud+.69*sediment+.22*grain)
        warped=root(u+.011*sediment,v+.012*cloud)
        x0,y0=(q-(lo+hi)/2)/scale,(p-(low+high)/2)/scale
        fault=x0*cos(a)+y0*sin(a)+5.74*warped+1.98*grain+.72*grit
        branch=fault+.42*y0-.76*grain+.88*dot
        hair=max(ease((1.02-abs(fault))*1.41),ease((.8-abs(branch))*1.2) if y0>0 else 0)
        hair*=ease(2.4*(slope-.35))
        pit=ease(5*(flecks(u+.003*grain,v)-.49+.2*dot))
        mottled=19*cloud+12*sediment+14*grain+11*grit+8*dot+5*bands
        lum=130+tone+mottled+36*salt-39*runoff+9*rain-21*pit-hair*41
        lum-=occlude*24+(1-fissure)*31
        if edge<.97:
            lum=44+12*grain+13*grit+8*dot+9*water
        warmth=7+.29*tone+4*grain
        diffuse=(lum+warmth-25*moss,lum-17*moss,lum-5-warmth*.65-42*moss)
        relief=(1.418*bevel+.283*cloud+.253*sediment+.178*grain+.102*grit+
                .043*dot+.165*bands+.0037*local*slope-.4*hair-.192*pit+.083*salt)
        yield diffuse,relief*scale**.7,167+29*occlude-66*runoff+17*grit+28*moss+13*salt,5,0


def install(path,name):
    for suffix in ('','_normal','_finish'):
        filename='keep_march_'+name+suffix+'.png'
        shutil.copyfile(Path(__file__).with_name(filename),path/filename)


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('march_stone',rubble(1280),1280)
