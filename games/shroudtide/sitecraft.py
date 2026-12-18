"""Scene layout and initial save state for an empty Auteur project."""
from pathlib import Path


def data(*values):
    return " ".join(f"{n:.9g}" if isinstance(n,float) else str(n) for n in values)


def height(layout, x, z):
    for slab in layout["floors"]:
        if slab["x0"] <= x <= slab["x1"] and slab["z0"] <= z <= slab["z1"]:
            t=(z-slab["z0"])/(slab["z1"]-slab["z0"])
            return slab["y0"]*(1-t)+slab["y1"]*t
    raise ValueError(f"{layout['level']} has no ground at {x},{z}")


CARRY = dict(vials=3,carried=0,attempts=0,slain=0,escapes=0,wounds=0,
             hooks=0,crossed=0,spills=0,paralysed=0,active=0,rested=0)

VITALITY = [84,152,91,1570]
DIVER_LIFE = [120,148]


def initial(layout, chapter):
    x,z=layout["spawn"]
    y=height(layout,x,z)
    state=dict(CARRY)
    state.update(chapter=chapter,checkpoint=0,departure=0,started=int(chapter>0),
                 paused=0,hidden=0,clock=0,film=2 if chapter else 0,elapsed=0,flags=0,
                 choice=0,win=0,ready=0,open_air=0,step_back=0,aspect=0,camera_x=x,camera_z=z+5.4,
                 camera_y=y+2.32,azimuth=0,slope=.154,shudder=0,fx=0,scope=0,
                 toast=0,notice=0,prompt=0,way=0,heading=0,game_over=0,
                 x=x,y=y,z=z,yaw=0,vx=0,vz=0,distance=0,hp=DIVER_LIFE[0],breath=100,
                 flasks=CARRY["vials"],reserve=0,drink_timer=0,rest_index=-1,
                 strain=0,lock=-1,view_lost=0,victim=-1,victim_time=0,
                 action=0,age=0,span=1,impact=-1,queue=0,queue_left=0,recovery=0,
                 heat=0,charge=0,torn=0,freeze=0,pulse=0,axis=0,
                 previous_harpoon=0,previous_split=0,
                 station=-1,work_x=x,work_z=z,work_yaw=0,work_pan=0,work_view=0,
                 link=-1,bait=-1,tension=0,air=0,start_x=x,start_y=y,start_z=z,
                 end_x=x,end_y=y,end_z=z,aim_x=x,aim_y=y+1.3,aim_z=z-5,
                 dart_x=x,dart_y=y,dart_z=z,hooked=0,chain_age=0,chain_length=0,
                 tide=0,branch=0,phase=1,waterline=0,grace=0,focus=6,iris=0,
                 decision=0,damage=0,falls=0,clean_time=0,marked=0,rip=0,hint=0)
    for i, _gate in enumerate(layout["gates"]):
        state["lift"+str(i)]=0
    return state


def residents(layout):
    rows=[]
    for i,(species,x,z,group) in enumerate(layout["spawnlist"]):
        rows.append(dict(x=x,y=height(layout,x,z),z=z,yaw=3.141592653589793,
                         pace=0,vx=0,vz=0,hp=VITALITY[species],mode=0,age=0,
                         wait=23+4*(i%4),awake=0,stagger=0,shield=int(species==1),
                         broken=0,serial=0,stroke=0,scar=0,sway=0,marked=0,grip=0,
                         tx=x,ty=0,tz=z,delay=0,seen=0,guard=0,flight=0,
                         hit=0,hit_yaw=0,retreat=0,block=0,down=0))
    return rows


class Site:
    def __init__(self,root,layout,index):
        self.root=Path(root)
        self.layout=layout
        self.level=layout["level"]
        self.index=index
        self.ids={1}
        self.lines=[]
        initial_state=initial(layout,index)
        x,y,z=initial_state["x"],initial_state["y"],initial_state["z"]
        self.lines.extend(["1.view 51","1.position "+data(x,y+2.41,z+5.4),
                           "1.target "+data(x,y+1.38,z-2.0)])
        self.values(initial_state)
        for i,row in enumerate(residents(layout)):
            self.values(row,"foe"+str(i)+"_")

    def values(self,values,prefix=""):
        self.lines.extend(f"value.{prefix}{key} {data(value)}" for key,value in values.items())

    def body(self,id,model,p=(0,-55,0),q=(0,0,0,1),*,colour=None,rough=None,light=None,
             glow=None,mask=False,additive=False,relief=None,flow=None,shape=None):
        if id in self.ids:
            raise ValueError(f"Duplicate body {id} in {self.level} at {model}")
        self.ids.add(id)
        def field(name,*items):
            self.lines.append(f"{id}.{name} "+data(*items))
        field("body","static")
        field("shape",shape or "box .02 .02 .02")
        field("position",*p)
        field("collision","off")
        if tuple(q)!=(0,0,0,1):
            field("rotation",*q)
        if model:
            field("model",f"models/{model}.gltf")
        if colour is not None:
            field("colour",*colour)
        if rough is not None:
            field("roughness",rough)
        if light is not None:
            field("light",*light)
        if glow is not None:
            if isinstance(glow,(float,int)):
                glow=(glow,glow,glow)
            field("emission",*glow,*(["mask"] if mask else []))
        if additive:
            field("additive","on")
        if relief is not None:
            field("relief",relief)
        if flow is not None:
            field("flow",*flow)
        return id

    def write(self,path):
        Path(path).write_text("\n".join([*self.lines,"world.complete",""]))


def campaign(chapters):
    lines=["levels 1"]
    for i,layout in enumerate(chapters):
        layout["world"]="scene.world" if i==0 else layout["level"]+".world"
        lines.append(f"level {layout['level']} {layout['world']}")
    lines.extend(f"carry {k}" for k in CARRY)
    for here,there in zip(chapters,chapters[1:]):
        lines.append(f"exit {here['level']} departure {there['level']}")
    lines.extend(f"checkpoint {a['level']} checkpoint" for a in chapters)
    return "\n".join(lines+["levels.complete",""])
