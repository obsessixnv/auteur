"""The far ring of clock houses, broken pinnacles and suspended masonry."""
from math import cos, pi, sin, sqrt, tau
from random import Random

from oculus_mesh import around, install
from keep_march_stone import install as prepare
from oculus_abbey import belfry
from oculus_frames import mount
from oculus_horizon import annex, distant
from oculus_instruments import INSTRUMENTS
from oculus_mourners import banner


def gallery(m):
    """A pair of flying buttresses carry a higher colonnade above the roof."""
    for j in range(2):
        spring=3.0*j
        prior=None
        for i in range(15):
            a=i*pi/28
            def arc(t):
                return (8.4+t)*sin(a),spring+.75+(7.51+t)*cos(a)
            ring=[(*arc(y),z)for y,z in ((-.37,-.73),(-.37,.728),(-.21,.804),
                  (.09,.804),(.18,.923),(.36,.923),(.447,.691),(.447,-.694),
                  (.36,-.923),(.18,-.923),(.09,-.804),(-.21,-.804))]
            if prior:
                for k in range(len(ring)):
                    mat="bone" if k in (3,6,10) else "slate" if i%3 else "nero"
                    m.face([prior[k-1],ring[k-1],ring[k],prior[k]],mat)
            prior=ring
    for j in range(8):
        x=j*1.023
        y=.75+7.51*sqrt(1-(x/8.4)**2)
        m.lathe(x,0,[(y,.214,"nero"),(y+.52,.242,"slate"),(y+.728,.146,"bone"),
                (y+2.33,.136,"slate"),(y+2.51,.246,"bronze"),(y+2.94,.26,"nero")],6)
    m.box((8.3,-4.4,0),(2.22,15.35,2.42),"nero")
    m.lathe(8.33,0,[(1.61,1.14,"slate"),(2.44,1.35,"bone"),(2.83,1.07,"bronze"),
            (4.17,.82,"slate"),(4.44,1.03,"bone"),(4.9,.83,"iron"),
            (7.51,.13,"patina"),(7.84,.26,"brass"),(9.9,.05,"iron")],8)


def clock_houses(s):
    prepare(s.keep.models,'stone')
    prepare(s.keep.models,'patina')
    # Each wheel looks radially inward. There is deliberately no tower
    # directly behind the Cantor or in the final ascending camera path.
    for i,(degrees,r,base) in enumerate((
        (149,39.6,-.58),(211,39.6,-1.81),(79,42.4,-3.62),
        (282,43.6,.38),(33,45.1,-.27),(321,42.3,-4.03),
    )):
        a=degrees*pi/180
        mount(s,i,around(r,a,base),a+pi)
        face=INSTRUMENTS[i]
        install(s,face.__name__,face,face.__doc__,around(r-1.96,a,base+3.1),a+pi)
        for side in (-1,1):
            x,h,z=around(r-2.22,a,base+7.13)
            mark=(x-side*8.96*cos(a),h,z+side*8.96*sin(a))
            sign=side if i%2==0 else -side
            suffix="l" if sign<0 else "r"
            install(s,"pennant_"+suffix,lambda m:banner(m,sign),
                    "A torn wine-coloured hanging with a copper lancet",mark,a+pi)
    for i,(degrees,depth,base,floors) in enumerate((
            (128,42.18,-17.94,1),(232,44.22,-14.27,1),
            (57,44,-18.41,2),(302,43.1,-20.56,1),
            (99,43.34,-19.17,0),(265,40.13,-17.82,1))):
        a=degrees*pi/180
        belfry(s,(*around(depth,a,base),a+pi),i,floors)
        for side in (-1,1):
            install(s,"flyer",gallery,"Paired flying buttress with crocketed landing pier",
                    around(depth-1.41,a,base+14.76),a+(pi if side==1 else 0))
    # The return view looks south along the axis of the last bell.
    # A single distant belfry anchors the skyline at the panorama join.
    belfry(s,(-1.04,-12.1,49.05,pi),6,2)
    annex(s,-9.45,-8.22,54.1,1)
    annex(s,6.88,-4.06,50.43,-1)
    # A distant district remains visible through the open clock works.
    # The spire tips step down on either side of the lunar disc.
    for sign in (-1,1):
        for j,(offset,r,top,kind) in enumerate((
                (.19,77,5.9,2),(.26,69,11.8,0),(.324,87,18.7,1),
                (.387,63,12.3,2),(.475,72,23.4,1),(.588,63,14.4,0),
                (.639,82,28.6,1),(.768,72,18.8,0))):
            a=pi+sign*(offset+.009*sin(j*6.02))
            h=top-(16.1,23.95,13.11)[kind]+2.69*cos(j*.74+sign*.91)
            distant(s,around(r,a,h),a+pi,kind,j+sign,(1.74,.65,.31))
    rng=Random(44147)
    for i in range(45):
        a=tau*(i+rng.uniform(-.29,.29))/45
        if abs(a-pi)<.27:continue
        kind=rng.randrange(3)
        r=rng.uniform(61.5,84.8)
        h=rng.uniform(-13.1,3.1)
        if i%5==1:h+=rng.uniform(6,23)
        if abs(a-pi)<.53:h-=10
        distant(s,around(r,a,h),a+pi,kind,i,(1.92,.76,.31))
