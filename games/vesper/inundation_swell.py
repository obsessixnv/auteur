"""Rain on the flooded court. A flowing normal and finish map over a shallow swell."""
from math import cos, exp, hypot, sin, sqrt, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from sea import field
from keep_mesh import Mason

LEVEL=-1.935
PERIOD=86
WAVES=((2,3,.009,1.083),(-4,7,.009,2.77),(1,12,.006,.178),
       (6,-3,.004,1.435),(-8,2,.003,1.163),(7,8,.003,.48))


def bake():
    """Dark tidal water, driven rain and the broken flecks at the head of a ripple."""
    n=1024
    rng=Random(1703)
    gust,curl,chop,ripple,tips,foam=[field(rng,a,b) for a,b in (
        (6,7),(9,14),(11,34),(24,87),(69,173),(99,219))]
    height=[0.]*(n*n)
    for k in range(193):
        radius=rng.uniform(6.11,27.773)
        x,z=rng.random()*n,rng.random()*n
        edge=int(radius+13)
        strength=rng.uniform(.09,.25)
        skew=rng.uniform(.84,1.121)
        drift=rng.uniform(0,tau)
        for j in range(int(z)-edge,int(z)+edge):
            for i in range(int(x)-edge,int(x)+edge):
                d=hypot((i-x)*skew,j-z)-radius
                if abs(d)<9.7:
                    amp=.74+.26*sin((i-x)*.293+(j-z)*.08+drift)
                    height[j%n*n+i%n]+=strength*amp*sin(d*.934)*exp(-d*d*.041)
    samples=[]
    for i in range(n*n):
        x,z=i%n/n,i//n/n
        g=gust(x,z)
        c=curl(x,z)
        a=chop(x+.014*c,z+.011*g)
        b=ripple(x-.012*c,z+.008*a)
        d=tips(x-.003*b,z+.003*c)
        f=foam(x+.006*a,z-.004*b)
        noise=rng.uniform(-1,1)
        tide=sin(28*tau*z-7*tau*x+2.277*g+1.957*c+1.039*a)
        run=sin(17*tau*x+16*tau*z+2.157*c+1.73*b)
        front=.5+.5*run
        rain=height[i]
        height[i]+=.366*c+.351*a+.179*b+.093*d+.04*f+.008*noise
        height[i]+=(.107+.163*front)*tide+.089*run
        wet=.419*g+.731*a+.411*b+.549*d+.197*f+.168*noise+.376*tide+.15*c
        spray=min(1.,max(0.,2.8*(wet-1.511)))
        samples.append((g,noise,spray,rain,front))
    colour,normal,finish=bytearray(),bytearray(),bytearray()
    for i,(g,noise,spray,rain,front) in enumerate(samples):
        x=i%n
        q=.779+.237*g
        a=q*(height[i-1 if x else i+n-1]-height[i+1 if x<n-1 else i-n+1])
        b=q*(height[(i+n)%len(height)]-height[i-n])
        inv=126/sqrt(1+a*a+b*b)
        normal.extend((128+round(a*inv),128+round(b*inv),round(128+inv)))
        tone=round(8*g+9*height[i]+3*noise+spray*119+41*rain+3*front)
        colour.extend((max(2,23+tone),52+tone,56+tone))
        finish.extend((0,round(77+9*g+5*noise+91*spray+8*front),round(91-82*spray)))
    for ext,raw in (('',colour),('_normal',normal),('_finish',finish)):
        art.png('inundation_rain'+ext,n,n,(raw[i:i+3*n] for i in range(0,len(raw),3*n)))


def sheet():
    """The water stays 3–10 cm above the low paving, even under a trough."""
    n=30
    def vertex(i,j):
        x,z=i/n,j/n
        h=dx=dz=0
        for a,b,peak,lag in WAVES:
            arg=tau*(x*a+z*b)+lag
            h+=peak*sin(arg)
            speed=peak*cos(arg)*tau/PERIOD
            dx+=a*speed
            dz+=b*speed
        return (((x-.5)*PERIOD,h,(z-.5)*PERIOD),
                (9*x+z,9*z-x),art.unit((-dx,1,-dz)))
    m=Mason()
    m.sheet='inundation_rain'
    m.mesh=art.Mesh(m.sheet)
    grid=[[vertex(i,j) for i in range(n+1)] for j in range(n+1)]
    for j in range(n):
        for i in range(n):
            pos,uv,normals=zip(grid[j+1][i],grid[j+1][i+1],grid[j][i+1],grid[j][i])
            m.mesh.face(pos,uv=uv,normals=normals)
    return m


def place(s):
    k=s.keep
    art.MODELS=k.models
    for ext in ('','_normal','_finish'):
        name='inundation_rain'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(name),k.models/name)
    for j in (-1,0,1):
        for i in (-1,0,1):
            ident=k._emit((PERIOD*i,LEVEL,62+PERIOD*j,0),(0,0,0),'flood_water',sheet)
            s.lines.append(f'{ident}.flow -.008 .019')


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    bake()
