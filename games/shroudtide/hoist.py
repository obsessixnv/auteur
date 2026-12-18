"""Make, position and articulate the cast iron machinery and live spans."""
from math import cos,sin

from foundry import Cast
from hoist_iron import portcullis,links,crest,spark,threshold
from hoist_works import wheel,pump,winch,reliquary,token,jib
from shoal import AXLE, chapters
from sitecraft import height


def works():
    levels=chapters()
    widths=sorted({gate["w"] for level in levels for gate in level["gates"]})
    for w in widths:
        yield gate_name(w),portcullis,(w,)
    for name,fn in [("pump",pump),("wheel",wheel),("winch",winch),("plinth",reliquary),
                    ("chain",links),("front",crest),("pass",threshold)]:
        yield name,fn,()
    arm=next(p["x"] for p in levels[0]["fixtures"]if p["style"]=="jib")-levels[0]["links"][0]["a"][0]
    yield "jib",jib,(arm,)
    for name in ("vial","heart","edge"):
        yield name,token,(name,)
    for name in ("shot","silver"):
        yield name,spark,(name=="shot",)


def gate_name(width):
    return "lock"+str(round(width*100))


def art(models):
    for name,fn,args in works():
        m=Cast()
        fn(m,*args)
        m.save(models,"hoist_"+name,"Shroudtide tideworks "+name)


def spans(site,id,prefix,model,n,*,loop=False,velocity=False,strength=1.0,opacity=False):
    """Points use a common world space. A neighbouring pair shares an anchor."""
    count=n if loop else n+1
    site.values({prefix+"_show":0})
    for i in range(count):
        fields="xyzuvw" if velocity else "xyz"
        site.values({key:0 for key in fields},prefix+str(i)+"_")
    for i in range(n):
        def drive(k):
            return " ".join(f"{a} {prefix}{k}_{a}" for a in "xyz")
        def set_field(field,value):
            site.lines.append(f"{id+i}.{field} {value}")
        set_field("mount",6199)
        set_field("model",f"models/hoist_{model}.gltf")
        set_field("show",prefix+"_show")
        set_field("slide",drive(i))
        set_field("span","6199 0 0 0")
        set_field("end_slide",drive((i+1)%count))
        set_field("emission",f"{strength} {strength} {strength} mask")
        if opacity:set_field("additive","on")


def place(site,layout):
    for i,g in enumerate(layout["gates"]):
        p=g["x"],height(layout,g["x"],g["z"]),g["z"]
        site.body(6100+i,"hoist_"+gate_name(g["w"]),p,glow=1.82,mask=True)
    for i,fixture in enumerate(layout["fixtures"]):
        kind=fixture["style"]
        x,z=fixture["x"],fixture["z"]
        y=height(layout,x,z)
        p=x,y,z
        a=fixture["yaw"]
        q=0,sin(a*.5),0,cos(a*.5)
        id=6110+3*i
        if kind=="relic":
            name=layout["tools"][fixture["slot"]][2]
            site.body(id,"hoist_plinth",p,q)
            site.body(id+1,"hoist_"+name,(x,y+.874,z),q,glow=3.1,mask=True,
                      light=(1,.673,.367,1810,2.4))
        elif kind=="pump":
            site.body(id,"hoist_pump",p,q,glow=3.6,mask=True)
            site.body(id+1,None,(x,y+1.236,z),shape="ball .001",
                      light=(1,.621,.28,12560,3.54))
        elif kind=="winch":
            site.body(id,"hoist_winch",p,q,glow=1.38,mask=True)
            axis=(x+AXLE[1]*sin(a),y+AXLE[0],z+AXLE[1]*cos(a))
            site.body(id+1,"hoist_wheel",axis,q,glow=4.5,mask=True,
                      light=(1,.559,.259,3750,2.69))
            site.values({"wheel"+str(i):0})
        elif kind=="jib":
            site.body(id,"hoist_jib",p,q,glow=2.58,mask=True)
            site.values({"jib"+str(i):0})
            link=layout["links"][fixture["slot"]//2]
            u,v=link["a" if fixture["slot"]%2==0 else "b"]
            site.body(id+1,None,(u,y+2.8,v),shape="ball .001",
                      light=(.412,.79,.84,6220,3.11))
    if site.index!=3:
        x,z=layout["exit"]
        site.body(6181,"hoist_pass",(x,height(layout,x,z)+.019,z),glow=2.9,mask=True)
    site.body(6198,"cut_dart",glow=1.13,mask=True)
    site.body(6199,None,(0,0,0),shape="ball .001")
    site.values(dict(pay_count=0,pay_return=0))
    spans(site,6200,"pay","chain",40,velocity=True,strength=1.73)
    spans(site,6250,"edge","silver",6,opacity=True,strength=1.16)
    if site.index==3:
        spans(site,6300,"surf","front",44,loop=True,strength=1.57)
        spans(site,6350,"well","silver",38,loop=True,strength=1.56,opacity=True)
    else:
        for i,(role,*_other) in enumerate(layout["spawnlist"]):
            if role==2:
                spans(site,6400+i,"ball"+str(i)+"_","shot",1,strength=3.21,opacity=True)
