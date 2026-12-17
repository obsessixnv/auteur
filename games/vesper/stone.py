"""A metric masonry kit. Collision extents and authored elevations come from one plan."""
from math import atan, ceil, cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art, Part, X, Y, Z
from keep_mesh import Mason
from keep_castle import Keep

HERE = Path(__file__).resolve().parent
SURFACES = {"pave":("cobblestone_floor_001",3.3)}


def v3(row):
    return " ".join(f"{n:.8g}" for n in row)


def pitch(angle):
    return sin(angle*.5),0,0,cos(angle*.5)


class Plan:
    def __init__(self,root,title,index,spawn,*,inside=False):
        self.root=root
        self.title=title
        self.index=index
        self.spawn=spawn
        self.inside=inside
        self.lines=["world.gravity 0 -9.81 0","90.view 49",
                    "90.position "+v3((spawn[0]+.43,spawn[1]+1.92,spawn[2]+3.35)),
                    "90.target "+v3((spawn[0]+.26,spawn[1]+1.62,spawn[2]-1.32)),
                    "world.horizon models/eclipse.png 360 .668 -.3 blend 8",
                    "world.particles soft","world.reflections on"]
        if index==0:
            self.lines[2:4]=["90.position -1.28 1.6 53","90.target 0 12.25 0"]
        elif index==1:
            self.lines[2:4]=["90.position 1.38 10.36 106.334","90.target 0 11.255 95.678"]
        elif index==3:
            self.lines[2:4]=["90.position -2.279 5.561 46.676","90.target 0 7.952 36.28"]
        elif index==4:
            self.lines[2:4]=["90.position -15.74 6.632 68.24","90.target -9.339 8.668 60.653"]
        self.lines.extend(["world.sun -.36 .44 -.82 .87 .77 1 800",
                           "world.skylight .31", "world.ambient .65 .68 .96 671",
                           "world.fog .105 .10 .152 .029"] if inside else
                          ["world.sun .80 .21 -.41 1 .58 .44 5750",
                           "world.skylight .82","world.ambient .60 .67 .92 825",
                           "world.fog .27 .245 .29 .012"])
        self.next=4000
        self.ground=[]
        self.treads={}
        self.block=[]
        self.entities=[]
        self.lamps=[]
        self.memories=[]
        self.enemies=[]
        self.doors=[]
        self.shades=[]
        self.props={}
        self.exit=(0,-2)
        self.rng=Random(6013+index)
        art.MODELS=root/"models"
        art.MODELS.mkdir(exist_ok=True)
        art.SEED=6608
        self.keep=Keep(root,self.lines)
        shutil.copyfile(HERE/"eclipse.png",art.MODELS/"eclipse.png")

    def emit(self,model,position,*,key=None,size=(.25,.25,.25),yaw=0,rotation=None,solid=False,
             tint=None,rough=None,glow=None,light=None):
        if key is None:
            key=self.next
            self.next+=1
        rec=[("body","static"),("shape","box "+v3(size)),("position",v3(position))]
        if not solid:
            rec.append(("collision","off"))
        if model:
            rec.append(("model",f"models/{model}.gltf"))
        if yaw or rotation:
            rec.append(("rotation",v3(rotation or art.turn(yaw))))
        if light:
            rec.append(("light",v3(light)))
        if tint:
            rec.append(("colour",v3(tint)))
        if rough is not None:
            rec.append(("roughness",str(rough)))
        if glow:
            rec.append(("emission",v3(glow[:3])+(" mask" if len(glow)==3 else "")))
        self.lines.extend(f"{key}.{k} {v}" for k,v in rec)
        return key

    def floor(self,x0,z0,x1,z1,y=0,end=None,*,mat="pave",wet=None,depth=.68,treads=0):
        """One traversable rectangle sloping in Z, from y at z0 to end at z1."""
        assert x1>x0 and z1>z0
        if wet is None:
            wet=.55 if self.index==0 else .58
        end=y if end is None else end
        self.ground.append([x0,z0,x1,z1,y,end])
        steps=max(1,ceil(hypot(z1-z0,end-y)/64))
        across=max(1,ceil((x1-x0)/64))
        if treads:
            assert y>end and steps==across==1
            self.treads[len(self.ground)-1]=treads
        for i in range(steps):
            for j in range(across):
                x=x0+(x1-x0)*(j+.5)/across
                z=z0+(z1-z0)*(i+.5)/steps
                h=y+(end-y)*(i+.5)/steps
                theta=atan((y-end)/(z1-z0))
                size=((x1-x0)/across,depth,hypot(z1-z0,end-y)/steps)
                if treads:
                    import ascent
                    name=ascent.flight(x1-x0,z1-z0,y-end,treads,depth)
                else:
                    name=slab(mat,*size)
                mid=(x,h-cos(theta)*depth*.5,z-sin(theta)*depth*.5)
                outdoor = not treads and self.index in (0,1)
                shade = (.77,.759,.745) if self.index==0 else None
                key=self.emit(name,mid,size=size,rotation=pitch(theta),solid=True,rough=wet,tint=shade)
                if outdoor:
                    from causeway import DEPTH
                    self.lines.append(f"{key}.relief {DEPTH}")

    def elevation(self,x,z):
        for x0,z0,x1,z1,y,end in self.ground:
            if x0-1e-5<=x<=x1+1e-5 and z0-1e-5<=z<=z1+1e-5:
                return y+(end-y)*(z-z0)/(z1-z0)
        raise ValueError(f"{self.title} missing floor under {x}, {z}")

    def exclude(self,x,z,w,d,height=3,*,y=None):
        """Solid walking and view obstruction with rectangular footprint."""
        if y is None:
            y=self.elevation(x,z)
        self.block.append([x-w*.5,z-d*.5,x+w*.5,z+d*.5,y,y+height])

    def scene(self):
        from clearance import posts
        # Pose the feet on individual stair treads. Gameplay, the camera
        # and the masonry generators still walk the continuous six-value ramp.
        slopes=[a+[self.treads[i]] if i in self.treads else a for i,a in enumerate(self.ground)]
        return dict(name=self.title,spawn=self.spawn,ground=slopes,block=self.block,
                    enemies=self.enemies,shrines=self.lamps,memories=self.memories,doors=self.doors,
                    props=self.props,exit=self.exit,posts=posts(self.lines))


class Mapped(Part):
    def __init__(self,material):
        self.base,self.scale=SURFACES[material]
        self.bump=material+"_unit"
        self.mesh=art.Mesh(self.base+"_diff_1k")
        self.finish=material+"_relief"
        for file in (self.base+"_diff_1k.png",self.finish+".png",self.bump+".png"):
            out=art.MODELS/file
            if not out.exists():
                shutil.copyfile(HERE/"materials"/file,out)

    def face(self,points,mat=None,flip=False,normals=None,uvs=None):
        n=art.normal(*points[:3])
        u,v=((0,2) if abs(n[1])>.8 else (0,1) if abs(n[2])>.8 else (2,1))
        uv=[(p[u]/self.scale+.5,p[v]/self.scale+.5) for p in points]
        self.mesh.face(points,uv=uv, normals=normals)

    def save(self,name,desc):
        self.mesh.export(name,desc,normal_map=self.bump,
                         finish_map=self.finish,assembly=True)


def slab(material,w,h,d):
    suffix="_".join(str(round(value*10000)) for value in (w,h,d))
    name=material+"_"+suffix
    if not (art.MODELS/(name+".gltf")).exists():
        m=Mapped(material)
        m.box((0,0,0),(w,h,d))
        m.save(name,"Rain-darkened paving")
    return name
