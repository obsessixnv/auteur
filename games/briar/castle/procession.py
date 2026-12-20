"""The mourners' descent and the route home through the first gate."""

from math import degrees, atan2, hypot

from . import carving, joinery, method, objects, runnel, stockroom, wax
from .mason import along, block, bond, group, line, piece, turn

X, HEAD = wax.STAIR, wax.SOUTH+.816
RUN, COUNT, SPAN = .445, 22, 3.961
LOW = HEAD+RUN*COUNT
PORCH = LOW+1.512
WIDE = 3.75
END = -22.49
SEAM = joinery.PINTLE_X
Z = joinery.DOOR_Z
COLD = (.48,.734,.847)
FIRE = (1,.512,.192)


def sconce():
    arm = [
        block("iron",(0,.052,-.093),(.164,.336,.216),.014,.193),
        turn("shade",(0,.22,.23),[(.006,-.013),(.005,.032)],5),
        line("wax",(0,.198,.274),[(0,0,0),(.011,-.078,.003),(.019,-.098,.023),
                      (.022,-.109,.079),(.019,-.139,.093)],.011,5,end_radius=.004),
        block("iron",(0,.091,0),(.241,.566,.091),.027),
        line("iron",(0,0,0),[(0,-.153,.014),(0,-.19,.137),
            (0,-.024,.207),(0,.047,.237)],.022,7,cubic=9),
        turn("copper",(0,.044,.232),[(.039,-.026),(.086,-.013),(.148,.042),
            (.155,.066),(.131,.081),(.122,.088)],14),
        turn("gilt",(0,.088,.232),[(.153,-.003),(.154,.005)],14),
        turn("iron",(0,.089,.232),[(.126,.04),(.073,.046)],11),
        turn("wax",(0,.121,.23),[(.054,-.012),(.053,.081),(.046,.111)],12),
        line("wax",(0,.194,.23),[(.037,.001,.02),(.054,-.057,.011),
            (.103,-.063,.014),(.141,-.114,.024),(.139,-.132,.033)],.009,5),
        turn("flame",(0,.237,.23),[(.014,0),(.022,.031),(.018,.056),(.002,.13)],
             8,rotate=(0,0,4)),
    ]
    for s in (-1,1):
        arm.append(carving.leaf("gilt",(0,.019,.106),.201,s*43,.049))
    return arm


def descent(t):
    x,y = X,wax.Y
    half=SPAN/2
    method.floor(t,"highstep",x-half,x+half,wax.SOUTH,HEAD,y,pitch=(1.017,.437))
    method.steps(t,"lowsteps",x,LOW,0,y,COUNT,SPAN,sign=-1,run=RUN,rail=False,
                 pattern="plinth")
    method.floor(t,"laststep",x-half,x+half,LOW,PORCH,0)
    # A continuous barrel, built on sloping beds. Each glazed alcove
    # follows the tread of the landing next to it.
    slope = degrees(atan2(y,LOW-HEAD))
    centre = (x,y*.5,(HEAD+LOW)/2)
    half_arch = (hypot(LOW-HEAD,y)+3.712)/4
    roof = []
    for i in range(4):
        z = (i-1.5)*half_arch
        roof.append(piece("vault","basalt",(0,2.916-y*z/hypot(LOW-HEAD,y),z*(LOW-HEAD)/hypot(LOW-HEAD,y)),
                          span=SPAN+.376,depth=half_arch+.005,rise=2.315,shell=.382,
                          segments=12,ribs=dict(material="basalt",radius=.093),rotate=(slope,0,0)))
    for j in range(6):
        z=HEAD+(j-.043)*(LOW-HEAD)/5
        h=y*(1-j/5)
        roof.append(piece("arch","plinth",(0,h+2.872-centre[1],z-centre[2]),span=SPAN-.11,
                          rise=2.161,thickness=.426,depth=.333,stones=8,key=.04,
                          bevel=.014,joint=.012))
    t.geometry("mourners",roof,at=centre)
    for s in (-1,1):
        # The old part of the buried wall is rubble. Keep only the upper
        # stones coursed, where a player can inspect them.
        a = x+s*(half+.394)
        t.wall(a-.394,a+.394,wax.SOUTH,PORCH,-.462,y+5.68)
        basement = []
        for j in range(6):
            n = wax.SOUTH+(PORCH-wax.SOUTH)*j/6
            b = wax.SOUTH+(PORCH-wax.SOUTH)*(j+1)/6
            z=(n+b)/2
            h=y*(1-j/5)
            pier = [bond("basalt",(0,2.073,-.354),(b-n,5.761,.733),10,2,.014),
                    block("plinth",(0,4.708,-.231),(b-n,.932,.541)),
                    turn("plinth",(0,-.44,.073),[(.213,-.116),(.233,.22),(.189,.483),
                         (.136,.681),(.13,2.605),(.185,2.668),(.185,2.962),(.234,3.257)],8),
                    block("calcite",(0,2.837,.067),(.494,.136,.533),.024)]
            if (j+s)%3:
                pier += [group((0,1.305,.164),sconce())]
                t.light((x+s*(half-.463),h+1.604,z),FIRE,2297,3.86)
            else:
                pier += [carving.relief("calcite",(0,1.597,.183),.623)]
            basement.append(group((s*half,h,z-centre[2]),pier,-90*s))
        t.geometry("descent"+str(s+1),basement,at=(x,0,centre[2]))


def return_walk(t):
    half=WIDE/2
    end = SEAM-.642
    # Three ribbed bays interrupted by the spare gate bars in the western
    # niches. A single line of candles points at the round end of the bolt.
    runnel.walk(t,END,end,Z,half)
    for s in (-1,1):
        metal = [group((0 if s>0 else -5.541,0,0),stockroom.spare(2.396,395+s))]
        if s<0:
            metal += stockroom.locker()
        runnel.bank(t,"sunken"+str(s+1),END,end,Z+s*(half+.384),5.931,
                    side=-s,core="basalt",columns=1.242,course=.732,seed=421+s,
                    details=metal,
                    runs=[(-6.134,3.672,.378),(-2.162,2.867,.44),
                          (1.767,3.517,.532),(5.292,2.173,.299)])
    for i in range(3):
        length = (end-END)/3
        x=END+(i+.5)*length
        part = [piece("vault","plinth",(0,2.641,0),span=WIDE+.158,depth=length,
                      rise=2.983,shell=.251,segments=11,ribs=dict(material="nosing",radius=.092)),
                piece("arch","basalt",(0,2.627,length/2-.117),span=WIDE-.043,
                      rise=2.143,thickness=.242,depth=.331,stones=8,
                      joint=.011,key=.043,bevel=.012)]
        for s in (-1,1):
            part += [group((s*(half-.144),0,length/2-.138),[
                turn("plinth",(0,0,0),[(.169,0),(.186,.43),(.106,.48),(.125,2.31),
                      (.205,2.447),(.189,2.71)],9),group((0,1.46,.162),sconce()),
                group((0,2.551,0),carving.capital(.356,carved=False))],-90*s)]
            t.light((x+length/2-.226,1.711,Z+s*(half-.545)),FIRE,3291,5.571)
        t.geometry("under"+str(i),[group((0,0,0),part,90)],at=(x,0,Z))
    t.floor(end,SEAM+.1,Z-joinery.WIDTH,Z+joinery.WIDTH,0)
    t.light((end-.343,2.452,Z),COLD,8963,4.388)


def latch(t,doors):
    # The visible leaf hinges are anchors. Each offset box has a separate
    # owner so its centre travels on the same arc as the driven half-door.
    leaves=[]
    for _,hinge,s in doors:
        x,_,z = joinery.pivot(s)
        offset=(-.027,joinery.HEIGHT/2,s*joinery.WIDTH/2)
        box=t.box((x+offset[0],offset[1],z+offset[2]),(.313,joinery.HEIGHT,joinery.WIDTH),"wood")
        leaves.append(dict(hinge=hinge,box=box,pivot=(x,0,z),offset=offset,side=s))
    centre=(SEAM-.327,1.222,Z)
    guide=t.hook(centre,"bolt",leaves=leaves)
    beam=[block("oak",(0,0,0),(.149,.201,3.861),.032),
          block("iron",(-.075,.068,0),(.044,.067,3.852),.009),
          block("iron",(-.075,-.068,0),(.044,.058,3.852),.006),
          objects.torc("copper",(-.116,-.094,0),.119,.022,count=22,rotate=(0,0,90)),
          turn("gilt",(-.09,.027,0),[(.043,-.021),(.039,.032),(.019,.072)],
               10,rotate=(0,0,90))]
    for i in range(4):
        z=(-1.774,-.404,.404,1.774)[i]
        beam += [block("copper",(0,0,z),(.181,.244,.118),.019),
                 turn("gilt",(-.097,-.058,z),[(.014,0),(.018,.012),(.005,.021)],8,
                      rotate=(0,0,90),repeat=along(2,0,.116))]
    t.geometry("blackbar",beam,at=centre,parent=guide)
    for s in (-1,1):
        t.geometry("hook"+str(s+1),[block("iron",(0,0,0),(.157,.617,.219),.021),
                    line("copper",(0,0,0),[(0,-.18,0),(-.227,-.174,0),(-.299,-.146,0),
                          (-.302,.086,0)],.046)],
                    at=(SEAM-.233,1.217,Z+s*1.758))
    t.light((SEAM-1.153,1.283,Z-.62),(1,.667,.278),3693,3.21)


def build(t,doors):
    descent(t)
    return_walk(t)
    latch(t,doors)
