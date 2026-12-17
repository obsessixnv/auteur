"""One signal tower survives. The matching copper dome came down in the storm."""
from math import cos, pi, tau
from random import Random

from keep_march_clock import FACE, FRONT, lancets, reveal
from keep_march_foundry import treadmill
from keep_march_patina import Patina
from keep_march_ranges import window
from keep_march_stone import Ashlar
from keep_mesh import fleche, radial
from inundation_shoal import drips


def foot():
    """Two lines of ashlar surround a sunken core of narrow lancets."""
    m=Ashlar()
    radius=FACE/cos(pi/8)
    m.lathe(0,0,[(-6.172,4.987,''),(.819,4.729,''),(1.261,radius,''),
               (6.449,radius,'')])
    m.lathe(0,0,[(6.417,3.813,''),(19.8,3.813,'')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            if i in (0,1,2,6,7):
                reveal(m,FACE,FRONT,6.449,1.243,13.418,15.872,19.8)
            else:
                m.face([(-FRONT,6.437,FACE),(FRONT,6.437,FACE),
                        (FRONT,19.8,FACE),(-FRONT,19.8,FACE)])
        with m.at(0,0,0,tau*(i+.5)/8):
            for h,w,d,z in ((1.914,1.179,13.661,4.771),(9.311,1.071,2.139,4.614),
                            (12.887,.768,6.841,4.439),(16.513,.573,5.972,4.427)):
                m.box((0,h,z),(w,d,1.232))
    m.lathe(0,0,[(18.226,4.386,''),(19.131,4.777,''),(19.801,4.855,'')])
    return m


def course(m,h,r):
    m.lathe(0,0,[(h-.307,r,'moss'),(h-.076,r+.229,'stone'),
            (h+.062,r+.263,'shadow'),(h+.151,r+.327,'ivory'),
            (h+.247,r+.193,'stone')],8,caps=False)


def storey():
    m=Patina()
    course(m,1.887,4.431)
    course(m,18.958,4.961)
    course(m,19.513,4.974)
    for i in range(8):
        if i not in (0,1,2,6,7):
            continue
        with m.at(0,0,0,i*pi/4):
            pair=(('moon','black'),('amber','red'),('black','amber'),
                  ('amber','black'),('amber','red'))[i if i<3 else i-3]
            lancets(m,pair)
            for x in (-.714,.714):
                window(m,x,2.829,4.119,.351,2.503,'black',1)
        with m.at(0,0,0,(i+.5)*pi/4):
            for j,h in enumerate((2.151,6.438,8.739,13.913,15.981,18.881)):
                m.box((0,h,4.915),(1.133-j*.062,.149,.813),'moss')
                m.box((0,h+.147,4.933),(1.07-j*.062,.146,.871),'stone')
            m.lathe(0,5.156,[(.637,.376,'moss'),(2.395,.357,'stone'),
                    (3.344,.382,'shadow'),(3.47,.292,'ivory'),(8.945,.217,'stone'),
                    (9.119,.28,'stone'),(9.543,.224,'shadow'),(14.03,.187,'stone'),
                    (14.224,.216,'gold'),(14.611,.119,'shadow')],6)
    return m


def drum():
    m=Ashlar()
    m.lathe(0,0,[(-.323,4.497,''),(.842,4.317,''),(7.412,4.28,'')])
    return m


def signal():
    m=Patina()
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            if i in (0,1,2,6,7):
                window(m,0,1.419,4.038,.916,4.828,'amber' if i%2 else 'red',2)
            for side in (-1,1):
                m.box((side*1.468,3.522,4.043),(.231,6.49,.348),'stone')
                m.box((side*1.461,6.217,4.079),(.437,.412,.631),'lead')
        with m.at(0,0,0,tau*(i+.5)/8):
            m.lathe(0,4.337,[(0,.536,'moss'),(1.397,.516,'ivory'),(5.802,.431,'stone'),
                    (6.129,.593,'shadow'),(7.713,.574,'stone'),
                    (7.894,.753,'ivory')],7)
            fleche(m,0,7.828,4.421,.898,6.81 if i%3 else 4.977,'slate',6)
    course(m,.27,4.487)
    course(m,6.87,4.611)
    return m


def dome():
    """An ogee signal lantern rising from a steep wet skirt of green copper."""
    m=Patina()
    profile=[(-.119,4.619,'lead'),(.194,4.982,'stone'),(.419,5.342,'copper'),
       (.589,5.436,'gold'),(.852,5.172,'slate'),(1.966,4.258,'slate'),
       (2.928,4.247,'copper'),(3.571,4.57,'copper'),
       (4.442,4.691,'copper'),(5.137,4.582,'copper'),
       (6.449,4.018,'copper'),(7.362,3.284,'copper'),
       (8.612,2.115,'copper'),(9.64,1.359,'copper'),
       (10.073,1.361,'copper'),(10.347,1.811,'gold'),
       (10.689,1.813,'lead'),(10.884,1.627,'gold'),
       (13.213,1.376,'black'),(13.461,1.82,'stone')]
    m.lathe(0,0,profile,16)
    for i in range(16):
        a=tau*(i+.5)/16
        for (h,r,_),(y,q,_) in zip(profile[3:15],profile[4:16]):
            m.span(radial(0,0,h,r+.041,a),radial(0,0,y,q+.041,a),.077,.091,
                   'gold' if i%2 else 'lead')
    for i in range(8):
        with m.at(0,0,0,i*pi/4):
            window(m,0,11.027,1.518,.366,2.134,'amber' if i%3 else 'black',0)
            m.box((.58,12.068,1.352),(.217,2.523,.361),'iron')
    fleche(m,0,13.34,0,1.992,7.857,'slate')
    m.pipe((0,20.851,0),(0,23.041,0),.061,'copper',6)
    m.span((-.843,22.017,0),(.841,22.017,0),.076,.091,'gold')
    m.face([(.141,22.056,.022),(.733,22.113,.022),(.734,22.533,.017)],'cloth')
    return m


def shattered():
    """The winch on a sawn-off lantern serves the remaining lower walk."""
    m=Patina()
    rng=Random(25493)
    m.lathe(0,0,[(-.373,4.817,'moss'),(.219,4.971,'stone'),
            (.431,5.276,'lead'),(.651,5.159,'shadow'),(.714,4.931,'wood')])
    for i in range(8):
        with m.at(0,0,0,i*pi/4):
            height=(1.143,1.618,4.328,7.619,8.131,9.15,3.726,2.184)[i]
            m.box((0,.706+height*.5,4.101),(3.471,height,.717),'moss')
            for k in range(4):
                x=(k-1.5)*.823
                h=rng.uniform(.31,1.043)
                m.box((x,.706+height+.5*h,4.09),(.812,h,.731),'stone')
            if i>=2:
                m.span((1.667,.822,4.41),(1.019,height+1.236,3.48),.363,.424,'wood')
            if i in (2,3,4,5):
                window(m,0,1.182,4.526,.611,2.937,'black')
            if i in (0,1,6,7):
                drips(m,rng,1.147,.573,4.919)
    with m.at(.13,5.011,3.867):
        treadmill(m)
    m.box((.13,5.013,2.233),(5.283,.424,.614),'wood')
    m.box((.14,5.077,2.567),(.972,.787,.763),'lead')
    for s in (-1,1):
        m.span((s*2.283,2.892,3.892),(s*2.312,4.977,2.129),.243,.293,'wood')
        m.box((s*2.386,4.842,3.917),(.346,8.566,.463),'wood')
        m.span((s*2.397,1.117,2.141),(s*2.398,8.523,3.944),.361,.267,'wood')
        m.span((s*2.451,1.144,4.663),(s*2.4,8.548,3.926),.321,.227,'wood')
        m.span((s*2.427,8.663,3.914),(s*.261,11.841,8.213),.216,.277,'wood')
        m.span((s*2.428,8.911,3.814),(s*1.612,12.398,.426),.121,.119,'iron')
    m.box((.02,8.763,4.106),(5.926,.409,.47),'wood')
    m.box((.02,11.866,8.212),(1.232,.373,.492),'iron')
    m.span((.03,7.137,4.337),(.21,12.13,8.241),.116,.132,'iron')
    m.box((.164,7.817,8.482),(.118,8.581,.121),'lead')
    m.lathe(.164,8.482,[(2.231,.172,'lead'),(2.587,.433,'gold'),
            (3.373,.351,'amber'),(3.442,.529,'copper'),(3.847,.039,'iron')],8)
    m.span((-4.217,4.497,.121),(1.138,13.413,.886),.317,.392,'wood')
    m.span((1.138,13.413,.886),(4.196,4.43,.611),.173,.239,'lead')
    m.span((1.138,13.413,.886),(-1.417,9.386,-3.899),.252,.31,'wood')
    return m


def tower(s,place,side):
    x=side*11.029
    place(s,'retaining',foot,x,-2,-4.24)
    place(s,'retaining_trim',storey,x,-2,-4.24,glow=.81)
    if side<0:
        place(s,'copper_drum',drum,x,17.8,-4.24)
        place(s,'signal',signal,x,17.8,-4.24,glow=.85)
        place(s,'copper_dome',dome,x,25.2,-4.24,glow=1)
    else:
        place(s,'torn_roof',shattered,x,17.8,-4.24,glow=1)
