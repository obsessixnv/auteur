"""Broken floor inlay, ruined choir furniture and the remains of a procession."""
from math import cos, pi, sin, tau
from random import Random

from inundation_copper import Carver
from inundation_ark import candle
from keep_mesh import radial


def medallion():
    """Only high spots in the once-flush stone dial show above the flood."""
    m=Carver()
    rng=Random(7944)
    for i in range(32):
        a,b=tau*(i+.022)/32,tau*(i+.989)/32
        h=rng.uniform(.064,.094)
        d=.739+.246*cos(i*.88)
        for u,v,dy,mat in ((.77,.976,-.019,'copper'),(1.944,2.117,0,'gold'),
                            (2.152,2.417,-.014,'stone'),(2.443,2.575,.007,'copper'),
                            (2.603,2.827,-.012,'moss')):
            if rng.random()<.196:
                continue
            m.face([radial(0,0,h+dy,r,t) for t,r in ((a,u),(a,v),(b,v),(b,u))],mat)
        def p(t,r):
            return radial(0,0,h-.006,r,t)
        if i%2==0 and i not in (0,10,26):
            m.face([p(a,.977),p((a+b)*.5,1.941),p(b,.977)],'stone')
            m.face([p(a,2.826),p((a+b)*.5,2.954+d*.649),p(b,2.826)],'shadow')
    return m


def step(length,slope):
    """Two bands of mosaics along the processional path, broken by the wash."""
    m=Carver()
    rng=Random(47191+length)
    for s in (-1,1):
        for i in range(length):
            a=i-length*.5
            z0,z1=a+.007,a+.986
            dry=bool(slope) or length==30
            h=.017 if dry else rng.uniform(.048,.09)
            def p(x,z,dh=0):
                return (s*x,h+z*slope/length+dh,z)
            mat='stone' if rng.random()<.613 else 'moss'
            if rng.random()<.928:
                m.face([p(2.119,z0),p(2.119,z1),p(2.276,z1),p(2.276,z0)][::s],mat)
            m.face([p(2.304,z0),p(2.304,z1),p(2.387,z1),p(2.387,z0)][::s],
                   'copper' if i%2 else 'gold')
            if rng.random()<.82:
                m.face([p(2.488,a+.199),p(2.488,a+.789),p(2.793,a+.5)][::s],'stone')
            if i%3==0:
                m.face([p(1.763,a+.209),p(1.702,a+.749),p(2.031,a+.609)][::s],'copper')
    return m


def bench(broken):
    """A portable choir stall, wrecked before the tide went out."""
    m=Carver()
    m.box((0,.445,0),(2.938,.127,.894),'boards')
    for s in (-1,1):
        x=s*1.418
        m.box((x,.439,0),(.103,.926,.924),'oak')
        m.box((x,.887,0),(.131,.128,.967),'gold')
        m.box((x,.166,0),(.167,.25,.993),'black')
        m.lathe(x,.366,[(.828,.117,'gold'),(.959,.124,'copper'),
                (1.049,.099,'oak'),(1.101,.039,'gold')],6)
    m.box((0,.216,-.296),(2.791,.159,.079),'black')
    m.box((0,.659,-.416),(2.886,.791,.144),'oak')
    m.box((0,1.113,-.42),(2.989,.157,.21),'black')
    for i in range(-4,5):
        x=.296*i
        if broken and i in (-4,-3,1,2):
            h=.369+.121*sin(i)
            m.span((x,.493,-.327),(x+.142,.512+h,-.411),.123,.091,'oak')
        else:
            m.box((x,.792,-.328),(.107,.595,.079),'copper' if i%2 else 'black')
    if broken:
        m.span((-1.247,.843,-.33),(.996,.071,.828),.178,.079,'boards')
        m.span((.908,.497,.224),(-1.183,.141,.571),.119,.067,'oak')
    else:
        for i in range(-2,3):
            candle(m,i*.106+1,.511,.071,.3+.106*cos(i*2))
        m.box((-.441,.592,.023),(.876,.163,.543),'crimson')
        m.box((-.441,.659,.023),(.918,.039,.614),'gold')
    return m


def remnants():
    """A broken capital, loose coping and blackened beams."""
    m=Carver()
    m.pipe((-1.322,.189,.126),(.574,.268,-.048),.341,'moss',8,tip=.259)
    m.pipe((-1.061,.193,.094),(-.924,.215,.085),.399,'stone',8)
    m.pipe((.37,.251,-.032),(.467,.263,-.05),.321,'gold',8)
    m.span((.746,.174,-.423),(1.142,.119,.479),.527,.236,'stone')
    m.span((1.139,.311,-.322),(1.386,.027,.257),.226,.466,'shadow')
    m.span((-.263,.436,-.343),(.022,.195,.508),.306,.203,'shadow')
    m.span((-1.134,.043,.642),(.679,.112,.522),.129,.098,'oak')
    for i in (-1,0,1):
        m.span((i*.467,.076,.544),(.469+i*.497,.127,.249),.054,.049,'copper')
    return m


def furnish(s,place):
    place(s,'dial',medallion,0,.956,109)
    for x,z in ((0,63),(-39,60),(39,60),(-40,25),(40,25),(0,25)):
        place(s,'dial',medallion,x,-2,z)
    for x,z,length,turn,grade in ((0,63,26,0,0),(0,42,16,0,0),(0,25,16,0,0),
                (0,113,30,0,0),(0,87,22,0,3),(0,10.5,13,0,-3),
                (-39,42,34,0,0),(39,42,34,0,0),
                (-20,60,38,pi/2,0),(20,60,38,pi/2,0),
                (-20,25,38,pi/2,0),(20,25,38,pi/2,0)):
        place(s,'inlay'+str(length),lambda:step(length,grade),x,s.elevation(x,z),z,turn)
    things={'pew':(lambda:bench(False),3.119,1.093,1.227),
            'boards':(lambda:bench(True),3.119,1.712,1.227),
            'fall':(remnants,3.257,1.581,.62)}
    for name,x,z,turn in (('pew',-10.59,112.939,1),('pew',-10.59,117.394,1),
                ('boards',10.368,107.762,-1),('fall',10.394,114.314,-1),
                ('fall',-6.012,126.348,2),('boards',-11.762,74.335,2),
                ('fall',-16.239,74.397,2),('pew',19.379,74.611,2),
                ('fall',-27.276,51.689,0),('boards',27.716,51.61,0),
                ('fall',-44.326,45.928,1),('boards',-44.268,37.597,1),
                ('pew',44.594,45.537,-1),('boards',44.297,41.641,-1),
                ('fall',33.734,37.834,1),('fall',-21.639,18.653,0),
                ('boards',24.718,18.632,0),('pew',15.818,32.589,2)):
        mesh,w,d,h=things[name]
        if turn%2:
            w,d=d,w
        place(s,name,mesh,x,s.elevation(x,z),z,turn*pi/2,1.458 if name=='pew' else 0)
        s.exclude(x,z,w,d,h)
