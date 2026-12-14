"""Rehearse a wider delivery with a separate moving load in the depot and on the lift."""
import argparse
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


def generate(original, root, performance=False):
    subprocess.run([CLI,"experiment",original,root],check=True)
    size=(2.4,.23,.256)
    dial=(.26,.37,.13)
    mass=1
    fields=dict(line.split(maxsplit=1) for line in (root/"freight.world").read_text().splitlines()
                if line.startswith("4."))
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
    patch(root/"freight.world",("8181.position 1.07 ","8181.position 1.155 "))
    (root/"rules/clock.ts").write_text((HERE/"clock.ts").read_text())
    patch(root/"rules/freight.ts",("const angle=.57-.46*f+.27*walk;","const angle=-.32+.43*f+.27*walk;"),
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
    if performance:
        long_take(root,config)
    (root/"auteur.json").write_text(json.dumps(config,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counterstep",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--performance",action="store_true",help="Include the two-minute game recording")
    args=parser.parse_args()
    generate(args.counterstep,args.dest,args.performance)
