"""Two toll galleries above the old plague ward. The eastern roof is open."""
from math import cos, pi, sin, tau
from random import Random

from workshop import art
from keep_mesh import fleche
from keep_march_quarry import Quarry, stretchers
from keep_march_wake import bed, drape, line, swallowtail


# The counting room stands upstream. Its pay window looks down the hill.
# The other gallery looks back up the bridge towards the city gates.
GALLERIES={-1:(-12.14,134.26,3.616),1:(13.48,123.05,4.717)}


def floor(side):
    x,z,lift=GALLERIES[side]
    return x,bed(z)+lift,z


def bearing(side):
    x,y,z=floor(side)
    return x-side*4.88,y+4.16,z+1.836


def buttress(side,pos,yaw):
    """The early stonework still runs down to the old bridge piers."""
    m=Quarry(791+side)
    m.turn=-yaw
    m.offset=art.yaw(-yaw,art.mul(pos,-1))
    with m.at(*floor(side)):
        m.box((0,-10.024,0),(4.34,19.594,4.708))
        m.box((0,-25.1,0),(5.138,10.96,5.114),'shadow')
        for angle in (0,-side*pi/2,pi):
            with m.at(0,0,0,angle):
                d=2.354 if angle in (0,pi) else 2.17
                w=4.34 if angle in (0,pi) else 4.708
                m.pane(0,d+.013,-12.1,1.173,-4.366,-1.491,'black',6)
                m.arch(0,-12.19,1.173,-4.366,-1.491,
                       [(0,d,'shadow'),(0,d+.238,'moss'),(.152,d+.306,'sill'),
                        (.529,d+.187,'shadow'),(.531,d-.037,'moss')],6)
                m.wedges(0,1.173,-4.366,-1.491,.196,.517,d+.293,.173,6)
                for k in (-1,1):
                    m.box((k*1.521,-8.25,d+.155),(.355,7.764,.478),'shadow')
                    m.box((k*1.429,-4.451,d+.193),(.642,.238,.634),'ivory')
                    for u,v in ((-8.74,.248),(-8.49,.129),(-1.154,.278),(-.74,.273)):
                        m.box((k*(w*.5-.135),u,d+.196),(.786,v,.741),'stone')
                    m.box((k*(w*.5-.183),-3.881,d+.119),(.526,7.19,.624),'stain')
                    m.span((k*1.49,-3.124,d+.36),(k*.725,-1.007,d+.516),
                           .135,.207,'moss')
                stretchers(m,-w*.5-.214,w*.5+.214,-.343,d+.429,.37,.681,6,
                           ('stone','sill','moss'),chip=.069)
                m.box((0,-.116,d+.133),(w+.697,.153,.778),'sill')
        # The lower tie transfers the load below the deck, out of the way
        # of the camera when it swings over the parapet.
        with m.at(0,0,0,-side*pi/2):
            depth=abs(floor(side)[0])-5.88
            for u in (-1.71,1.71):
                m.span((u,-10.613,2.046),(u,-6.94,depth),.594,.778,'shadow')
                m.box((u,-6.895,depth*.5+1.1),(.56,.444,depth-1.68),'stain')
                m.box((u,-6.594,depth*.5+1.1),(.619,.174,depth-1.508),'moss')
                for i in range(4):
                    m.stone(u,-1.387+.294*i,2.84+.294*i,.514,.297,1.882,
                            'stone' if i%2 else 'moss')
    return m


def window(m,x,foot,z,r,h,lit):
    """A recessed lancet with two amber lights and a brass vent."""
    spring=foot+h-1.69*r
    tip=foot+h
    m.pane(x,z+.024,foot,r,spring,tip,'glass' if lit else 'black',5)
    m.arch(x,foot,r,spring,tip,[(0,z,'black'),(0,z+.126,'ash'),
             (.062,z+.192,'gold'),(.138,z+.147,'oak'),(.159,z-.042,'iron')],5)
    m.box((x,foot-.047,z+.098),(r*2+.414,.128,.344),'lead')
    m.box((x,.5*(foot+spring)+.019,z+.077),(.058,spring-foot+.16,.104),'iron')
    m.box((x,spring-.135,z+.064),(2*r,.086,.093),'copper')
    for k in (-1,1):
        m.arch(x+.484*r*k,spring-.12,r*.453,spring,spring+.714*r,
               [(0,z+.045,'ash'),(.053,z+.097,'iron')],4)
    m.ring(x,spring+r,[(.239*r,z+.012,'ash'),(.239*r,z+.062,'ash'),(.335*r,z+.107,'gold')],10)


def tiles(m,ruined):
    """The south face has a notch from the missing eastern corner."""
    eaves=4.032
    step=4.68 if not ruined else 2.891
    for i in range(4):
        with m.at(0,0,0,i*pi*.5):
            corner=-1 if i==0 else 1
            u0,u1=-2.83,2.83
            if ruined and i in (0,1):
                if corner<0:u1=1.417
                else:u0=-1.582
            for j in range(2):
                k=.441 if not j else 1.
                l=.0 if not j else .441
                def tile(a,t):
                    d=2.83-2.084*t
                    return a*d/2.83,eaves+step*t-.522*t*(1-t),d
                face=[tile(a,t) for a,t in ((u0,l),(u1,l),(u1,k),(u0,k))]
                m.face(face,'slate',uvs=((0,1),(1,1),(1,0),(0,0)))
                m.span(tile(u0,l),tile(u0,k),.137,.142,'lead')
                if u1<2.8:m.span(tile(u1,l),tile(u1,k),.126,.138,'ash')
            m.box((0,eaves-.104,2.71),(5.612,.236,.251),'ash')
            m.box((0,eaves-.172,2.853),(5.66,.047,.049),'gold')
            for n in range(5):
                x=(n-2)*1.041
                m.span((x,3.379,2.148),(x,3.938,2.718),.116,.143,'oak')
                m.box((x,3.794,2.689),(.171,.224,.244),'copper')
    if ruined:
        rng=Random(513)
        for side in (-1,1):
            with m.at(0,0,0,pi*.5 if side<0 else 0):
                for i in range(4):
                    u=side*(1.71+i*.29)
                    t=rng.uniform(.058,.383)
                    m.span((u,eaves-.067,2.696),(u-.7*t*side,eaves+step*t,2.706-2.11*t),
                           .108,.136,'oak')
        m.box((0,eaves+.31,0),(4.399,.793,4.409),'black')
        m.box((0,eaves+step,0),(1.552,.218,1.551),'iron')
        m.pipe((.44,eaves+step,0),(1.977,eaves+step+.612,.177),.081,'oak',6,tip=.043)
    else:
        y=eaves+step
        m.box((0,y,0),(1.767,.234,1.767),'iron')
        m.box((0,y+.798,0),(1.386,1.387,1.386),'ash')
        for i in range(4):
            with m.at(0,y,0,i*pi*.5):
                m.pane(0,.702,.113,.412,1.002,1.382,'glass',5)
                for k in (-1,1):
                    m.box((.58*k,.786,.702),(.124,1.62,.128),'oak')
        fleche(m,0,y+1.428,0,1.337,4.263)


def lift(m,side):
    """A roofed toll winch projecting from the ledger room."""
    y=4.16
    for dz in (-1.76,1.836):
        m.span((-side*1.988,y,dz),(-side*5.143,y,dz),.236,.287,'oak')
        m.span((-side*2.15,1.834,dz),(-side*4.74,y-.035,dz),.166,.218,'ash')
        m.span((-side*2.361,3.004,dz),(-side*3.638,y-.041,dz),.106,.151,'oak')
        m.box((-side*4.88,y,dz),(.272,.419,.319),'iron')
        m.pipe((-side*4.88,y-.102,dz-.321),(-side*4.88,y-.102,dz+.332),
               .092,'gold',8)
        m.ring(-side*4.88,y-.12,[(.163,dz-.137,'iron'),(.273,dz-.158,'ash'),
               (.32,dz-.041,'gold'),(.322,dz+.15,'iron'),(.26,dz+.185,'lead')],12)
        for i in range(4):
            a=pi*.25*i
            def spoke(k):
                return -side*4.88+.261*cos(a)*k,y-.119+.261*sin(a)*k,dz+.008
            m.span(spoke(-1),spoke(1),.061,.158,'oak')
    m.span((-side*4.126,y-.081,-1.984),(-side*4.126,y-.081,2.062),.192,.153,'ash')
    for i in range(8):
        z=-1.642+i*.47
        m.box((-side*3.277,.037,z),(2.65,.21,.458),'oak' if i%3 else 'ash')
    for dz in (-1.748,1.838):
        m.span((-side*1.496,-.134,dz),(-side*4.679,-.134,dz),.267,.22,'ash')
        m.box((-side*4.381,1.992,dz),(.181,4.292,.196),'oak')
        m.box((-side*4.381,1.034,dz),(.21,.173,.238),'gold')
    for h in (.287,1.107):
        m.span((-side*4.369,h,-1.843),(-side*4.369,h,1.928),.117,.114,'ash')
    for i in range(11):
        z=-1.463+i*.302
        m.box((-side*4.372,.706,z),(.066,.813,.073),'oak')
    # A roll of linen under the slats. A fall of cord has been tied off.
    m.pipe((-side*3.75,.387,-.693),(-side*3.75,.387,1.063),.269,'ivory',10)
    for k in range(3):
        z=-.481+.622*k
        m.pipe((-side*3.75,.387,z),(-side*3.75,.387,z+.064),.278,'cord',10)


def office(m,side):
    with m.at(*floor(side)):
        m.box((0,1.951,0),(4.258,4.017,4.258),'ash')
        m.box((0,-.062,0),(4.869,.249,4.896),'oak')
        for i in range(4):
            with m.at(0,0,0,pi*.5*i):
                for j in (-1,0,1):
                    light=(j+i+side)%3!=0 and (side<0 or j!=0)
                    window(m,j*1.327,.736,2.132,.451,2.567-.299*abs(j),light)
                for j in (-1.5,-.5,.5,1.5):
                    m.box((1.329*j,1.954,2.158),(.142,4.057,.207),'oak')
                for h in (.307,3.528,3.849):
                    m.box((0,h,2.163),(4.548,.165,.183),'oak')
                for j in (-1,1):
                    m.span((j*.699,3.477,2.174),(j*1.889,3.126,2.163),.092,.147,'ash')
                m.box((0,.553,2.168),(4.448,.097,.225),'copper')
        lift(m,side)
        tiles(m,side>0)
        # The broad guild mark faces the incoming procession. The narrow
        # pennant marks the disused winch on the far side.
        rod=(-side*4.378,3.187,2.038)
        other=(-side*1.871,3.185,2.431)
        m.span(rod,other,.093,.069,'gold')
        m.span((-side*4.378,3.16,1.779),rod,.128,.114,'ash')
        m.span((-side*1.871,3.16,2.073),other,.128,.114,'oak')
        for j in range(1,7):
            t=j/7
            m.span(art.lerp(rod,other,t),line(rod,other,.147)(t),.038,.052,'wine')
        drape(m,line(rod,other,.147),4.742 if side<0 else 3.726,
              'shroud' if side<0 else 'velvet',31+side,holes=4,wind=-side*.143)
        for k in (-1,1):
            x=k*1.412
            m.box((x,.03,2.295),(.748,.127,.483),'ash')
            for i,h in enumerate((.357,.212,.412)):
                a=x-.204+.21*i
                m.lathe(a,2.351,[(.082,.054,'ivory'),(h,.047,'ivory'),
                        (h+.041,.038,'wick'),(h+.162,.004,'wick')],5)


def washing(m,side):
    """Separate span and return ropes. A missing panel leaves the skyline open."""
    a,b=bearing(-1),bearing(1)
    if side==1:
        a=art.add(a,(0,0,-3.596))
        b=art.add(b,(0,0,-3.596))
    line_at=line(a,b,1.204 if side<0 else 1.53,.174*side)
    m.cable(line_at,.049,'cord',23,5)
    # The loose ends of the missing shroud curl towards the ward.
    remains=[(.031,.153,2.08,'velvet'),(.219,.323,1.267,'velvet'),
             (.787,.935,2.244,'shroud')] if side<0 else [
             (.079,.162,2.184,'shroud'),(.684,.763,1.287,'velvet')]
    for j,(u,v,length,tone) in enumerate(remains):
        drape(m,lambda f:line_at(u+(v-u)*f),length,tone,442+side*7+j,
              width=9,rows=7,holes=3,wind=.174*side)
    rng=Random(704+side)
    for t in ((.17,.191,.399,.412,.639,.648,.664,.749,.947,.951) if side<0
              else (.312,.325,.333,.789,.794,.921)):
        k=line_at(t)
        swallowtail(m,k,rng.uniform(.231,.86),'wine' if rng.random()<.54 else 'cord',
                    rng.uniform(0,tau),rng.uniform(.06,.127))
    if side>0:
        return
    x,y,z=line_at(.73)
    m.pipe((x,y,z),(x,y-.542,z),.023,'iron',5)
    m.lathe(x,z,[(y-1.213,.156,'ash'),(y-1.101,.259,'gold'),
                  (y-1.048,.275,'lead'),(y-.925,.186,'gold'),
                  (y-.583,.133,'copper'),(y-.543,.142,'gold'),
                  (y-.435,.022,'iron')],10)
    m.pipe((x,y-1.086,z),(x,y-1.309,z),.058,'lead',6,tip=.091)
