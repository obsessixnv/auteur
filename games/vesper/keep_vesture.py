"""Dyed and embroidered cloth for the processional walk and funeral standards."""
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_surface import clouds, maps


BOLT=1152


def knots(u,v):
    """Double seam of gilt thread over a narrow stripe of black wool."""
    if u>.941:
        return (84,27,24),.83 if u<.969 or u>.982 else .12,0
    if .621<u<.688:
        return (56,22,32),.918 if u<.634 or .657<u<.677 else .196,0
    phase=tau*9*v
    a,b=sin(phase),cos(phase)
    x=u-.808
    place=abs(x)-.096*abs(a)
    if abs(place)<.014:
        return (31,16,24),.91 if abs(place)<.009 else .54,0
    if abs(x)+.109*abs(b)<.041:
        return (54,18,24),.874 if abs(x)+.109*abs(b)>.021 else .219,0
    if abs(x)>.096*abs(a):
        if abs(abs(x)-.081)+.068*abs(a)<.026:
            return (34,23,29),.731,0
        if abs(abs(x)-.087-.022*abs(a))<.011 and abs(b)>.711:
            return (33,27,37),.42,.417
        return (45,39,47),.091,.161
    if abs(x)+.114*abs(b)<.077:
        return (73,22,26),.314 if abs(x)>.052 else .032,0
    return (35,23,27),.027,0


def figure(x,v,banner):
    u=abs(x)
    if u>.621:
        return knots(u,v)
    y=(v-.463)*3.397 if banner else (v-.5)*2.874
    d=hypot(u,y)
    angle=atan2(x,y)
    r=abs((angle*8/pi+1)%2-1)
    if banner:
        gold=0
        if .284<d<.327 or .409<d<.427 or .149<d<.166:
            gold=.956
        if .346<d<.591 and r<(.6-d)*1.574:
            gold=.891
        if .363<abs(y)<1.186 and u<.013:
            gold=.869
        if abs(abs(y)-.792)+u<.084 or abs(abs(y)-.936)+u<.043:
            gold=.977
        if d<.151:
            return (31,17,28),.92 if abs(x+.038)+abs(y)<.049 else .019,0
        if .187<d<.273 and abs(r-.476)<.187:
            gold=.573
        for sign in (-1,1):
            t=sign*y-.519
            if .031<t<.571:
                leaf=.544*sin(t*5.214)
                if abs(leaf-u)<.021 or abs(t-.291-.473*u)<.019:
                    gold=.954
                elif .19<t<.36 and abs(leaf-.231-u)<.017:
                    gold=.751
        if gold:return (112,22,28),gold,0
    else:
        # A low-contrast damask centre keeps the combat rings clear.
        if d<.523:
            gold=0
            if .466<d<.486 or .377<d<.392 or .138<d<.154:
                gold=.43
            elif .431<d<.509 and abs(r-.5)<.097:
                gold=.31
            elif .181<d<.362 and r<(.386-d)*2.37:
                gold=.307
            elif d<.124 and (u+.377*abs(y)<.042 or abs(y)+.377*u<.042):
                gold=.59
            return (87,18,29),gold,.12 if gold else .035
        if abs(abs(y)-.612)+.651*u<.096:
            return (64,19,23),.52 if abs(abs(y)-.612)+.651*u>.061 else .169,0
        if .603<abs(y)<1.331 and u<.014:
            return (59,21,32),.286,0
        if abs(y)>.57:
            t=(abs(y)-.573)*4.117
            leaf=sin(t)
            v1=abs(u-.362*leaf)
            if v1<.014:
                return (62,24,36),.284,.073
            if leaf>.15 and abs(u-.213-.281*leaf)<.017 and t<2.867:
                return (59,22,26),.318,.186
    # Rows of leaf-shaped lozenges are woven into the velvet field.
    a=abs((x*7)%2-1)
    b=abs((v*20)%2-1)
    if abs(a+b-1)<.083:
        return (124,29,33),.069,0
    if min(a+b,2-a-b)<.279:
        return (87,28,37),.091,.055
    return (103,19,31),0,0


def brocade():
    """The warp repeats after six metres. Worn gold exposes the silk below."""
    rng=Random(7081)
    fields=(clouds(rng,BOLT,k) for k in (3,9,38,127,374))
    for i,(bank,a,b,c,d) in enumerate(zip(*fields)):
        xx,yy=i%BOLT,i//BOLT
        banner=xx>=BOLT//2
        x=(xx%(BOLT//2)+.5)*4/BOLT-1
        v=(yy+.5)/BOLT
        fade=.52*a+.31*b+.33*c+.41*d
        wear=min(.91,max(0,fade-.139+.23*bank))
        fleck=rng.uniform(-1,1)
        fibre=3*cos(xx*pi)+5*sin(yy*pi*.5)+d*7+fleck*6
        hue,gold,jade=figure(x+.0034*c+.00171*d,v+.00074*c,banner)
        leaf=(222,162,69)
        braid=(41,99,87)
        shade=1.073+.169*fade-.46*wear+.121*bank+.073*a
        # The clergy used the centre of the web most, both going and returning.
        polished=(1-abs(x))*(.327+.27*bank+.313*a+.183*b) if not banner else 0
        shade+=.125*polished
        gold*=1-.841*wear
        gold*=1-.397*polished
        tone=tuple(((u*(1-jade)+g*jade)*(1-gold)+q*gold)*shade+fibre for u,g,q in zip(hue,braid,leaf))
        relief=.274*gold+.036*cos(pi*xx)+.023*sin(pi*yy*.5)+.058*fleck+.141*d+.079*a
        mask=gold*31 if banner else 4.1+gold*17
        yield tone,relief,192-69*gold+19*d-33*polished,101*gold,mask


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
    maps('brocade',brocade(),BOLT)
