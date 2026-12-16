"""Build a self-contained Saltline project from the empty Auteur template."""
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"scenes"), str(HERE)]
from workshop import Part, art, paints
import vehicle
import cockpit
import sea
import causeway
import dash
import boatyard
import headlands
import score

if __package__:
    from . import route
else:
    import route


RIG = dict(truck=dict(mass=2300, size=(2.12,1.12,4.8), axle=1.63, track=.98,
                     mount=.29, rest=.79, radius=.47, hitch=(0,.186,-2.53), displacement=.24),
           van=dict(mass=1680, size=(1.96,1.34,4.36), axle=1.46, track=.88,
                    mount=.245, rest=.63, radius=.36, hitch=(0,.022,-2.31), displacement=.20),
           limit=7200, safe=210, sea=sea.LEVEL, slip=213, deck=route.height(213), grade=.206,
           grip=.94, waves=sea.WAVES)
METRICS = ("elapsed end route speed contact upright angle offset height vanrange vanspeed vanup "
           "tension length hooked rescued strain load truck_wet van_wet slack ready operator loose").split()
VALUES = [name for name in METRICS if name not in dash.VALUES]+["retry","view","focus","camx","camz"]
VALUES += [prefix+"_"+name for prefix in ("truck","van") for name in ("parked","x","y","z")]
VALUES += [prefix+str(index) for index in range(10,18) for prefix in ("travel","roll")]


def vec(values):
    return " ".join(f"{n:.9g}" for n in values)


def vehicles(lines):
    vehicle.wheel("wheel",RIG["truck"]["radius"],.36)
    vehicle.wheel("vanwheel",RIG["van"]["radius"],.30,True)
    truck=Part()
    vehicle.undercarriage(truck,False)
    vehicle.cab(truck)
    vehicle.nose(truck,RIG["truck"]["hitch"])
    vehicle.bed(truck)
    truck.export("rescue","North Reach 07 coastal recovery truck with a nose winch")
    vehicle.ambulance()
    for parent,label,rig,tire in [(2,"rescue","truck","wheel"),(3,"ambulance","van","vanwheel")]:
        lines += [f"{parent}.model models/{label}.gltf", f"{parent}.emission 4 3 2 mask"]
        c=RIG[rig]
        for i in range(4):
            part=10+(parent-2)*4+i
            hub=((1 if i%2 else -1)*c["track"], c["radius"]-c["mount"]-c["rest"],
                 (1 if i>=2 else -1)*c["axle"])
            steer="-y angle " if i<2 and parent==2 else ""
            lines += [f"{part}.mount {parent}",f"{part}.model models/{tire}.gltf",
                      f"{part}.position "+vec(hub),f"{part}.slide y travel{part}",
                      f"{part}.rotate {steer}x roll{part}"]
    rope=Part()
    rope.pipe((0,0,.001),(0,0,-1.001),.032,"rope",10)
    rope.pipe((0,0,-.052),(0,0,-.20),.034,"orange",10)
    for z in (-.05,-.2):
        rope.pipe((0,0,z),(0,0,z-.033),.035,"stripe",10)
    rope.export("towline","Braided rescue line with high visibility witness bands")
    for i in range(10):
        part=20+i
        lines += [f"{part}.mount 2",f"{part}.position "+vec(RIG["truck"]["hitch"]),
                  f"{part}.span 3 "+vec(RIG["van"]["hitch"]),f"{part}.model models/towline.gltf",
                  f"{part}.section "+vec((i/10,(i+1)/10)),f"{part}.sag slack",f"{part}.show hooked"]


def cab_drive(path):
    """Keep the original driver inputs and work the two camera buttons."""
    header,*source=(path/"takes/rescue.log").read_text().splitlines()
    events={int(t):keys for t,keys in (line.split(" ",1) for line in source)}
    for tick,key in ((303,"cab"), (550,"cab"), (772,"cab"), (1230,"camera"),
                     (1467,"camera"), (1668,"cab"), (1847,"cab")):
        for t,change in ((tick,"+"),(tick+1,"-")):
            events[t]=events.get(t,"1")+" "+change+key
    lines=[header]+[f"{t} {keys}" for t,keys in sorted(events.items())]
    (path/"takes/cab.log").write_text("\n".join(lines)+"\n")


def recover_drive(path):
    """Keep the second cab driver's entire approach through the loose-line alarm."""
    events=(path/"takes/overrun.log").read_text().splitlines()[1:]
    result,*changes=(HERE/"drives/recover.log").read_text().splitlines()
    start=int(changes[0].split()[0])
    prefix=[line for line in events if int(line.split()[0])<start]
    (path/"takes/recover.log").write_text("\n".join([result,*prefix,*changes])+"\n")


def build(path):
    subprocess.run([ROOT/"auteur","new",path,"--template","empty"],check=True)
    (path/"play.keys").write_text("""enter start
w gas
s back
a left
d right
space brake
e reel
q pay
c camera
v cab
h hud
r reset
up gas
down back
left left
right right
i reel 2
k pay 2
pad_south gas
pad_east brake
pad_north back
pad_west reel
pad_start start
pad_up pay
pad_down reset
pad_axis_x steer
pad_left left
pad_right right
""")
    (path/"game.levels").write_text("levels 1\nlevel coast scene.world\nexit coast retry coast\nlevels.complete\n")
    lines=["world.gravity 0 -9.81 0","90.view 48","90.position 3.531 5.2 -5.035","90.target .91 4.32 .637"]
    lines.extend(f"value.{key} 0" for key in VALUES)
    def body(key, size, pos, rotation=None, mass=None):
        lines.extend([f"{key}.body "+("dynamic" if mass else "static"),f"{key}.shape box "+vec(size),
                      f"{key}.position "+vec(pos)])
        if mass:
            lines.append(f"{key}.mass {mass}")
        if rotation:
            lines.append(f"{key}.rotation "+vec(rotation))
    car,van = RIG["truck"],RIG["van"]
    body(2,car["size"],(0,route.height(0)+car["rest"]+car["mount"],0),mass=car["mass"])
    slope = -math.atan(RIG["grade"])
    vanpos = route.offset(route.station(228),(0,math.cos(slope),math.sin(slope)),van["rest"]+van["mount"])
    body(3,van["size"],vanpos,(0,math.cos(.5*slope),math.sin(.5*slope),0),van["mass"])
    route.road(body)
    art.MODELS=path/"models"
    art.MODELS.mkdir(exist_ok=True)
    art.SEED=702
    paints()
    shutil.copy(HERE/"dawn.png", art.MODELS)
    lines += ["world.horizon models/dawn.png 180 .783 0","world.sun -.27 .23 -1 1 .705 .39 6250",
              "world.skylight .73", "world.ambient .65 .79 1 1010", "world.fog .156 .20 .245 .009",
              "world.reflections on", "world.particles soft"]
    vehicles(lines)
    sea.build(lines,body,RIG["sea"])
    causeway.build(lines,body)
    headlands.build(lines,body)
    boatyard.build(lines,body)
    dash.build(path,lines)
    score.build(path,lines)
    cockpit.build(lines)
    (path/"scene.world").write_text("\n".join(lines)+"\nworld.complete\n")
    rules = [f"function setup() {{return {json.dumps(RIG)}}}"]
    rules.extend((HERE/(name+".ts")).read_text() for name in ("chassis","camera","display","recovery","radio","interior"))
    (path/"rules/main.ts").write_text("\n".join(rules))
    manifest=json.loads((path/"auteur.json").read_text())
    manifest["title"]="Saltline"
    (path/"takes/smoke.log").unlink()
    manifest["cases"]={}
    for take in sorted(HERE.glob("*.log")):
        ticks,result=take.read_text().splitlines()[0].split()[1:]
        shutil.copy(take,path/"takes")
        manifest["cases"][take.stem]=dict(inputs="takes/"+take.name,ticks=int(ticks),expect=result,
                                           measure=METRICS,physics={"speed":36,"spin":10})
    manifest["cases"]["reset"]["require"]=["exit coast retry coast"]
    cab_drive(path)
    manifest["cases"]["cab"]=dict(manifest["cases"]["rescue"],inputs="takes/cab.log")
    recover_drive(path)
    ticks,result=(path/"takes/recover.log").read_text().splitlines()[0].split()[1:]
    manifest["cases"]["recover"]=dict(manifest["cases"]["overrun"],inputs="takes/recover.log",
                                     ticks=int(ticks),expect=result)
    if (HERE/"PLAY.md").is_file():
        shutil.copy(HERE/"PLAY.md",path)
    (path/"auteur.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":
    build(Path(sys.argv[1]).absolute())
