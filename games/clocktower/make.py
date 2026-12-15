"""Rehearse a wider delivery with a separate moving load in the depot and on the lift."""
import argparse
import hashlib
import json
import math
import struct
import wave
from pathlib import Path
import subprocess

import clock

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


def patch(path, *changes):
    source=path.read_text()
    for before, after in changes:
        if source.count(before)!=1:
            raise ValueError(f"Expected Counterstep in {path} at {before}")
        source=source.replace(before,after)
    path.write_text(source)


def tick(path,frequency):
    with wave.open(str(path),"wb") as file:
        file.setparams((1,2,48000,0,"NONE","not compressed"))
        frames=bytearray()
        for i in range(2400):
            t=i/48000
            u=2*math.pi*frequency*t
            sample=(math.sin(u)+.5*math.sin(1.73*u))*math.exp(-t*205)
            frames.extend(struct.pack("<h",round(18000*sample)))
        file.writeframes(frames)


def long_take(root,config):
    """Keep the opening, vary two more failed grips, then use the recorded recovery."""
    solo=config["cases"]["solo"]
    rows=(root/solo["inputs"]).read_text().splitlines()
    def section(start,end,delay):
        return [f"{i+delay} {rest}" for row in rows for t,rest in [row.split(" ",1)]
                if start<=(i:=int(t))<=end]
    # The full opening takes 660 ticks. Solo exits it after skip at tick 10.
    delay=660-11
    retry=2068
    take=section(21,retry,delay)
    if not take[-1].endswith(" 1 +retry") or not section(retry+1,retry+1,0)[0].endswith(" 1 -retry"):
        raise ValueError("Expected a recorded lift retry in solo")
    for duration,release in [(1079,710),(1080,872)]:
        at=retry+delay
        take.extend([f"{at+1} 1 -retry",f"{at+79} 1 +grab +fire",f"{at+334} 1 +forward",
                     f"{at+release} 1 -forward -grab -fire",f"{at+duration} 1 +retry"])
        delay+=duration
    take.extend(section(retry+1,solo["ticks"],delay))
    ticks=solo["ticks"]+delay
    if ticks+1!=120*60:
        raise ValueError("The performance must run for two minutes at 60 Hz")
    path="takes/performance.log"
    (root/path).write_text("\n".join(take)+"\n")
    config["cases"]["performance"]=dict(solo,inputs=path,ticks=ticks,
        require=solo["require"]+["exit freight delivered tower tick 6423","won tick 6950"])


def ringing(root):
    patch(root/"PLAY.md",("during **RING**.","once when **GO** appears."))
    path=root/"rules/tower.ts"
    old=path.read_text()
    signal=old[old.index("  const signal="):old.index("  const flags=")]
    caption=old[old.index("    const now=tick>76?"):old.index("  }\n  const elapsed=")]
    if signal.count("\n")!=1 or caption.count("\n")!=3:
        raise ValueError("Unexpected tower cues")
    patch(path,(signal,""),
          ('100*w.value("posted")+10*n','ringAward(w.value("posted"),n).total'),
          ('  if(w.outcome) {', '  if(w.outcome) {\n    w.button("award",ringAward(w.value("posted"),played).caption,{x:117,y:40,width:406,height:24});'),
          (caption,'''    const west=w.value("west_last"), east=w.value("east_last");
    const early=ringEarly(w.tick,west,east);
    // Current strikes commit after this rule. Keep late feedback through the bar.
    const late=tick>=76 && (a || b || Math.max(west,east)>=w.tick-tick+76);
    prompt=ringCue(played,side,tick,first,second,w.value("last_bar"),early,late);
'''),
          ('"RING TO SEND THE BELL HOME"','ringScore(w.value("errors"))'),
          ('"HOME   "+w.outcome.score+" / 160"','ringScore(w.value("errors"),w.outcome.score)'))


def approach(root):
    path=root/"rules/walk.ts"
    old=path.read_text()
    caption=old[old.index('  const heading = Math.atan2('):]
    if caption.count("w.button(")!=3 or not caption.endswith("});\n"):
        raise ValueError("Unexpected end of yard controls")
    patch(path,(caption,"""  guideYard(w,distance,!!through,guided,standing,p.z-gz);
});
"""))


def visitor(root,config):
    # The unmodified keyboard session finishes with all six keys down.
    # Lift the same clock, ending forward and lateral travel separately.
    original=(HERE/"visitor.log").read_text()
    corrected=original+"""2730 1 -forward
2730 2 -forward
2820 1 -right
2820 2 -right
2860 1 -fire -grab
2860 2 -fire -grab
"""
    cases=config["cases"]
    for name,take,end in [("visitor",original,3090),("dock",corrected,3320)]:
        path=f"takes/{name}.log"
        (root/path).write_text(take)
        spec=dict(cases["duo"],inputs=path,ticks=end,expect="unfinished",
                  require=["exit yard arrived freight"])
        if name=="visitor":
            spec.update(outcomes=["dropped"],expect="dropped")
        else:
            spec["require"].append("exit freight delivered tower tick 3146")
        cases[name]=spec
    path="takes/manual.log"
    (root/path).write_bytes((HERE/"manual.log").read_bytes())
    cases["manual"]=dict(inputs=path,ticks=1625,expect="unfinished",measure=["guided","walk_gate"],
                         require=["exit yard arrived freight tick 1600"])
    # Keep the original observation times, including the two deductions
    # that happened while the participant was waiting for another picture.
    views=(HERE/"handover.views.json").read_bytes()
    record=json.loads(views)
    take=(HERE/"handover.log").read_bytes()
    if hashlib.sha256(take).hexdigest()!=record["inputs"]:
        raise ValueError("The handover take and observations disagree")
    (root/"takes/handover.log").write_bytes(take)
    (root/"takes/handover.views.json").write_bytes(views)
    cases["handover"]=dict(inputs="takes/handover.log",ticks=record["ticks"],expect="won",
        observations=dict(file="takes/handover.views.json",sha256=hashlib.sha256(views).hexdigest()),
        require=["exit freight delivered tower tick 3146","outcome won 158"],
        checks={"bypass.chimes":"Show six successful calls after two misses and keep the score legible."})
    path="takes/newcomer.log"
    (root/path).write_bytes((HERE/"newcomer.log").read_bytes())
    cases["newcomer"]=dict(cases["duo"],inputs=path,ticks=4180,
        require=["exit yard arrived freight","exit freight delivered tower","outcome won 156"])


def guidance(root):
    # Replace the old text only in this project. The movement rule still
    # supplies the booked footprint, the step clock and live steering.
    (root/"rules/guidance.ts").write_text((HERE/"guidance.ts").read_text())
    path=root/"extensions/bypass/bypass.ts"
    old=path.read_text()
    tail=old[old.index('  if(w.value("dropped") || stop)return fallback;'):]
    if not tail.endswith("  return fallback;\n}\n"):
        raise ValueError("Unexpected end of Counterstep guidance")
    patch(path,
          ("function routeHint(w:World,start:number,stop:number,fallback:string):string {",
           "function observePost(w:World):number {"),
          (tail,"  return delta;\n}\n"))
    path=root/"rules/freight.ts"
    old=path.read_text()
    previous=old[old.index("  const label=!start?"):old.index("  const action=(p:Player)=>")]
    patch(path,(previous,"""  const lane=Math.round(across[0]/val("sidestep"));
  const hint=guideLift(w,gap,lane,start,stop,ready-ahead-clock,lead||other||sidestep(a)||sidestep(b));
"""),
          ('val("dropped")?"DROPPED   R TO RETRY":rescueHint(w,guide)','hint'))
    patch(root/"rules/shift.ts", ('    w.button("partner", solo ?',
          '    if(stage===2) deliveryMode(w);\n    else w.button("partner", solo ?'))


def generate(original, root, performance=False, hints=False, gallery=False, night_service=None, lantern_run=False):
    if lantern_run and night_service is None:
        raise ValueError("--lantern-run requires --night-service CROSSING")
    subprocess.run([CLI,"experiment",original,root],check=True)
    gallery = gallery or night_service is not None
    hints = hints or gallery
    size=(2.4,.23,.256)
    dial=(.26,.37,.13)
    mass=1
    fields=dict(line.split(maxsplit=1) for line in (root/"freight.world").read_text().splitlines()
                if line.startswith(("4.","90.")))
    total=int(fields["4.mass"])
    tick(root/"audio/tick.wav",1530)
    tick(root/"audio/tock.wav",1030)
    clock.build(root/"post",size,dial,total)
    for name in ("yard","freight"):
        height=.14
        reach=.225
        x,y,z=fields["4.position"].split()
        block=f"""8200.body dynamic
8200.shape box {' '.join(map(str,dial))}
8200.position {x} {float(y)+height+reach:.6f} {z}
8200.mass {mass}
8200.model post/clock.gltf
8201.joint revolute 4 8200
8201.anchor1 0 {height} 0
8201.anchor2 0 -{reach} 0
8201.axis 0 0 1
8201.limits -.55 .55
8201.motor 2.8 15 .65 0 0
sound.tick audio/tick.wav
sound.tock audio/tock.wav
value.clock_side 0
value.beats 0
"""
        patch(root/(name+".world"),("4.shape box 2.23 0.23 0.256","4.shape box "+" ".join(map(str,size))),
              (f"4.mass {total}\n",f"4.mass {total-mass}\n"),
              ("world.complete",block+"world.complete"))
    # A room's first picture precedes the first rule update. Rotate the
    # inherited eye around the box by the same angle the new shot starts at.
    opening=-.32
    eye_x,eye_y,eye_z=map(float,fields["90.position"].split())
    box_z=float(fields["4.position"].split()[2])
    radius=math.hypot(eye_x,eye_z-box_z)
    entry=f"{radius*math.sin(opening):.8f} {eye_y} {box_z+radius*math.cos(opening):.8f}"
    patch(root/"freight.world",("8181.position 1.07 ","8181.position 1.155 "),
          ("90.position "+fields["90.position"],"90.position "+entry))
    (root/"rules/clock.ts").write_text((HERE/"clock.ts").read_text())
    patch(root/"rules/freight.ts",("const angle=.57-.46*f+.27*walk;",f"const angle={opening}+.43*f+.27*walk;"),
          ("COUNTERSTEP  20 KG  R RETRY",f"CLOCKTOWER  {total} KG  R RETRY"))
    patch(root/"dawn.strings",("Today his old bell came down.","His clock still keeps time."))
    path=root/"extensions/bypass/extension.json"
    ext=json.loads(path.read_text())
    ext["tools"]["arrival"]={
        "description":"Check movement, post clearance and ticking on the last freight attempt",
        "stage":"freight","visit":"last","case":"solo","checks":[
            {"value":"bump","reduce":"max","max":0},
            {"value":"dropped","reduce":"max","max":0},
            {"value":"walked","reduce":"max","min":750},
            {"value":"supported","reduce":"max","min":1000},
            {"event":"sound:tick","min":12},
            {"event":"sound:tock","min":12},
            {"event":"clipped","max":0}]}
    ext["tools"]["retry"]={
        "description":"Confirm the first solo attempt drops without hitting the post",
        "stage":"freight","visit":1,"case":"solo","checks":[
            {"value":"bump","reduce":"max","max":0},
            {"value":"dropped","reduce":"max","min":1}]}
    if hints:
        ext["tools"]["chimes"]={
            "description":"Inspect the tower calls, misses and caption widths on the handover route",
            "stage":"tower","case":"handover","checks":[
                {"value":"played","reduce":"max","min":6,"max":6},
                {"value":"errors","reduce":"max","min":2,"max":2},
                {"event":"control:award","min":1},
                {"event":"clipped","max":0}]}
    path.write_text(json.dumps(ext,indent=2)+"\n")
    with (root/"PLAY.md").open("a") as f:
        f.write("\n## Clocktower\n\nThe case carries a working clock. Listen for its swing. "
                "Keep holding your grip until the center prompt says to release all keys. "
                "The clock catches when you start to lower the case.\n")
    config=json.loads((root/"auteur.json").read_text())
    config.update(title="Two Bells Home · Clocktower")
    for delay in (-90,-54,-30,30,54,90):
        spec=config["cases"]["swerve"]
        name=f"early{-delay}" if delay<0 else f"late{delay}"
        destination=f"takes/{name}.log"
        rows=(root/spec["inputs"]).read_text().splitlines()
        (root/destination).write_text("".join(f"{int(t)+delay} {s}\n" for t,s in
                                              (line.split(" ",1) for line in rows)))
        config["cases"][name]=dict(spec,inputs=destination,ticks=spec["ticks"]+delay)
    for spec in config["cases"].values():
        spec["measure"]=[*spec["measure"],"beats"]
    if hints:
        guidance(root)
        approach(root)
        ringing(root)
        visitor(root,config)
    if performance:
        long_take(root,config)
    if gallery:
        from gallery import install
        install(root,config,patch)
    if night_service is not None:
        from night_service import install as service
        service(root,config,night_service,patch)
        if lantern_run:
            from lantern_run import install as winch
            winch(root,config,patch)
    (root/"auteur.json").write_text(json.dumps(config,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counterstep",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--performance",action="store_true",help="Include the two-minute game recording")
    parser.add_argument("--hints",action="store_true",help="Show approach, lift and bell cues and include newcomer recordings")
    parser.add_argument("--gallery",action="store_true",help="Add a voluntary two-person clock hoist and enable hints")
    parser.add_argument("--night-service",type=Path,metavar="CROSSING",
                        help="Ride a generated Night Crossing game after the optional gallery")
    parser.add_argument("--lantern-run",action="store_true",
                        help="Offer an optional two-person trolley relay at the tram stop")
    args=parser.parse_args()
    if args.lantern_run and not args.night_service:
        parser.error("--lantern-run requires --night-service CROSSING")
    generate(args.counterstep,args.dest,args.performance,args.hints,args.gallery,args.night_service,args.lantern_run)
