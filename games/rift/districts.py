"""Cooling field, pressure ribs and a failing exhaust stack. Distances in metres."""
from math import cos, sin, tau

from foundry import Fabricator, ZINC, TAR, WALL, PIPE, LAMP, IRON, PAINT, RUST, RED, STRIPES, beacon


def cooler(art):
    m=Fabricator(art)
    # Cooling tower waist and the alternating bands of a painted aviation rim.
    p=(0,0,0)
    r=9
    for y,radius,tile in [(3,8.85,TAR),(4,8.7,IRON),(5,8.15,WALL),(8,7.5,ZINC),
                          (13,6.45,WALL),(18,5.91,ZINC),(23,5.7,ZINC),
                          (26,5.84,WALL),(27.5,6.13,PAINT),(29,6.45,ZINC),
                          (30.4,6.8,PAINT),(30.75,6.8,LAMP),(31.25,6.85,TAR)]:
        q=(0,y,0)
        m.pipe(p,q,r,tile,32,taper=radius/r,panels=8)
        p,r=q,radius
    for i in range(24):
        a=tau*i/24
        def rim(y,r,b=a):
            return (r*sin(b),y,r*cos(b))
        top=rim(31.25,6.55)
        m.bar(p,top,.18,TAR)
        if i%3==0:
            beacon(m,top)
        base=rim(0,9.12)
        m.bar((0,0,0),base,.3,IRON)
        m.bar(base,rim(4,8.96,a+.26),.31,IRON)
        m.bar(base,rim(4,8.96,a-.26),.24,RUST)
        if i%4==0:
            m.line([base,rim(4,8.96),rim(13,6.74),rim(23,5.95),rim(29,6.67),top],.14,PIPE)
    m.export('cooler','Ribbed hyperboloid cooling tower with aviation lights')


def rib(art):
    m=Fabricator(art)
    for side in (-1,1):
        for z in (-.92,.92):
            path=[(0,16,z),(6*side,16,z),(10.9*side,10.6,z),(10.9*side,.18,z)]
            for a,b in zip(path,path[1:]):
                m.bar(a,b,1.24,IRON,1.3)
                m.bar(a,b,.72,PAINT,1.36)
                m.bar(a,b,.15,LAMP,1.42)
            for x,y,_ in path:
                if side<0 and x==0: continue
                m.bar((x,y,z),(x,y,0),1.5,TAR)
            for y in (1,4,7,10):
                p=(10.9*side,y,z)
                m.bar(path[3],p,1.4+y*.005,RUST,1.14)
                m.bar(p,(9.96*side,y,z),.7,STRIPES)
                m.bar((9.96*side,y,z),(9.96*side,y+.65,z),.34,RED)
    m.export('rib','Braced spillway arch with illuminated clearance line')


def vent(art):
    m=Fabricator(art)
    p=(0,-6,0)
    for y,r,tile in [(-3,.74,TAR),(-2.87,.88,RED),(-.7,.74,PIPE),(-.5,.9,IRON),
                     (-.25,.78,STRIPES),(-.15,.84,TAR),(0,.7,LAMP)]:
        q=(0,y,0)
        m.pipe(p,q,r,tile,16,panels=4)
        p=q
    m.export('vent','Ruptured drain above the tidal channel')


def build(art):
    cooler(art)
    rib(art)
    vent(art)


def populate(place):
    for i,(side,d,base) in enumerate([(-1,46,-7),(1,132,0),(1,169,-4),(-1,199,4),
            (-1,244,-8),(1,273,-3),(-1,466,-7),(1,555,0),(-1,942,-1),(1,1060,3)]):
        place(900+i,'cooler',side*21,base,d)
    for i,d in enumerate([262,278,436,451,721,742,764,868,906,950,998,1043]):
        place(920+i,'rib',0,0,d)
    for i,d in enumerate([54,156,204,256,443,461,528,609,705,784,855,925,975,1011,1048]):
        place(940+i,'vent',(-1 if i%2 else 1)*10.33,2+i%4,d)
