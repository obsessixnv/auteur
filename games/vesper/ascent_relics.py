"""Small pieces of the watches on the walk, scattered among the ash."""
from math import cos, sin, tau
from random import Random

from oculus_mesh import Cast, around


def quadrant(m):
    """The fragment of an hour plate reading VII, with a loose foot."""
    with m.at(-.092,0,-.933,-.126):
        m.band([(.683,-.031,'iron'),(.694,.091,'bronze'),(.738,.099,'gold'),
                (.777,.078,'bronze'),(1.194,.077,'enamel'),
                (1.263,.132,'brass'),(1.356,.115,'patina'),
                (1.398,-.011,'bronze')],12,-.539,.726)
        for t in (-.539,.726):
            m.face([around(.693,t,-.031),around(1.393,t,-.031),
                    around(1.353,t,.115),around(.703,t,.092)][::1 if t>0 else -1],
                   'bronze')
        for k in range(8):
            with m.at(0,0,0,-.48+.148*k):
                m.box((0,.121,1.312),(.041,.032,.119),'brass')
        with m.at(0,0,0,.074):
            for x in (-.26,-.074):
                m.stroke([(x,.833),(-.156,1.128)],.039,.098,'ivory')
            for x in (.064,.233):
                m.stroke([(x,.829),(x,1.164)],.044,.097,'bone')
                for d in (.832,1.149):
                    m.stroke([(x-.043,d),(x+.043,d)],.022,.099,'gold')
    for x,z,d in ((.629,-.226,.93),(-.89,.01,-1.23)):
        with m.at(x,0,z,d):
            m.box((0,.034,0),(.137,.091,.336),'patina')
            m.box((.008,.099,.011),(.161,.056,.117),'bronze')


def chain(m):
    """Two broken chains with a clevis and the sheared steel pin."""
    for side in (-1,1):
        for i in range(6):
            x=side*(.183+i*.186)
            angle=.718*i+.822*side
            z=.246*sin(angle)
            with m.at(x,.031,z,-side*.676*cos(angle)):
                if i%2:
                    m.box((0,.054,0),(.249,.102,.049),'bronze')
                    m.box((0,.115,0),(.196,.031,.047),'brass')
                else:
                    for d in (-1,1):
                        m.box((0,0,d*.07),(.267,.069,.061),'iron')
                        m.box((d*.106,0,0),(.053,.069,.112),'patina')
    m.pipe((-.097,.097,-.389),(.336,.083,-.264),.089,'bronze',8)
    m.pipe((.218,.085,-.301),(.302,.084,-.278),.132,'brass',8)


def oath(m):
    """Torn silk pinned down under a beaten copper shield."""
    for x in (-.316,.099):
        m.box((x,.035,0),(.219,.071,.671),'iron')
    def fold(i,j):
        x=-.496+.117*i
        z=-.244+.118*j
        p=.013*sin(i*1.77+j*.413)
        y=.071+(.88+.56*cos(i*1.82+j*.437))*max(0,.097-.213*abs(z))
        return x+p,y,z+p
    for i in range(9):
        for j in range(4 if i%4 else 3):
            a,b,c,d=fold(i,j),fold(i+1,j),fold(i+1,j+1),fold(i,j+1)
            mat='brass' if j==0 else 'wine'
            m.face([a,d,c],mat)
            m.face([a,c,b],mat)
    with m.at(-.729,0,.212,.629):
        m.lathe(0,0,[(-.056,.312,'iron'),(.066,.299,'bronze'),
                     (.088,.249,'brass'),(.117,.19,'patina'),(.136,.071,'gold')])
        m.flatdisk(0,0,.048,.149,'iron',8)


def cog(m):
    """A small pinion missing a pair of teeth."""
    m.band([(.296,-.022,'iron'),(.293,.102,'patina'),(.319,.116,'brass'),
            (.372,.094,'bronze'),(.38,.022,'iron')],24,0,tau)
    for i in range(18):
        with m.at(0,0,0,i*tau/18):
            if i not in (2,3,8):
                m.box((0,.051,.412),(.086,.076,.133),'iron' if i%3 else 'brass')
            if i%3==0:
                m.box((0,.055,.184),(.076,.097,.241),'patina')
    m.lathe(0,0,[(-.031,.127,'bronze'),(.098,.117,'patina'),
                 (.136,.087,'brass'),(.173,.057,'iron')])
    for i in range(4):
        x=.791+.252*cos(9.1*i)
        z=.342*sin(.423+i*9.67)
        with m.at(x,0,z,i*.826):
            m.box((0,.046,0),(.091,.088,.172),'bronze')


def salvage(kind):
    """Keep the broken instruments low enough for the pilgrim to step over."""
    m=Cast()
    (quadrant,chain,oath,cog)[kind](m)
    rng=Random(3381+kind)
    for i in range(22):
        x=rng.uniform(-1.716,1.716)
        z=rng.uniform(-.476,.511)
        if abs(x)<.628 and abs(z)<.342:
            continue
        r=rng.uniform(.058,.17)
        with m.at(x,.007,z,i*3.721):
            m.lathe(0,0,[(-.127,r,'iron'),(.023,r,'nero'),
                    (.044+r*.589,r*.691,('bone','nero','slate','bronze')[i%4])],
                    3+i%3)
    return m


def chaff(kind):
    m=Cast()
    rng=Random(3827+kind)
    for i in range(37):
        x=rng.uniform(-1.633,1.691)
        z=rng.uniform(-.194,.243)
        with m.at(x,.002,z,17.119*i):
            w=rng.uniform(.026,.106)
            if i%7==0:
                # The copper jacks still run through the washers.
                m.lathe(0,0,[(-.031,w,'iron'),(.052,w*.881,'bronze'),
                        (.087,w*.4,'brass')],5)
            else:
                tone=('bronze','slate','nero','wine','bone')[i%5]
                m.face([(-.61*w,.005,-w),(-w,.018,w),(.764*w,.041,w),
                        (w,.007,-.891*w)],tone)
    return m
