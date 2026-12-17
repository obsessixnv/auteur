"""Stepped slate halls and their open galleries around Breakers' Close."""
from math import sin, pi

from seawall_coast import sea_banks,sea_fly,sea_terrace
from seawall_needles import sea_arch, sea_pin, sea_turret
from seawall_ships import sea_line, sea_torn


def sea_hall(m,bays,h):
    """Narrow free-standing counting house with a chapel over the sluice floor."""
    w=bays*4.12
    m.block((0,h*.5-6,-4.71),(w,h+12,9.42))
    m.block((0,h-1.189,-4.69),(w+.318,.491,9.92),taper=1.016)
    m.block((0,h-.176,-4.69),(w+.686,.352,10.177))
    m.block((0,h-9.28,-4.712),(w+.321,.4,9.945),taper=1.018)
    m.block((0,h-8.938,-4.712),(w+.622,.159,10.211))
    for sign in (-1,1):
        wall=m.frame((0,0,-4.71),0 if sign==1 else pi)
        for i in range(bays):
            x=(i-(bays-1)*.5)*4.12
            sea_arch(wall,(x,h-5.311,4.733),1.271,2.411,.412,.693,stones=5,seam=.016)
            sea_arch(wall,(x,h-5.267,5.073),1.719,2.732,.191,.339,stones=5)
            for s in (-1,1):
                wall.drum((x+s*1.488,h-8.898,4.873),[(0,.393),(.275,.356),
                          (.44,.223),(3.029,.184),(3.178,.284),(3.51,.313)],7)
            wall.block((x,h-1.771,4.844),(.42,1.431,.526),taper=1.249)
            wall.block((x,h-9.743,4.808),(2.987,.531,.636),taper=1.111)
        for i in range(bays+1):
            x=(i-bays*.5)*4.12
            wall.block((x,h*.5-6.12,4.835),(1.182,h+11.276,1.396),
                       taper=.53,shift=(0,-.116))
            wall.block((x,h-6.473,5.178),(.795,6.182,.867),taper=.64)
            wall.block((x,h-2.02,5.163),(.33,2.263,.684),taper=1.42)
            wall.block((x,h*.5-7.146,5.564),(1.596,h+1.427,1.89),taper=.537,
                       shift=(0,-.191))
            sea_pin(wall,x,h-1.367,5.143,.758,3.396+.429*sin(3.84*i),.171)
            for side in (-1,1):
                wall.block((x+.317*side,h-.916,4.872),(.236,.748,.901),taper=.786)
        # Gable stones follow the two pitches, leaving the steep slate exposed.
        end=m.frame((sign*w*.5,h,-4.71),sign*pi*.5)
        end.skin(((-4.83,0,0),(4.83,0,0),(0,7.624,0)))
        sea_pin(end,0,7.414,0,.736,3.31,.373)
        for side in (-1,1):
            end.bar((side*4.918,.1,0),(0,7.871,0),.413,.661)


def sea_lancet(m,x,z,bottom,width,straight,rise):
    r=width*.5
    spring=bottom+straight
    m.block((x,bottom+straight*.5,z),(width,straight,.183),'hollow')
    m.skin(((x-r,spring,z+.091),(x+r,spring,z+.091),(x,spring+rise,z+.091)),'hollow')
    for s in (-1,1):
        m.bar((x+s*r,bottom,z+.138),(x+s*r,spring,z+.138),.081,.115,'verdigris')
        m.bar((x+s*r,spring,z+.138),(x,spring+rise,z+.138),.081,.114,'verdigris')
        dx=s*r*.451
        m.bar((x+dx,bottom,z+.112),(x+dx,spring-.08,z+.112),.047,.042,'iron')
    m.bar((x,bottom,z+.158),(x,spring-.04,z+.158),.122,.132,'iron')
    m.ring((x,spring+rise*.336,z+.158),r*.413,r*.444,.056,'verdigris',n=12,sides=5)
    for i in range(3):
        y=bottom+straight*(.29+i*.279)
        m.bar((x-r,y,z+.131),(x+r,y,z+.131),.046,.084,'iron')


def sea_slate(m,bays,h):
    w=bays*4.12
    for side in (-1,1):
        wall=m.frame((0,0,-4.71),0 if side==1 else pi)
        for i in range(bays):
            x=(i-(bays-1)*.5)*4.12
            sea_lancet(wall,x,4.753,h-8.856,2.572,3.693,2.241)
            wall.bar((x-1.752,h-.391,5.26),(x+1.753,h-.391,5.26),.201,.272,'verdigris')
            for j in range(3):
                x0=x+(j-1.5)*4.12/3
                x1=x0+4.12/3
                for a,b,c,d in ((5.474,-.124,4.391,.909),(4.391,.909,2.834,3.332),
                                (2.834,3.332,1.293,5.79),(1.293,5.79,.026,7.797)):
                    wall.skin(((x0,h+b,a),(x1,h+b,a),(x1,h+d,c),(x0,h+d,c)),'slate')
            wall.bar((x-2.06,h-.136,5.453),(x-2.06,h+7.884,0),.117,.179,'verdigris')
        for s in (-1,1):
            x=s*(w*.5-.632)
            wall.pipe([(x,h-9.536,4.83),(x,h-1.281,5.19),(x,h-.44,5.472)],
                      .133,'verdigris',sides=6)
    m.bar((-w*.5,h+7.82,-4.71),(w*.5,h+7.82,-4.71),.379,.46,'iron')


def sea_drapes(m):
    """The riggers' washing lines are still strung over the flooded alley."""
    for i in range(3):
        a=(-6.471,1.01-i*.343,1.67*i)
        b=(7.872,-.622+.42*i,-1.85*i)
        sea_line(m,a,b,.075,1.141+i*.27)
        if i!=1:
            sea_torn(m,(-4.96,-.17-i*.34,i*1.441),(-1.854,-.963-i*.34,i*.73),
                     2.67,71+i,breadths=12)


def sea_houses(yard,poses):
    for x,y,z,k,a in poses:
        bays,h=((3,17),(5,23),(4,21))[k]
        yard.set('guild_'+str(k),'lime',(x,y,z),sea_hall,bays,h,yaw=a,relief=.005)
        yard.set('guild_roof_'+str(k),'wreck',(x,y,z),sea_slate,bays,h,yaw=a)


def sea_close(yard):
    sea_banks(yard,[
        (-18,-6,9,1,-1.07),(24,-6,4,0,.79),(-49,-18,-28,0,2.14),
        (-55,-12.1,-56,0,.281),(-52,-8.6,-95,0,.715),
        (-20,-3,-111,1,.05),(-12,-7.42,-78,2,-1.36),(-15,-8.5,-49,2,.75),
        (14,-3.9,-54,1,-.681),(60,-13.02,-69,0,.74),(53,-6.37,-101,1,.85),
        (28,-2.27,-113,1,.334),(-3,-10.77,-117,0,-.66),
        (-17,-4.151,-152,0,2.197),(39,-6.581,-161,0,-.839),
        (11,-4.1,-183,0,.51)])
    sea_banks(yard,[(-82,-6,-81,4,.083),
        (91,-9,-26,4,.162),(93,-7,-130,4,.214),
        (-90,-8,-189,4,.364),(5,-1,88,0,.95)],outer=True)
    for p,k,a in (((-14,6,-9),0,.41),((21,4,-7),2,-.26),
                  ((-47,6,-38),1,.096),((33,8,-39),0,.01),
                  ((-13,9,-62),2,.169),((56,7,-59),1,-.374),
                  ((35,7,-113),0,.289),((-17,8,-117),1,-.26),
                  ((-14,10,-156),3,.284),((40,9,-152),1,.436),
                  ((23,9,-174),2,-.143),((-2,10,-173),0,.514)):
        sea_turret(yard,p,k,a)
    sea_houses(yard,[(-12.137,11,-46.2,0,0),
                     (15.327,10,-48.44,2,.046),
                     (-37.118,10,-29,2,pi*.5),(-44.611,11,-71,1,pi*.5),
                     (-40.739,10,-99.422,0,.083),
                     (-5.191,11,-109.196,1,-.056),(45.503,13,-75.232,0,-pi*.5),
                     (36.321,10,-106.957,2,-.214),(-11.421,17,-135.347,1,pi*.5),
                     (36.045,12,-133.71,2,-pi*.5),(12,12,-174,1,0)])
    sea_terrace(yard,(-31,5,-107),.074)
    sea_terrace(yard,(6,7,-175),-.146)
    yard.set('court_bridge','lime',(0,19.948,-34),sea_fly,11.38,11.197)
    yard.set('court_span','lime',(11,28.914,-86),sea_fly,7.671,8.873,yaw=pi*.5)
    yard.set('upper_bridge','lime',(12,29.921,-135),sea_fly,9.473,11.89)
    yard.set('washer_ropes','wreck',(0,25.391,-52.756),sea_drapes)
