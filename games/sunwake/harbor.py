"""Sunwake's miniature coastal towns. Use Auteur's existing glTF and atlas writer."""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

import fleet
import ocean
import village

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scenes"))
from look.stylised import build as art

IVORY = "fff4cf"
TAR = "152940"
GLASS = "255373"
RED = "f24929"
GOLD = "ffb311"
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
    fleet.models(art)
    ocean.wind(art)
    ocean.headlands(art,SEED)
    ocean.gull(art)
    ocean.wakes(art)
    village.models(art)
    turned("buoy","Floating striped navigation buoy",[
        (-.26,0,TAR),(-.16,.16,RED),(-.09,.18,IVORY),(-.02,.18,RED),
        (.02,.13,RED),(.05,.055,GOLD),(.056,0,TAR)],10)
    # A thin painted marker one metre above its tiny submerged anchor.
    # This leaves the collision plane of the three dynamic hulls clear.
    for name,color,w,d in (("lit",GOLD,.29,.12),("target",IVORY,.29,.12),
                            ("rope","ffe27a",.18,.065),
                            ("wave","85deda",.29,.032),("foam","d2f9e3",.16,.025)):
        mesh = art.Mesh()
        mesh.face([(-w/2,1,-d/2),(-w/2,1,d/2),(w/2,1,d/2),(w/2,1,-d/2)],color)
        mesh.export(name,"Floating paint on water")
    for name,length in (("short",10.1),("long",17.8)):
        mesh = art.Mesh()
        # A low floating hawser between the buoys keeps the sea open beyond.
        for i in range(6):
            def point(x,j):
                a = tau*j/6
                y,z = -.073+.036*cos(a),.036*sin(a)
                return (x,y,z) if name=="long" else (-z,y,x)
            x = length/2
            mesh.face([point(-x,i),point(-x,i+1),point(x,i+1),point(x,i)],"a97548")
        mesh.export(name,"Tarred buoy line")
    art.palette()


class Harbor:
    def __init__(self, path, stage, course):
        self.coast = []
        self.body_id = 101
        self.rng = Random(SEED+stage)
        self.text = ["world.gravity 0 0 0","world.contacts fresh","world.substeps 8",
                     "90.view 40","90.position 5.1 2.45 6.9" if stage==1 else "90.position 0 15.4 9.1",
                     "90.target 8.85 1.75 0" if stage==1 else "90.target 0 0 0"]
        start, end, gate, shoals = course
        x,z = start
        sign = 1 if end[0]>x else -1
        for key,value in dict(stage=stage,close=0,focus=0,solo=1,score=0,passed=0,reset=0,elapsed=0,lit=0,
                              joined=0,linked=0,breaks=0,signal=0,moored=0,done=0,
                              gate_x=gate[0],gate_z=gate[1],goal_x=end[0],goal_z=end[1]).items():
            self.text.append(f"value.{key} {value}")
        for sound in ("ocean","tune","gong","chime","snap","horn","sunrise"):
            self.text.append(f"sound.{sound} sounds/{sound}.wav")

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
            self.add((x,-2,z),"ball .04",model="starboard" if i%2 else "port",key=70+i)
        # Buoy lines mark the boundary. The dynamic centres
        # stay on the same plane. Effects use decorative meshes above it.
        for side in (-1,1):
            for axis,limit,width in (("x",8.8,10.05),("z",5.05,17.8)):
                pos=(side*limit,0,0) if axis=="x" else (0,0,side*limit)
                shape="box .15 .32 10.1" if axis=="x" else "box 17.8 .32 .15"
                self.add(pos,shape,model="short" if axis=="x" else "long")
                for i in range(-int(width/2),int(width/2)+1):
                    edge=(side*limit,0,i) if axis=="x" else (i,0,side*limit)
                    self.add(edge,"ball .195",model="buoy")
        for xx,zz in shoals:
            self.add((xx,0,zz),"ball .89",model="reef")
        village.populate(self,sign,end)
        self.add((0,-.93,0),"box 34 .04 28",model=ocean.surface(art,stage,self.coast),key=101)
        for depth,model in ((24,"cape"),(39,"ridge")):
            self.add((0,0,-depth),"ball .1",model=model)
        for i in range(3):
            self.add((5+i*.82,3.18+i*.16,-2-i*.66),"ball .02",model="gull",key=80+i)
        self.wavetops()
        self.text.append("world.complete")
        path.write_text("\n".join(self.text)+"\n")

    def add(self,pos,shape,color=None,model=None,key=None,dynamic=False,yaw=0):
        if model in ("reef","isle"):
            self.coast.append((pos[0],pos[2],.99 if model=="reef" else 1.96))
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

    def wavetops(self):
        for i in range(96):
            x,z=self.rng.uniform(-12,12),self.rng.uniform(-6,6)
            self.add((x,-1.195,z),"ball .02",model=self.rng.choice(["foam","wave"]),
                     yaw=self.rng.uniform(-.18,.18))
