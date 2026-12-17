"""Outer coast, interrupted arcades and the lower castle terraces."""
from math import cos, sin, pi, tau

from seawall_needles import sea_arch, sea_halfarc, sea_headland, sea_pin, sea_turret
from seawall_ships import sea_chain, sea_line, sea_torn


def sea_break(m,span,rise,extent):
    """The detached spring of a flying buttress, after the crown fell into the water."""
    if span<6:
        m.block((0,.318,0),(1.892,.806,1.914),taper=.861)
        m=m.frame((0,.713,0))
    # The main rib is a stub pointing out from the support at the origin.
    for width,r,z in ((1.317,span,-.023),(.42,span-.224,.012),(.38,span+1.172,-.012)):
        for i in range(extent):
            u,v=i/13,(i+(.761 if i==extent-1 else .982))/13
            pieces=[]
            for rad,t in ((r,u),(r+width,u),(r+width,v),(r,v)):
                x,y=sea_halfarc(rad,rise+rad-span,t)
                pieces.append((span-x,y))
            thick=(1.61 if width>1 else 2.01)*.5
            def side(z):
                return [(x,y,z) for x,y in reversed(pieces)]
            m.hull(side(z-thick),side(z+thick))
    x0,y0=sea_halfarc(span,rise,(extent-.6)/13)
    for i in range(4):
        t=i*.21
        x,y=sea_halfarc(span+1.14,rise+1.14,extent*t/13)
        sea_pin(m,span-x,y,0,.532,2.1-.341*i,.344)
    # A short apron of lesser stone falls away over the missing span.
    m.block((span-x0-.22,y0-.24,.41),(.56,.67,.91),taper=.573,shift=(.194,-.21))


def sea_fly(m,span,rise):
    """A bridge spring with an open roundel in its middle third."""
    for z in (-.71,.71):
        sea_arch(m,(0,0,z),span,rise,.669,.516,stones=10,seam=.023)
    sea_arch(m,(0,0,0),span+.44,rise+.417,1.176,2.33,stones=10,seam=.018)
    for sign in (-1,1):
        m.block((sign*span,2.63,0),(1.39,5.46,2.328),taper=.634)
        sea_pin(m,sign*span,5.17,0,.927,4.31,.372)
        m.ring((sign*(span-.99),5.24,0),.868,.868,.216,n=14,sides=5)
    m.block((0,rise+.96,0),(1.597,1.972,2.478),taper=.734)
    sea_pin(m,0,rise+1.806,0,.674,3.643,.418)


def sea_gantry(m):
    """The arms of a dockside crane reach out beyond its landing."""
    for sign in (-1,1):
        for z in (-1.573,1.573):
            m.bar((sign*2,-8,z),(sign*1.41,6.287,z*.68),.342,.381,'keel')
            m.bar((sign*2,-3,z),(-sign*1.41,4.412,z*.68),.149,.266,'board')
        m.bar((-2.123,.133,sign*1.488),(2.123,.133,sign*1.488),.28,.431,'spar')
    for i in range(13):
        x=-2.103+.35*i
        m.bar((x,.412,-1.96),(x,.412,1.96),.339,.133,'strake')
    m.bar((0,.318,0),(0,10.96,0),.626,.77,'spar')
    m.bar((2.57,6,0),(-9.85,8.52,0),.512,.629,'spar')
    m.bar((0,1.09,0),(-6.514,7.743,0),.423,.411,'rib')
    m.bar((-.3,6.232,0),(-3.2,4.445,0),.25,.285,'keel')
    for k in range(4):
        sea_line(m,(0,10.683+.071*k,0),(-9.51+.067*k,8.612,0),.097,.31+.06*k)
    sea_line(m,(0,10.534,0),(2.417,6.114,0),.093,.092)
    sea_chain(m,(-9.413,8.526,0),(-9.27,2.63,.69),.38,29)
    m.ring((-9.184,2.392,.754),.279,.384,.057,'iron',n=12,sides=5)
    sea_torn(m,(-7.93,8.22,0),(-5.586,7.717,0),1.986,646,breadths=12)
    for z in (-1.354,1.354):
        m.ring((0,3.81,z),2.412,2.412,.183,'rib',n=24,sides=5)
        for i in range(8):
            a=tau*i/8
            m.bar((0,3.81,z),(2.45*sin(a),3.81+2.45*cos(a),z),.132,.15,'strake')
    m.bar((0,3.81,-1.916),(0,3.81,1.916),.401,.41,'iron')


def sea_curtain(m):
    """Sloped curtain with deep embrasures and an open corbel table."""
    m.block((0,5,0),(27,27.7,10.5),taper=.897)
    m.block((0,19,0),(24.8,.519,9.934),taper=1.061)
    m.block((0,19.614,0),(26.42,.765,10.59))
    for sign in (-1,1):
        for i in range(8):
            x=-11.47+3.269*i
            m.block((x,4.26,sign*5.282),(1.085,20.782,3.173),taper=.502,
                    shift=(0,-.477*sign))
            m.block((x,15.46,sign*4.86),(.994,2.614,1.437),taper=.49)
            m.block((x,18.156,sign*4.795),(.391,1.522,.765),taper=2.037)
            m.block((x,20.715,sign*4.55),(1.67,1.56,1.363))
            if i%2:
                sea_pin(m,x,21.418,sign*4.55,.557,3.12,.114)


def sea_banks(yard,positions,*,outer=False):
    for x,y,z,k,a in positions:
        sea_headland(yard,(x,y,z),k,a,outer=outer)


def sea_terrace(yard,position,yaw=0):
    yard.set('sea_curtain','lime',position,sea_curtain,yaw=yaw)


def sea_causeway(yard):
    """Open sea to starboard, then a broken pier and a sheltered inland landing."""
    sea_banks(yard,[
        (-34,-7,-37,0,-.94),(-24,-5.7,-47,1,-1.26),(-14,-4.53,-58,3,.07),
        (18,-6.8,-41,2,1.43),(25,-4,-48,5,.34),
        (-17,-6.4,-87,2,-1.25),(22,-7.95,-91,1,1.58),
        (18,-4.79,-110,2,.61),(-14.3,-4.01,-113,2,-1.56),
        (-37,-17.61,-121,0,-1.19),(-17,-3.39,-132,2,-1.55),
        (42,-8.705,-130,1,.362),(32,-6.311,-138,1,1.761),
        (-18,-4.4,-150,1,-2.61),(12.48,-4.77,-159,2,1.572),
        (-36,-8.311,-176,0,.167),(-18,-1.8,-174,2,-1.68),
        (27,-9,-185,0,.41),(-23,-10.93,-200,0,-2.3),
        (4,-10.644,-216,0,1.338),(-29,-4.4,-219,0,.015),
        (36,-4.7,-227,0,-.116)])
    sea_banks(yard,[(-78,-4,-235,4,.335),
        (-69,-9,-191,0,-.838),(-77,-8,-124,4,.63),
        (94,-9,-163,4,.369),(68,-3.73,-140,1,1.692),
        (64,-5,-56,0,.282),(83,-12,-81,4,1.85),
        (-51,-6,16,0,-.813),(42,-8,57,1,1.816),
        (-11,-3,94,5,.571),(137,-5,-6,0,-.681),
        (-111,-9,21,4,.347),(-182,-13,-110,4,2.447)],outer=True)
    for p,k,a in (((-23,4,-202),0,-.26),((29,3,-185),2,.46),
                  ((16,7,-206),1,.21),((-48,6,-222),2,.08),
                  ((-25,8,-222),3,.25),((41,4,-228),3,-.153)):
        sea_turret(yard,p,k,a)
    sea_terrace(yard,(-20,4,-208),-.336)
    sea_terrace(yard,(19,3,-209),.427)
    sea_terrace(yard,(-36,4,-233),.176)
    sea_terrace(yard,(36,5,-241),-.247)
    for p,which in (((-4.8,10.809,-88),0),((5,10.809,-88),1),
                    ((-8.2,16.91,-123),2),((8.2,16.91,-123),3)):
        span=4.83 if which<2 else 8.15
        parts=(4,8,7,5)[which]
        yard.set('salt_break_'+str(which),'lime',p,sea_break,span,span*1.236,parts,
                 yaw=pi*(which%2),relief=.004)
    yard.set('lock_bridge','lime',(0,17.92,-178),sea_fly,5.11,7.18)
    yard.set('salt_winch','wreck',(-19.93,4.93,-50.83),sea_gantry,yaw=2.36)
    yard.set('salt_winch','wreck',(44.83,9.53,-133.518),sea_gantry,yaw=-1.52)
