"""Dyed and embroidered cloth for the processional walk and funeral standards."""
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_surface import SIZE, noise, maps


def brocade():
    """Tile the walk down the warp. The second half of the bolt carries heraldry."""
    rng=Random(7081)
    for i,(a,b,c,d) in enumerate(noise(rng,SIZE)):
        xx,yy=i%SIZE,i//SIZE
        banner=xx>=SIZE//2
        x=(xx%(SIZE//2)+.5)*4/SIZE-1
        y=(yy+.5)/SIZE
        t=tau*y
        u=abs(x)
        fade=.52*a+.31*b+.33*c+.41*d
        wear=min(.91,max(0,fade-.139))
        fleck=rng.uniform(-1,1)
        fibre=3*cos(xx*pi)+6*sin(yy*pi*.5)+d*7+fleck*5
        hue=(131+27*b+18*a,27+7*b,35+11*c)
        silk=(210,149,71) if banner else (208,149,74)
        gold=0
        # Narrow paired lines, then a linked vine with alternating thorns.
        if .946<u<.979 or .688<u<.706 or .644<u<.654:
            gold=1
        elif .661<u<.93:
            hue=(47,25,29)
            v=sin(t*12)
            if abs(abs(u-.821)-.065*abs(v))<.014:
                gold=.85
            elif abs(u-.821)+.048*abs(cos(t*12))<.027:
                gold=.92
        elif u<.634:
            diamond=abs((x*6+y*17)%2-1)+abs((x*6-y*17)%2-1)
            if abs(diamond-1)<.083:
                gold=.17
            ry=(y-.453)*3.36 if banner else (y-.5)*2.95
            angle=atan2(x,ry)
            r=hypot(x,ry)
            ray=abs((angle*8/pi+1)%2-1)
            if banner:
                # A thorned corona enclosing the unlit face of the moon.
                if abs(r-.326)<.031 or abs(r-.432)<.012 or abs(r-.214)<.009:
                    gold=.98
                if .344<r<.6 and ray<(.6-r)*1.6:
                    gold=.95
                if .402<abs(ry)<1.056 and u<.018:
                    gold=.89
                if abs(abs(ry)-.887)+u<.079 or abs(abs(ry)-.708)+u<.057:
                    gold=.91
                if r<.19:
                    hue=(30,21,30)
                for dy in (-.81,.81):
                    if abs(abs(ry-dy)-u)<.026 and u<.143:
                        gold=.96
            else:
                if abs(r-.466)<.014 or abs(r-.435)<.012 or (.139<r<.45 and ray<.25):
                    gold=.23
                if abs(r-.221)<.014 or abs(r-.137)<.02:
                    gold=.34
                if .472<abs(ry)<1.16 and u<.011:
                    gold=.23
            if r>.301 and abs(abs(ry)-.41-.75*u)<.022:
                gold=.67 if banner else .22
        shade=.94+.168*fade-.41*wear
        gold*=1-wear
        tone=tuple((u*(1-gold)+g*gold)*shade+fibre for u,g in zip(hue,silk))
        relief=.246*gold+.039*cos(pi*xx)+.028*sin(pi*yy*.5)+.063*fleck+.121*d
        yield tone, relief, 201-63*gold+17*d, 83*gold, (gold*32 if banner else 3.8+gold*14)


class Cloth(Mason):
    def __init__(self):
        super().__init__()
        self.sheet='keep_brocade'
        self.mesh=art.Mesh(self.sheet)

    def export(self,name,desc):
        for suffix in ('','_normal','_finish'):
            file=self.sheet+suffix+'.png'
            shutil.copyfile(Path(__file__).with_name(file),art.MODELS/file)
        super().export(name,desc)


def carpet(length):
    m=Cloth()
    # Floor lies at zero. The web has a narrow raised selvedge on either side.
    steps=round(length*2.7)
    last=None
    for i in range(steps+1):
        z=length*(i/steps-.5)
        edge=2.141+(.014*sin(z*9)+.024*sin(z*3.1))*sin(pi*i/steps)
        section=[(-edge,.012),(-2.024,.017),(-1.48,.013),(1.48,.011),(2.024,.017),(edge,.012)]
        points=[(x,y,z) for x,y in section]
        coords=[(.251+.1139*x,i/steps*round(length/6)) for x,y in section]
        if last:
            p,uv=last
            for j in range(1,len(points)):
                m.mesh.face([p[j-1],points[j-1],points[j],p[j]],
                            uv=[uv[j-1],coords[j-1],coords[j],uv[j]])
        last=points,coords
    return m


def standard(seed):
    m=Cloth()
    rng=Random(275+seed)
    prev=None
    for j in range(22):
        u=j/21
        x=2.012*(u-.5)
        rag=rng.uniform(0,.179)+(rng.uniform(.24,.91) if j in (5,8,11,19) else 0)
        points=[]
        for i in range(11):
            v=i/10
            fold=.124*sin(x*14+.94*v)+.048*sin(22*x-3*v)+.245*v*v
            y= -v*6.831+(abs(x)*.731+rag)*v**3
            points.append((x+.094*sin(v*4+seed)*v,y,fold))
        if prev:
            for i in range(10):
                coords=[(.509+.482*q,r/10) for q,r in
                        (((j-1)/21,i),((j-1)/21,i+1),(u,i+1),(u,i))]
                patch=[prev[i],prev[i+1],points[i+1],points[i]]
                m.mesh.face(patch,uv=coords)
                m.mesh.face(patch[::-1],uv=coords[::-1])
        prev=points
    return m


def cornice():
    m=Mason()
    m.pipe((-1.355,.075,0),(1.355,.075,0),.074,'gold',8)
    for s in (-1,1):
        m.pipe((s*1.127,.075,0),(s*1.409,.075,0),.118,'gold',7,tip=.014)
    for j in range(6):
        x=j*.372-.914
        m.box((x,.03,0),(.085,.218,.153),'iron')
    return m


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('brocade',brocade())
