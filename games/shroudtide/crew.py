"""An articulated watch of leadsmen, bell divers and powder keepers."""
from crew_harness import heart,skirts,upper,forearm,fist,thigh,shank,shoe
from crew_iron import hook,anchor,gun,shield
from crew_mask import bell,lead,keeper
from foundry import Cast
from saltern import patina


def pattern(role):
    name=("leadsman","bellman","keeper")[role]
    yield (0,),"coat",heart,(role,)
    yield (1,),"skull",(lead,bell,keeper)[role],()
    yield (2,),"flap_l",skirts,(role,-1)
    yield (3,),"flap_r",skirts,(role,1)
    yield (4,7),"sleeve",upper,(role,)
    yield (5,8),"gauntlet",forearm,(role,)
    yield (6,9),"hand",fist,(role,)
    yield (10,13),"thigh",thigh,(role,)
    yield (11,14),"shin",shank,(role,)
    yield (12,15),"boot",shoe,(role,)
    yield (16,),("pike","grapnel","flint")[role],(hook,anchor,gun)[role],()
    if name=="bellman":
        yield (17,),"shield",shield,()


def model(role,name):
    return "watch_"+str(role)+"_"+name


def shapes(models):
    for role in range(3):
        for _,name,mould,args in pattern(role):
            m=Cast()
            mould(m,*args)
            m.save(models,model(role,name),"Harbour watch "+mould.__name__+" "+name)
    m=Cast()
    hook(m,veteran=True)
    m.save(models,"watch_veteran","Harbour watch pike with twin amber bands")


def art(models):
    patina(models)
    shapes(models)


def place(site,layout):
    for i,(role,*_other) in enumerate(layout["spawnlist"]):
        if role==3:continue
        for slots,name,_mould,_args in pattern(role):
            for slot in slots:
                id=200+22*i+slot
                lit=(1.03,1.08,1.12) if slot in (1,16) else (1.42,1.54,1.86) if slot==17 else None
                pike=slot==16 and i in layout["veterans"]
                site.body(id,"watch_veteran" if pike else model(role,name),glow=lit,mask=lit is not None)
                if slot in (12,15):
                    site.lines.append(f"{id}.capsule_shadow .082 .93 0 -.046 .021 0 -.047 -.172")
        site.values({"present":0,"walk":0,"dir":0,"latch":0,
                     **{side+key:0 for side in ("left_","right_")
                        for key in ("x","y","z","yaw","offset","time","step")}},
                    "watch"+str(i)+"_")
