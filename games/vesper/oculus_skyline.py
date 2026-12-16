"""The far ring of clock houses, broken pinnacles and suspended masonry."""
from math import cos, pi, sin, sqrt, tau
from random import Random

from oculus_mesh import around, install
from oculus_rim import wheel
from oculus_mourners import banner


def canopy(m):
    """A twelve-metre pointed clock house, open to the sky on both sides."""
    for side in (-1,1):
        for x in (8.75,9.49):
            m.lathe(side*x,0,[(-18,.77,"nero"),(2,.76,"slate"),(2.23,.91,"bronze"),
                    (2.34,.84,"brass"),(2.66,.74,"patina"),(3.41,.57,"nero"),
                    (4.72,.44,"slate"),(5.1,.74,"brass"),(5.32,.56,"bronze"),
                    (8.93,.09,"patina"),(9.26,.15,"brass"),(10.49,.013,"iron")],8)
        m.box((side*9.102,-5.61,-1.31),(2.47,20.52,2.77),"nero")
        m.span((side*8.15,-3.18,-.9),(side*1.04,3.55,-.9),.63,.88,"iron")
        m.span((side*8.15,1.41,-1.92),(side*2.7,7.88,-1.92),.83,.6,"bronze")
        for j in range(3):
            m.box((side*9.16,2.02-j*2.4,.29),(2.13,.37,1.11),"slate")
            m.box((side*9.16,2.19-j*2.4,.37),(2.29,.109,1.29),"bone")
    m.arch(0,-5,8.04,2.79,13.07,
        [(0,-.55,"shadow"),(0,.1,"iron"),(.16,.27,"bronze"),(.29,.34,"brass"),
         (.48,.23,"patina"),(.582,.54,"nero"),(.79,.54,"bone"),
         (.93,.27,"slate"),(1.09,.27,"bronze"),(1.19,.47,"brass"),
         (1.33,.422,"iron"),(1.44,.09,"patina"),(1.47,-.6,"nero")],13)
    for x in (-.43,.43):
        m.box((x,-5.2,-1.74),(.89,17.4,1.12),"iron")
        m.box((x,-5.2,-1.09),(.22,17.57,.14),"patina")
    m.arch(0,11.31,1.26,11.91,14.01,[(0,.39,"shadow"),(0,.68,"iron"),
           (.15,.79,"gold"),(.292,.41,"bronze")],7)
    m.lathe(0,.23,[(14.24,.67,"bronze"),(14.71,.56,"brass"),(15.84,.216,"patina"),
            (16.15,.42,"gold"),(16.53,.1,"bronze"),(19.37,.024,"iron")],6)
    for side in (-1,1):
        m.span((side*.98,16.56,.23),(0,15.95,.23),.098,.104,"brass")
        for j in range(3):
            x=side*(3.34+2.01*j)
            y=12.02-1.64*j-(.97 if j==2 else 0)
            m.lathe(x,0,[(y-1.2,.35,"shadow"),(y+.08,.32,"slate"),(y+.3,.56,"bone"),
                    (y+.49,.36,"bronze"),(y+2.22,.072,"patina"),(y+2.61,.045,"brass")],6)
        # Little memorial seals at intervals along the sagging bronze stays.
        def stay(t):
            return side*9.39*t,16.23-7.11*t-5.22*t*(1-t),.174+.38*sin(pi*t)
        m.tube([stay(j/12)for j in range(13)],.042,"iron",5)
        for j in (2,4,5,8,11):
            x,y,z=stay(j/12)
            h=.28+.38*abs(sin(j*.7))
            m.box((x,y-.5*h,z),(.177,h,.034),"brass" if j%2 else "wine")
            m.box((x+.036,y-h-.012,z),(.044,.193,.011),"iron")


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


def spire(m,kind):
    # A distant silhouette keeps most of its carvings at the eaves.
    height=(13.29,21.14,10.33)[kind]
    width=(3.53,4.24,2.51)[kind]
    m.lathe(0,0,[(-43,width,"nero"),(-7.23,width,"slate"),(-6.96,width+.34,"bone"),
           (-6.77,width+.34,"nero"),(-6.5,width,"bronze"),(-.6,width,"nero"),
           (-.31,width+.47,"slate"),(0,width+.51,"iron"),(.221,width+.42,"brass"),
           (2.04,width*.76,"patina"),(2.147,width*.84,"iron"),
           (height,width*.083,"nero"),(height+.32,.37,"brass"),
           (height+.56,.12,"bronze"),(height+2.81,.057,"iron")],8)
    for i in range(8):
        if i%2==0:
            a=(i+.5)*tau/8
            m.span(around(width*.839,a,2.1),around(width*.084,a,height),.081,.109,"iron")
        with m.at(0,0,0,i*tau/8):
            z=width*cos(pi/8)+.014
            m.pane(0,z,-5.95,.54,-2.61,-1.31,"flame" if (i+kind)%3==0 else "shadow",3)
            m.box((0,-3.82,z+.071),(.084,4.25,.078),"iron")
            m.box((0,-3.45,z+.076),(1.2,.129,.114),"iron")
            if i%2==0:
                h=(6.1+kind*1.63) if i%4 else 4.55
                m.lathe(0,z,[(-.39,.76,"shadow"),(.24,.76,"slate"),(1.82,.47,"nero"),
                       (2.06,.68,"bone"),(h,.077,"iron"),(h+.43,.13,"brass")],5)


def clock_houses(s):
    # Each wheel looks radially inward. There is deliberately no tower
    # directly behind the Cantor or in the final ascending camera path.
    for i,(degrees,r,base) in enumerate((
        (149,39.6,-.58),(211,39.6,-1.81),(79,42.4,-3.62),
        (282,43.6,.38),(33,45.1,-.27),(321,42.3,-4.03),
    )):
        a=degrees*pi/180
        install(s,"housing",canopy,"Pointed bronze cage with pinions and a gilt weather vane",
                around(r,a,base),a+pi)
        install(s,"gear",lambda m:wheel(m,7.91),"A great frozen escapement with eight ribs",
                around(r-1.96,a,base+3.1),a+pi)
        for side in (-1,1):
            x,h,z=around(r-2.22,a,base+7.13)
            mark=(x-side*8.96*cos(a),h,z+side*8.96*sin(a))
            sign=side if i%2==0 else -side
            suffix="l" if sign<0 else "r"
            install(s,"pennant_"+suffix,lambda m:banner(m,sign),
                    "A torn wine-coloured hanging with a copper lancet",mark,a+pi)
    for degrees,depth,base,floors in (
            (128,42.18,-17.94,1),(232,44.22,-14.27,1),
            (57,44,-18.41,2),(302,43.1,-20.56,1),
            (99,43.34,-19.17,0),(265,40.13,-17.82,1)):
        a=degrees*pi/180
        s.keep.tower(*around(depth,a,base),a+pi,floors)
        for side in (-1,1):
            install(s,"flyer",gallery,"Paired flying buttress with crocketed landing pier",
                    around(depth-1.41,a,base+14.76),a+(pi if side==1 else 0))
    # The return view looks south along the axis of the last bell.
    # A single distant belfry anchors the skyline at the panorama join.
    s.keep.tower(-1.04,-12.1,49.05,pi,2)
    s.keep.turret(-9.45,-8.22,54.1,pi)
    s.keep.turret(6.88,-4.06,50.43,pi)
    # A distant district remains visible through the open clock works.
    # The spire tips step down on either side of the lunar disc.
    for sign in (-1,1):
        for j,(offset,r,top,kind) in enumerate((
                (.19,77,5.9,2),(.26,69,11.8,0),(.324,87,18.7,1),
                (.387,63,12.3,2),(.475,72,23.4,1),(.588,63,14.4,0),
                (.639,82,28.6,1),(.768,72,18.8,0))):
            a=pi+sign*(offset+.009*sin(j*6.02))
            h=top-(16.1,23.95,13.11)[kind]+2.69*cos(j*.74+sign*.91)
            install(s,"spire_"+str(kind),lambda m:spire(m,kind),
                    "Distant belfry and lead roof",around(r,a,h),a+pi,glow=(1.74,.65,.31))
    rng=Random(44147)
    for i in range(45):
        a=tau*(i+rng.uniform(-.29,.29))/45
        if abs(a-pi)<.27:continue
        kind=rng.randrange(3)
        r=rng.uniform(61.5,84.8)
        h=rng.uniform(-13.1,3.1)
        if i%5==1:h+=rng.uniform(6,23)
        if abs(a-pi)<.53:h-=10
        install(s,"spire_"+str(kind),lambda m:spire(m,kind),"Distant belfry and lead roof",
                around(r,a,h),a+pi,glow=(1.92,.76,.31))
