"""Optional two-person counterweight gallery for Clocktower."""
import json
from pathlib import Path

import clock
from vista import vista

HERE=Path(__file__).resolve().parent


def enamel(dest,name,width,depth,plate=0):
    """The numbered faces and the arrows belong to the collision slabs."""
    ink,gold,milk=clock.INK,clock.GOLD,clock.MILK
    if plate:
        p=clock.Press(256,256)
        base=gold if plate==1 else clock.RED
        for radius,colour in [(115,ink),(106,milk),(100,base),(87,ink)]:
            p.stroke((128,128),(128,128),2*radius,colour)
        p.text(str(plate),128,128,109,milk,18)
        for x in (19,237):
            for y in (19,237):
                p.stroke((x,y),(x,y),17,ink)
                p.stroke((x,y),(x,y),10,milk)
    else:
        p=clock.Press(600,267)
        base=(39,101,117)
        for y in range(0,p.h,30):
            p.stroke((0,y),(600,y),3,ink)
            p.stroke((0,y+3),(600,y+3),2,(60,134,143))
            for x in range(10,600,145):
                p.stroke((x,y+15),(x,y+15),4,gold)
        for sign,colour in [(-1,gold),(1,clock.RED)]:
            for i in range(4):
                x,y=300+sign*(134-15*i),17+29*i
                points=[(x-22*sign,y+4),(x,y-8),(x+3*sign,y+16)]
                p.path(points,12,ink)
                p.path(points,7,colour)
    clock.paint.picture(name,p.w,p.h,([p.colour(x,y,base) for x in range(p.w)] for y in range(p.h)))
    for suffix,colour in [("finish",(255,170,28)),("relief",(128,128,255))]:
        clock.paint.picture(name+"-"+suffix,4,4,[[colour]*4]*4)
    mesh=clock.forms.Mesh().plank((width,.24,depth),(width,depth))
    for i,(x,_,z) in enumerate(mesh.positions):
        if mesh.normals[i][1]>.99:
            mesh.uv[i]=(.5-x/width,.5-z/depth)
    mesh.save(name,name)
    (dest/(name+".recipe")).write_text("provider fixture\nprompt NORD enamel hoist deck "+name+"\n"
                                       f"seed {clock.express.SEED}\nscale 1\ntriangles 12\ncost 0\n")


def deck(dest):
    text=[]
    def box(body,shape,position,colour):
        text.extend([f"{body}.body static",f"{body}.shape box {shape}",f"{body}.position {position}",
                     f"{body}.colour {colour}"])
    def slab(body,left,right,near,far,name="",plate=0):
        width,depth=right-left,far-near
        box(body,f"{width:.3f} .24 {depth:.3f}",f"{(left+right)/2:.3f} -.12 {(near+far)/2:.3f}","1 1 1" if name else ".16 .43 .48")
        if name:
            enamel(dest,name,width,depth,plate)
            text.append(f"{body}.model post/{name}.gltf")
    slab(1,-5,5,-5,-.55,"arrows")
    slab(204,-5,5,.95,3)
    slab(205,-5,-3.18,-.55,.95)
    slab(206,-1.72,1.72,-.55,.95)
    slab(207,3.18,5,-.55,.95)
    slab(202,1.72,3.18,-.55,.95,"amber-switch",1)
    slab(203,-3.18,-1.72,-.55,.95,"red-switch",2)
    brass,sea,ivory=".95 .63 .18",".07 .37 .42","1 .92 .72"
    box(200,".13 1.19 .22","-1.2 .595 1.88",brass)
    box(208,".56 .20 .64","-1.2 .10 1.88",sea)
    box(209,".38 .12 .44","-1.2 .26 1.88",brass)
    for i,x in enumerate([-4.9,-3,-1,1,3,4.9]):
        box(210+i,".12 .89 .12",f"{x} .445 2.9",sea)
        box(220+i,".16 .10 .16",f"{x} .90 2.9",brass)
    box(230,"9.8 .07 .07","0 .73 2.9",ivory)
    box(231,"9.8 .08 .08","0 .32 2.9",sea)
    for i,x in enumerate([-4.9,4.9]):
        for j,z in enumerate([.9,-1.1,-3.1,-4.9]):
            box(240+10*i+j,".12 .89 .12",f"{x} .445 {z}",sea)
            box(244+10*i+j,".16 .10 .16",f"{x} .90 {z}",brass)
        box(260+i,".07 .07 7.8",f"{x} .73 -1",ivory)
        box(262+i,".08 .08 7.8",f"{x} .32 -1",sea)
    return "\n".join(text)+"\n"


def gallery_world(root):
    yard=(root/"yard.world").read_text()
    # Keep both articulated workers and their step tuning. The yard has
    # only one live walker, so give Red her own complete footprint history.
    rigs=yard[yard.index("value.period "):yard.index("700.body static")]
    workers=[]
    for row in rigs.splitlines():
        key,*values=row.split()
        if key.startswith("value.p1_"):
            for seat,x in ((1,"1.1"),(2,"-1.1")):
                field=key.removeprefix("value.p1_")
                default={"x":x,"z":"-3"}.get(field[0],values[0])
                workers.append(f"value.p{seat}_{field} {default}")
        elif key in ("12.position","112.position"):
            x="1.1" if key=="12.position" else "-1.1"
            workers.append(f"{key} {x} {values[1]} -3")
        else:
            workers.append(row)
    text=yard[:yard.index("1.body static")]+"\n".join(workers)+"\n"+deck(root/"post")
    text+="""
4.body dynamic
4.shape box 2.4 .23 .256
4.position 0 1.19 1.88
4.model post/express.gltf
4.mass 19
201.joint revolute 200 4
201.anchor1 0 .595 0
201.anchor2 -1.2 0 0
201.axis 0 0 1
201.limits -.1 1.24
201.motor 450 790 165 .298 0
"""
    text+=yard[yard.index("8200.body dynamic"):yard.index("sound.tick ")].replace("-1.278","1.88")
    text+="".join(row+"\n" for row in yard.splitlines() if row.startswith("sound."))
    text+="""
90.view 56
90.position 0 6.75 -6.5
90.target 0 .95 -.45
value.stage 4
value.order 1
value.posted 1
value.solo 0
value.guided 0
value.drive 0
value.docked 0
value.raised 0
value.retry 0
value.latched 0
value.amber_winding 0
value.red_winding 0
"""
    text+=vista()+"world.complete\n"
    (root/"gallery.world").write_text(text)
    (root/"gallery.levels").write_text("levels 1\nlevel gallery gallery.world\ncheckpoint gallery raised\nlevels.complete\n")


def shift(rows,offset):
    return [f"{int(t)+offset} {rest}" for t,rest in (row.split(" ",1) for row in rows)]


def takes(root,cases):
    def add(name,rows,ticks,success=True,require=None):
        path=f"takes/{name}.log"
        (root/path).write_text("\n".join(rows)+"\n")
        spec=dict(inputs=path,ticks=ticks,expect="won" if require else "unfinished",
                  measure=["amber_winding","red_winding","drive","raised","docked","latched","posted"])
        if require:
            spec["require"]=require+["outcome won 160"]
        else:
            spec["stage"]="gallery"
        spec["checks"]={"bypass.hoist":"Both workers wind the clock and let the lever settle."} if success else {
            "bypass.idle":"One missing pair of boots must keep the load parked."}
        cases[name]=spec

    # End the first approach before the visitor's retry. Leave enough
    # time for a successful alternative to arrive in the gallery.
    path="takes/off-center.log"
    (root/path).write_bytes((HERE/"off-center.log").read_bytes())
    cases["off-center"]=dict(inputs=path,ticks=4050,expect="dropped",outcomes=["dropped","posted"],
                             require=["exit yard arrived freight tick 2321"],
                             measure=["bump","dropped","posted"])
    route=(HERE/"hoist.log").read_text().splitlines()
    add("hoist-plates",route,1050)
    # First-time players can take the suggested turn in place (0.9 s),
    # pause, then walk straight for 8.6 s. The two starts may differ.
    add("hoist-cues",[
        "90 1 +left","144 1 -left","185 2 +right","210 1 +forward","239 2 -right",
        "260 2 +forward","726 1 -forward","776 2 -forward",
        "920 1 +grab +fire","930 2 +grab +fire"],1220)
    add("hoist-alone",[row for row in route if row.split()[1]=="1"],1050,False)
    add("hoist-wrong",[row.replace("right","left") for row in route],1050,False)
    add("hoist-straight",[row.replace(" +left","").replace(" +right","") for row in route
                          if "-left" not in row and "-right" not in row],1050,False)
    add("hoist-slip",route+["856 2 -grab -fire","1045 2 +grab +fire"],1320)
    add("hoist-late",[row.replace("780 2","910 2") for row in route],1150)

    duo=cases["duo"]
    base=(root/duo["inputs"]).read_text().splitlines()
    # Book the route at the rack, then replay the untouched duo delivery.
    dock=3044
    freight=[row for row in base if int(row.split()[0])<dock]
    tower=base[len(freight):]
    book=["1510 1 +hoist","1511 1 -hoist"]
    prefix=sorted(freight+book,key=lambda row:int(row.split()[0]))
    cancel=sorted(prefix+["1530 1 +hoist","1531 1 -hoist"],key=lambda row:int(row.split()[0]))
    path="takes/hoist-cancel.log"
    (root/path).write_text("\n".join(cancel+tower)+"\n")
    cases["hoist-cancel"]=dict(duo,inputs=path)
    for name,retry in [("hoist",0),("hoist-retry",707)]:
        rows=prefix.copy()
        checks=[f"exit freight transfer gallery tick {dock}"]
        if retry:
            rows+=shift(route[:-2]+["706 1 +retry","707 1 -retry"],dock)
            checks.append(f"exit gallery retry gallery tick {dock+retry}")
        rows+=shift(route,dock+retry)
        rows+=shift(["0 1 -grab -fire","0 2 -grab -fire"],dock+retry+954)
        rows+=shift(tower,retry+954)
        checks+=[f"checkpoint raised tick {dock+retry+838} local 838",
                 f"exit gallery latched tower tick {dock+retry+954}"]
        add(name,rows,duo["ticks"]+retry+954,require=checks)


def install(root,config,patch):
    gallery_world(root)
    patch(root/"play.keys",("r retry\n","r retry\ng hoist\n"))
    patch(root/"freight.world",("value.delivered 0","value.delivered 0\nvalue.transfer 0\nvalue.via_hoist 0"))
    patch(root/"rules/freight.ts",("  const together=", "  const hoist=chooseHoist(w,a,solo);\n  const together="),
          ('w.set("delivered",1);','w.set(hoist?"transfer":"delivered",1);'))
    patch(root/"game.levels",("level tower tower.world","level tower tower.world\nlevel gallery gallery.world"),
          ("levels.complete","exit freight transfer gallery\nexit gallery retry gallery\n"
                             "checkpoint gallery raised\nexit gallery latched tower\nlevels.complete"))
    (root/"rules/gallery.ts").write_text((HERE/"gallery.ts").read_text())
    path=root/"extensions/bypass/extension.json"
    ext=json.loads(path.read_text())
    common=[{"event":"control:amber","min":1},{"event":"control:red","min":1},{"event":"clipped","max":0}]
    ext["tools"]["hoist"]=dict(description="Check the last paired winding and the lift checkpoint",
        stage="gallery",visit="last",case="hoist",checks=common+[
            {"value":"drive","reduce":"max","min":100},{"value":"docked","reduce":"max","min":19},
            {"event":"checkpoint","min":1,"max":1},
            {"event":"contact:22:202","min":1},{"event":"contact:32:202","min":1},
            {"event":"contact:122:203","min":1},{"event":"contact:132:203","min":1}])
    ext["tools"]["idle"]=dict(description="Check an unstaffed switch prevents the lift",
        stage="gallery",case="hoist-alone",checks=common+[
            {"value":"drive","reduce":"max","max":0},{"event":"checkpoint","max":0}])
    path.write_text(json.dumps(ext,indent=2)+"\n")
    takes(root,config["cases"])
    with (root/"PLAY.md").open("a") as f:
        f.write("""
## Counterweight gallery

At the rack in duo mode, tap **G** before lifting to add the hoist after the dock.
Tap again to cancel. Switching to solo or restarting the delivery clears the choice.
Leave G alone for the direct trip to the tower.

Walk to both numbered switches. Amber uses **A/D** to turn and **W/S** to
walk. Red turns with **Left/Right** and walks with **Up/Down**. Each bottom
prompt suggests one key and an approximate duration. Stop and wait for both
feet to settle. Hold **E** on 1 and **Enter** on 2 until the tower appears.
Letting go lowers the case. **R** restarts just the gallery.
""")
