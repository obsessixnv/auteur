"""Sunwake's miniature coastal towns. Use Auteur's existing glTF and atlas writer."""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scenes"))
from look.stylised import build as art

IVORY = "fff4cf"
TAR = "152940"
GLASS = "255373"
RED = "f24929"
GOLD = "ffb311"
MINT = "2ae9cb"
SEED = 7241


def turned(name, title, rings, sides=12, length=1):
    """Build a connected hull, dome or tower from painted latitude strips."""
    mesh = art.Mesh()
    last = []
    for layer,(y,r,paint) in enumerate(rings):
        edge = [(r*length*sin(i*tau/sides),y,r*cos(i*tau/sides)) for i in range(sides)]
        if last:
            for i in range(sides):
                points = [last[i-1],last[i],edge[i],edge[i-1]]
                if not rings[layer-1][1]:
                    points.pop(0)
                if not r:
                    points.pop()
                mesh.face(points,paint(i) if callable(paint) else paint)
        last=edge
    mesh.export(name,title)


def models(dest):
    art.MODELS = dest/"models"
    art.MODELS.mkdir()
    art.inks.clear()
    art.SEED = SEED
    for name,color,trim in (("skipper",RED,"fd8355"),("mate","194bde","4edbff")):
        turned(name,"Painted tug, rubber fender, wheelhouse, windows and funnel",[
            (-.22,0,TAR),(-.115,.42,TAR),(.09,.46,color),(.135,.475,TAR),(.19,.475,TAR),
            (.21,.45,IVORY),(.23,.41,trim),(.25,.32,color),(.31,.28,IVORY),
            (.5,.25,lambda i: IVORY if i%3==0 else GLASS),(.52,.3,IVORY),(.565,.3,color),
            (.59,.235,trim),(.6,.11,color),(.78,.105,TAR),(.83,.105,IVORY),(.86,.12,TAR),
            (.9,.12,TAR),(.9,0,GLASS)],18,1.42)
    turned("sun","Brass cage around a little piece of daylight",[
        (-.29,0,TAR),(-.19,.34,"bf5d0b"),(-.055,.45,GOLD),(.05,.46,"fff1a1"),(.12,.48,"ae470c"),
        (.18,.48,GOLD),(.28,.405,lambda i: "ffb20e" if i%2 else "fff38a"),
        (.51,.28,lambda i: "ffe139" if i%2 else "fffaae"),(.64,0,"fffacd")],12)
    turned("beacon","Ivory lighthouse with vermilion bands and a lantern room",[
        (0,0,TAR),(0,.74,TAR),(.19,.74,"384b57"),(.27,.59,IVORY),(.97,.51,IVORY),
        (1.45,.465,RED),(1.85,.42,IVORY),(2.28,.39,RED),(2.43,.57,TAR),(2.55,.57,IVORY),
        (2.59,.39,TAR),(3.1,.39,lambda i: GLASS if i%3==0 else GOLD),
        (3.15,.51,TAR),(3.21,.51,RED),(3.52,.083,RED),(3.79,0,TAR)],18)
    turned("spruce","Wind-cut cypress",[(0,0,TAR),(0,.09,TAR),(.32,.08,"563828"),(.34,.32,"13454a"),
         (.74,.235,"196453"),(.75,.29,"145751"),(1.13,.185,"197760"),(1.14,.2,"1c6855"),
         (1.58,0,"398e67")],7)
    turned("buoy","Floating striped navigation buoy",[(-.17,0,TAR),(-.08,.17,RED),(.08,.17,IVORY),
         (.16,.13,RED),(.24,.055,GOLD),(.31,0,RED)],10)
    turned("reef","Basalt shoal with mint foam and a sandy cap",[(-.37,0,TAR),(-.22,1.08,"197c8e"),
         (-.18,1.08,"a4f6db"),(-.145,.94,IVORY),(.07,.91,"2d4252"),(.33,.77,"566370"),
         (.4,.67,"ffc66e"),(.42,0,"ffdf93")],9)
    turned("isle","Stepped coastal bluff and grass", [(-.42,0,TAR),(-.26,2.1,"62e4cb"),
         (-.195,2.08,IVORY),(-.18,1.92,"ffc988"),(.14,1.69,"365467"),(.36,1.6,"486377"),
         (.46,1.47,"ffc378"),(.51,1.35,"90ba58"),(.55,0,"9fce65")],13)
    for name, palette in (("lagoon",["124578","086599","088bad","0da6bb","1ab7bf","29c8c0","4cdac3"]),
                          ("deep",["192958","1e3978","22589e","296ab4","248bb6","24acbd","32c3c6"])):
        # Triangular facets with a shallow-water gradient near both shores.
        mesh = art.Mesh()
        rng = Random(SEED)
        def point(i,j):
            x,z = (i-18)*1.45,(j-15)*1.6
            return (x+.26*sin(i*7+j*3),.7,z+.24*cos(j*9-i))
        for i in range(36):
            for j in range(30):
                corners = [point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j)]
                x,_,z = corners[0]
                depth = .68*abs(z)+.1*abs(x)+.5*sin(.7*x+1.4*z)
                for tri in ((0,1,2),(0,2,3)):
                    shade = max(0,min(6,int(depth+rng.random()*1.25)))
                    mesh.face([corners[q] for q in tri],palette[shade])
        mesh.export(name,"Facet-painted shallow water")
    # A thin painted marker one metre above its tiny submerged anchor.
    # This leaves the collision plane of the three dynamic hulls clear.
    for name,color,w,d in (("lit",GOLD,.29,.12),("target",IVORY,.29,.12),
                            ("rope","ffe27a",.114,.114),("wake","fff7d3",.16,.14),
                            ("wave","85deda",.29,.032),("foam","d2f9e3",.16,.025)):
        mesh = art.Mesh()
        mesh.face([(-w/2,1,-d/2),(-w/2,1,d/2),(w/2,1,d/2),(w/2,1,-d/2)],color)
        mesh.export(name,"Floating paint on water")
    art.palette()


class Harbor:
    def __init__(self, path, stage, course):
        self.body_id = 100
        self.rng = Random(SEED+stage)
        self.text = ["world.gravity 0 0 0","world.contacts fresh","world.substeps 8",
                     "90.view 40","90.position 10 4.7 6.7" if stage==1 else "90.position 0 15.4 9.1",
                     "90.target 9 1.26 0" if stage==1 else "90.target 0 0 0"]
        start, end, gate, shoals = course
        x,z = start
        sign = 1 if end[0]>x else -1
        for key,value in dict(stage=stage,solo=1,score=0,passed=0,reset=0,elapsed=0,lit=0,
                              joined=0,linked=0,breaks=0,signal=0,moored=0,done=0,
                              gate_x=gate[0],gate_z=gate[1],goal_x=end[0],goal_z=end[1]).items():
            self.text.append(f"value.{key} {value}")
        for sound in ("ocean","tune","gong","chime","snap","horn","sunrise"):
            self.text.append(f"sound.{sound} sounds/{sound}.wav")
        self.add((0,-.93,0),"box 34 .04 28",model="deep" if stage==3 else "lagoon")
        for i,model in enumerate(("skipper","mate","sun"),1):
            self.add((x,0,z+[-1.16,1.16,0][i-1]),"ball .46",model=model,key=i,dynamic=True)
        for i in range(12):
            self.add((x,-1.12,z),"ball .04",model="rope",key=10+i)
        for center, model, key in ((gate,"lit",30),(end,"target",50)):
            for i in range(16):
                a=tau*i/16
                self.add((center[0]+1.04*cos(a),-1.11,center[1]+1.04*sin(a)),
                         "ball .03",model=model,key=key+i,yaw=-a+tau/4)
        for i in range(4):
            self.add((x,-1.12,z),"ball .04",model="wake",key=70+i)
        # Outer walls are made of low timber piles. The dynamic centres
        # stay on the same plane. Effects use decorative meshes above it.
        for side in (-1,1):
            for axis,limit,width in (("x",8.8,10.05),("z",5.05,17.8)):
                pos=(side*limit,0,0) if axis=="x" else (0,0,side*limit)
                shape="box .15 .32 10.1" if axis=="x" else "box 17.8 .32 .15"
                self.add(pos,shape,"6c472f")
                for i in range(-int(width/2),int(width/2)+1):
                    edge=(side*limit,0,i) if axis=="x" else (i,0,side*limit)
                    self.add(edge,"ball .195",model="buoy")
        for xx,zz in shoals:
            self.add((xx,0,zz),"ball .89",model="reef")
        self.village(sign,end)
        self.wavetops()
        self.text.append("world.complete")
        path.write_text("\n".join(self.text)+"\n")

    def add(self,pos,shape,color=None,model=None,key=None,dynamic=False,yaw=0):
        if key is None:
            self.body_id+=1
            key=self.body_id
        def put(attr,value):
            self.text.append(f"{key}.{attr} {value}")
        put("body","dynamic" if dynamic else "static")
        put("shape",shape)
        put("position",art.numbers(pos))
        if yaw:
            put("rotation",art.numbers(art.turn(yaw)))
        if model:
            put("model",f"models/{model}.gltf")
        if color:
            put("colour",art.numbers(art.mul(art.rgb(color),1/255)))

    def village(self,sign,end):
        for x,z in [(10.5*sign,end[1]),(-10.8*sign,-2.6),(-6.3,-7.2),(-2.2,-7.9),(3.3,-7.1),
                    (7.4,-7.8),(-9.8,5.6),(10.1,5.6),(-4.8,7.44),(5.5,7.7)]:
            self.add((x,0,z),"ball 1.57",model="isle")
            if x*sign==10.5:
                self.add((x,.51,z),"box .4 .4 .4",model="beacon")
            else:
                for i in range(self.rng.randint(1,3)):
                    hx=x-.52+.52*i
                    hz=z+self.rng.uniform(-.48,.48)
                    h=self.rng.uniform(.52,1.1)
                    self.add((hx,.54+h/2,hz),f"box .53 {h} .62",self.rng.choice([IVORY,"ffd983","ffc3a0"]))
                    self.add((hx,.59+h,hz),"box .62 .18 .77",self.rng.choice([RED,"cc3829","d9683d"]))
                    self.add((hx,.76,hz+.313),"box .16 .38 .024",GLASS)
                    self.add((hx,.54+h,hz+.313),"box .13 .13 .026",TAR)
            for dx,dz in [(-1,.22),(.88,-.43),(.64,.73)]:
                self.add((x+dx,.5,z+dz),"ball .09",model="spruce")
        for side in [-1,1]:
            for i in range(8):
                x=side*9.15
                z=-4.5+i*1.25
                self.add((x,0,z),"box .54 .18 1.17","c28854")
                self.add((x,.16,z+.51),"box .22 .44 .2","584038")

    def wavetops(self):
        for i in range(96):
            x,z=self.rng.uniform(-12,12),self.rng.uniform(-6,6)
            self.add((x,-1.195,z),"ball .02",model=self.rng.choice(["foam","wave"]),
                     yaw=self.rng.uniform(-.18,.18))
