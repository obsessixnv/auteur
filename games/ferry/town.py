"""Paint a five-island village, its bridges and a ferry using Sunwake's model writer."""
from math import atan2, dist
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunwake"))
import ocean
from harbor import Harbor, IVORY, GLASS, RED, TAR, GOLD, art, models, turned

TEAL = "007d82"
ORANGE = "ff5c12"
REDWOOD = "9e4133"
OAK = "dc9555"
SALMON = "ff8475"


def skippers():
    """Paint the cap, face and striped sweater directly onto each turned pawn."""
    for i,coat in enumerate([GOLD, "e4304c", TEAL, "8c5fdd", "2862df"]):
        skin = ["f1ae72","f7ba7c","aa573c","db8760","f6c392"][i]
        face = lambda side: TAR if side in (2,15) else skin
        turned(f"sailor{i}","Porcelain sailor with a striped jersey and lifesaver trim",[
            (0,0,TAR), (0,.23,TAR), (.08,.24,TAR), (.11,.23,IVORY),
            (.14,.21,coat), (.26,.23,coat), (.30,.23,IVORY), (.34,.225,coat),
            (.38,.22,IVORY), (.41,.21,coat), (.46,.16,coat), (.47,.12,TAR),
            (.51,.195,skin), (.59,.24,skin), (.66,.24,face), (.70,.24,skin),
            (.72,.27,TAR), (.76,.27,TAR), (.765,.25,IVORY), (.83,.25,coat),
            (.875,.225,coat), (.89,.12,IVORY if i==0 else coat), (.90,.06,TAR),
            (.95,.05,IVORY), (.97,0,IVORY)],16)


def ferry():
    # A continuous hull narrowing aft to leave a promenade for five passengers.
    mesh = art.Mesh()
    last = []
    def layer(y, x, half, beam, paint):
        nonlocal last
        edge=[(x+u*half,y,v*beam) for u,v in [
            (-.85,1),(.62,1),(.9,.52),(1,0),(.9,-.52),(.62,-1),(-.85,-1),(-1,-.60),(-1,.60)]]
        for j in range(len(last)):
            mesh.face([last[j-1],last[j],edge[j],edge[j-1]],paint(j) if callable(paint) else paint)
        last=edge
    layer(-.24,0,1.94,.39,TAR)
    layer(-.08,0,2.1,.52,TAR)
    layer(.18,0,2.23,.57,RED)
    layer(.265,0,2.26,.59,IVORY)
    layer(.41,0,2.28,.6,RED)
    layer(.49,0,2.30,.615,TAR)
    layer(.55,0,2.27,.60,IVORY)
    layer(.56,0,2.15,.53,IVORY)
    layer(.563,0,2.06,.50,TEAL)
    layer(.566,0,2.01,.46,IVORY)
    layer(.57,-1.41,.315,.29,OAK)
    layer(.81,-1.41,.36,.33,IVORY)
    layer(1.02,-1.41,.36,.33,lambda j: IVORY if j in (0,2,5,7) else GLASS)
    layer(1.06,-1.41,.41,.38,IVORY)
    layer(1.13,-1.41,.41,.38,TEAL)
    layer(1.15,-1.41,.14,.12,IVORY)
    layer(1.29,-1.41,.14,.12,TAR)
    layer(1.43,-1.41,.14,.12,RED)
    layer(1.48,-1.41,.16,.13,TAR)
    for i in range(len(last)):
        mesh.face([last[i-1],last[i],(-1.41,1.48,0)],GLASS)
    mesh.export("ferry","Coral packet steamer with a teak deck and striped funnel")


def bridge(index,span):
    """One deck per crossing so the whole model can sink with the tide."""
    mesh = art.Mesh()
    count = max(6,round(span/.23))
    stairs = index==5
    rail = TEAL if stairs else RED if index<2 else IVORY
    slats = ("ffcc60","fff09f") if stairs else ("edb171","ffd598")
    # Cross-sections on the longitudinal X axis. A single painted face
    # between each pair gives a board. Chamfer both edges of each rail.
    last=[]
    for j in range(count+1):
        x=(j/count-.5)*span
        step=.10*(1-abs(2*j/count-1)) if stairs else 0
        top=.22 if j%4 in (0,1) else .14
        edge=[(x,step+y,z) for z,y in [
            (-.4,-.17),(-.4,.11),(-.38,top),(-.31,top),(-.31,0),
            (.31,0),(.31,top),(.38,top),(.4,.11),(.4,-.17)]]
        if last:
            for k in range(len(edge)):
                color = slats[j%2] if k==5 else TAR if k==0 else REDWOOD if k in (1,9) else rail
                if k in (3,7) and j%4==1:
                    color=IVORY if stairs or index<2 else GOLD
                mesh.face([last[k-1],last[k],edge[k],edge[k-1]],color)
        last=edge
    mesh.export(f"deck{index}","Painted footbridge with slatted floor and paired handrails")


class Town(Harbor):
    def __init__(self):
        self.coast=[]
        self.body_id=101
        self.rng=Random(620)
        self.text=["world.gravity 0 0 0","90.view 38","90.position 0 15.4 12.2","90.target 0 .45 1.47"]

    def cottage(self,x,z,color,roof):
        self.add((x,.99,z),"box 1.18 .94 .82",color)
        self.add((x,.60,z),"box 1.23 .16 .88",IVORY)
        self.add((x,1.41,z),"box 1.37 .10 1.12",TAR)
        for i in range(5):
            self.add((x,1.51+i*.086,z),f"box 1.37 .10 {1.12-.218*i}",roof)
        self.add((x-.37,1.9,z-.15),"box .18 .48 .20",IVORY)
        self.add((x-.37,2.12,z-.15),"box .23 .07 .25",TAR)
        for dx in (-.39,0,.39):
            self.add((x+dx,1.03,z+.414),"box .25 .34 .04",IVORY)
            self.add((x+dx,1.03,z+.44),"box .18 .25 .03",GLASS)
        self.add((x,.82,z+.43),"box .26 .54 .04",TAR)
        self.add((x,.82,z+.46),"box .20 .49 .02",roof)
        self.add((x,.57,z+.55),"box .36 .12 .25",IVORY)
        # Candy-striped awning and a tiny dormer.
        for j in range(7):
            self.add((x+.145*(j-3),1.26,z+.55),"box .145 .095 .30",IVORY if j%2 else roof)
        self.add((x+.23,1.76,z+.25),"box .36 .23 .32",IVORY)
        self.add((x+.23,1.76,z+.416),"box .22 .16 .04",GLASS)
        self.add((x+.23,1.91,z+.25),"box .43 .08 .36",roof)

    def home(self,i,x,z):
        self.add((x,0,z),"ball 1.5",model="isle",key=10+i)
        sign=-1 if x<0 else 1
        if i:
            wall,roof=[(IVORY,RED),("ffcf71",TEAL),(SALMON,"933358"),("8addd9",ORANGE)][i-1]
            self.cottage(x+.14*sign,z-.81,wall,roof)
            trees = [(1.13,-.55),(1.24,.23)] if i in (1,4) else [(1.02,-.58),(-.74,-.99)]
            for dx,dz in trees:
                self.add((x+dx*sign,.5,z+dz),"ball .18",model="spruce")
        else:
            for j in range(11):
                self.add((x+.26*(j-5),.475,z+.34),"box .25 .18 1.57",OAK if j%2 else "efb978")
            for dx in (-1.35,1.35):
                self.add((x+dx,.31,z+.82),"box .16 1.14 .16",REDWOOD)
                self.add((x+dx,.88,z+.82),"box .18 .08 .18",IVORY)
        self.add((x,.56,z),"box .45 .94 .45",model=f"sailor{i}",key=30+i)

    def horizon(self):
        # The distant islets frame the town. Open water on the right
        # gives the packet room to leave without crossing the scenery.
        for i,(x,z) in enumerate([(-9,-3.65),(9,-5.7),(-11.15,.32),(11.3,-1.4),
                                  (-5,-8.4),(4.5,-8.5),(-8.1,6.12),(0,-9.6)]):
            self.add((x,0,z),"ball 1.5",model="isle")
            if i==0:
                self.add((x,.5,z),"ball .61",model="beacon")
            elif i in (1,6):
                self.cottage(x,z,IVORY,RED)
            for dx,dz in ((.9,.37),(-.81,.1),(-.66,-.76)):
                self.add((x+dx,.5,z+dz),"ball .1",model="spruce")
        for x,z in ((-4.1,5.6),(5,5.6),(-5.3,-5.8),(5.4,-5.6),
                    (-9.45,2),(9.35,1),(-.5,-6.8),(1.2,-6.6)):
            self.add((x,0,z),"ball .17",model="buoy")
        for _ in range(66):
            x=self.rng.uniform(-12,12)
            z=self.rng.uniform(-8,7)
            self.add((x,-1.13,z),"ball .02",model=self.rng.choice(["foam","wave"]),
                     yaw=self.rng.uniform(-.18,.18))


def build(root:Path,points:list[tuple[float,float]],links:list[tuple[int,int]]) -> list[str]:
    models(root)
    skippers()
    ferry()
    town=Town()
    for i,(x,z) in enumerate(points):
        town.home(i,x,z)
    for i,(a,b) in enumerate(links):
        x,z=points[a]
        u,v=points[b]
        span=dist(points[a],points[b])-1.9
        bridge(i,span)
        town.add(((x+u)/2,.53,(z+v)/2),f"box {span} .20 .80",
                 model=f"deck{i}",key=20+i,yaw=atan2(z-v,u-x))
    x,z=points[0]
    town.add((x,0,z+1.53),"box 4.5 .55 1.2",model="ferry",key=40)
    town.horizon()
    town.add((0,-.85,0),"box 36 .04 29",model=ocean.surface(art,1,town.coast),key=101)
    art.palette()
    return town.text
