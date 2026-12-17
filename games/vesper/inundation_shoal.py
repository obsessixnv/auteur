"""Reeded pilasters, weighted chains and the high-water marks of broken arches."""
from math import pi
from random import Random

from inundation_copper import bezel
from inundation_growth import folded


def sprig(m,rng,x,h,z):
    for i in range(7):
        a,b=rng.uniform(-.116,.116),rng.uniform(-.088,.088)
        w=rng.uniform(.016,.043)
        tip=(x+a*1.713,h+rng.uniform(.112,.341),z+.11+b*1.573)
        folded(m,(x+a-w,h-.033,z+b),(x+a+w,h-.03,z+b+.012),tip,
               rng.choice(('moss','moss','shadow','wood')))


def drips(m,rng,width,h,z):
    """Dead moss strings break into thin tips at the weathered bottom course."""
    for i in range(8):
        x=rng.uniform(-width,width)
        k=rng.uniform(.061,.177)
        length=rng.uniform(.203,.711)
        folded(m,(x-k,h+.026,z-.046),(x+k,h+.024,z-.027),
                (x+.071,h-length,z+.037),rng.choice(('moss','moss','wood')))


def cleat(m,variant):
    """An old fishing anchor rests on the blind sill of the high quay."""
    y=4.449
    for s in (-1,1):
        m.span((0,y-.463,1.161),(s*.261,y-.268,1.169),.057,.05,'copper')
        m.face([(s*.137,y-.28,1.187),(s*.321,y-.156,1.19),
                (s*.333,y-.339,1.191)][::-s],'gold')
    m.box((0,y+.021,1.153),(.097,.941,.083),'lead')
    m.box((0,y+.289,1.18),(.546,.067,.067),'gold')
    bezel(m,0,y+.537,[(.153,1.121,'iron'),(.132,1.232,'gold'),
           (.079,1.233,'copper'),(.076,1.133,'lead')],10)
    for k in range(2 if variant=='slip' else 6):
        m.box((0,y-.559-k*.141,1.188),(.077,.037,.023),'copper')


def rod(m):
    """An iron rod slides between two saddles to mark the advancing tide."""
    m.box((0,4.223,1.127),(.267,2.966,.076),'lead')
    for s in (-1,1):
        m.box((s*.157,4.331,1.166),(.046,3.126,.067),'copper')
    for i in range(17):
        h=3.117+i*.141
        m.box((-.037 if i%4 else 0,h,1.181),(.111 if i%4 else .244,.026,.057),'ivory')
    m.lathe(0,1.147,[(5.71,.078,'gold'),(5.831,.207,'stone'),
            (5.897,.187,'copper'),(6.139,.028,'lead')],6)


def helix(m,rng):
    """Late winter has stripped the dark creeping stems on the old pier."""
    for run in range(2):
        u=rng.choice((-1,1))
        x0=u*rng.uniform(.071,.33)
        y0=rng.uniform(6.729,7.438)
        z0=1.28
        for i in range(rng.randint(7,14)):
            h=y0-rng.uniform(.216,.47)
            x=x0+rng.uniform(-.091,.081)
            z=z0+rng.uniform(-.063,.043)
            w=.041 if i<4 else .028
            # A tapering vine pressed into the stone.
            m.face([(x-w,h,z),(x+w,h,z),(x0+w,y0,z0),(x0-w,y0,z0)],'wood')
            a=-1 if i%2 else 1
            r=rng.uniform(.107,.288)
            tip=(x+a*r,h-.126,z+.061)
            folded(m,(x0,h+.016,z+.014),(x,h-.174,z+.037),tip,
                   'moss' if i%4 else 'shadow')
            folded(m,(x0,h+.016,z+.015),(x+a*.351*r,h+.053,z+.066),tip,'moss')
            x0,y0,z0=x,h,z


def fettle(m,variant,ruin):
    rng=Random(311 if ruin else 67+sum(map(ord,variant)))
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            if i==0:
                if variant in ('tide','lock'):
                    rod(m)
                else:
                    cleat(m,variant)
            for x in (-.471,.471):
                m.span((x*.761,6.241,1.067),(0,6.991,1.056),.104,.126,'shadow')
            m.box((0,7.161,1.064),(.726,.121,.169),'moss')
            if i!=2 and variant!='high':
                drips(m,rng,.493,.568,1.518)
                sprig(m,rng,.143,.849,1.182)
            if variant!='high' and (ruin and i==0 or variant=='tide' and i==1):
                helix(m,rng)
            if i==0:
                drips(m,rng,.719,8.094,1.413)
                for x in (-.697,.697):
                    m.box((x,2.257,.838),(.482,.17,.442),'copper')
    if not ruin:
        for i in range(4):
            with m.at(0,0,0,i*pi/2):
                m.pane(0,1.017,8.773,.281,9.341,9.749,'black',3)
                for x in (-.317,.317):
                    m.box((x,9.277,1.036),(.074,1.14,.074),'iron')
                if i%2:
                    m.span((0,9.974,1.062),(0,9.788,1.558),.226,.244,'stone')
                    m.box((0,9.813,1.563),(.157,.088,.033),'black')


def buried():
    """Only the heads and a few leaves of these piers are clear of the flood."""
    from keep_march_patina import Patina
    m=Patina()
    m.lathe(0,0,[(.713,1.191,'shadow'),(7.493,1.166,'moss'),
               (7.734,1.421,'shadow'),(8.113,1.456,'stone'),
               (8.267,1.579,'moss'),(8.726,1.617,'stone')])
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            m.lathe(.754,.798,[(1.099,.418,'moss'),(6.512,.231,'stone'),
                    (6.667,.313,'moss'),(7.242,.216,'stone'),
                    (7.861,.434,'stone'),(8.314,.462,'shadow')],6)
            m.box((.364,8.613,.31),(.716,.944,.923),'moss')
            m.box((.112,8.783,.654),(.373,.967,.614),'shadow')
    return m
