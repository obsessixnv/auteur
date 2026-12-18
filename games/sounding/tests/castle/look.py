"""Use the native game renderer to inspect the architectural survey."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from castle.stonework import fmt


VIEWS = {
    "prow":((.25,4,91.7),(0,9.3,72)),
    "intro":((3.65,2.92,108.1),(-.95,5.35,99.3)),
    "close":((-1.85,3.18,102.2),(0,3.48,104)),
    "stern":((0,5.5,87),(0,3,102)),
    "oldshot":((-3.37,22.43,50.51),(1,7,93)),
    "over":((-2.69,24.38,56.35),(-.28,1.9,100.51)),
    "out":((.44,23.72,61.78),(-.28,1.9,100.51)),
    "deck":((2.02,16.29,73.41),(-2.01,4.36,101.13)),
    "deck2":((-1.06,14.01,75.12),(-2.01,4.36,101.13)),
    "mooring":((2.19,17.41,80.39),(-2.78,4.72,101.13)),
    "mooring2":((-1.14,15.92,81.29),(-2.78,4.72,101.13)),
    "wind_sail":((-1.27,5.81,91.74),(-7.31,7.919,101.09)),
    "wind_gate":((-2.67,4.21,66.1),(-6.48,7.12,57.72)),
    "vista":((0,23.5,52.4),(0,2.4,102)),
    "breaker":((2.45,25.49,-54.8),(0,27,-65)),
    "sample":((0,2.1,7),(0,1.67,0)),
    "sample2":((1.1,.7,1.9),(1.6,1,-1.7)),
    "sample3":((-.31,6.99,13),(-.21,1,-1)),
    "wreck":((.1,4.23,107.8),(.2,7.3,89)),
    "beach":((.2,2.4,86),(0,5.3,69)),
    "hero":((.2,4.44,107.6),(0,3.8,99)),
    "port":((-18,2,89),(0,11,45)),
    "fleet":((22,3.4,101),(-3,6,78)),
    "relic":((-16.4,2.8,69),(-29,2.36,69)),
    "crypt":((-24,2.83,71),(-30,2.69,69)),
    "west":((-.1,2.16,71.9),(-14,2.17,69.3)),
    "alley":((-21.61,2.8,69),(-31,2.39,69)),
    "exit":((-6.31,25.25,-31.44),(0,25.1,-19.07)),
    "facade":((-1.5,26.67,8),(-1.5,31,-18)),
    "yard":((0,6.1,51.3),(-1,5.3,36)),
    "landing2":((1.8,12.12,-6.8),(14,11.21,-8.3)),
    "breach":((.1,10.94,1.52),(-1.16,12.44,-8.5)),
    "back_look":((29.7,12.87,43),(30,12.05,12)),
    "guard":((-2.66,22.64,34.78),(-2.01,22.66,19.01)),
    "yard2":((.6,6.34,32),(-3,6.17,44)),
    "front":((.6,2.4,74),(-1,4.2,51)),
    "rest":((-3,6.17,44),(-8,5,46)),
    "smithy":((-10,6.2,38),(-34,9.3,38)),
    "paul":((-41,11.31,38),(-55,12.37,38)),
    "pour":((-43,11.28,36),(-48,11.48,33)),
    "bank":((-53,13.43,43),(-42,10.56,38)),
    "ring":((41,12.4,-12),(47,11.61,-22)),
    "courtyard":((46,12.42,-9),(46,12.1,-21)),
    "font2":((41.2,12.47,-20.4),(46,11.6,-15.31)),
    "gallery":((35.91,12.32,-18.9),(46,11.83,-20.47)),
    "apse":((46,12.29,-22.12),(46,12.02,-8.12)),
    "forge":((-37,11.3,38),(-56,10.8,38)),
    "furnace":((-53.41,10.93,34.83),(-60,10.99,33)),
    "smithed":((-47.86,11.32,42),(-43,11.21,50)),
    "westdoor":((-5.1,6.45,39.82),(-13.1,7.43,38)),
    "forge2":((-52,11.35,46),(-53,10.69,35)),
    "ward":((0,6.07,24),(0,6,11)),
    "arcade":((2.3,6,19),(23,5.17,19)),
    "cistern":((30,6.3,19),(45,5.9,19)),
    "cistern2":((46,6.3,22),(46,7,9)),
    "cloister":((46,12,-6),(46,11.8,-23)),
    "cloister2":((53,11.92,-16),(42,11.4,-21)),
    "font":((39.71,12.14,-14.1),(33.01,11.66,-14.5)),
    "easter":((46.1,9.54,1.32),(46.1,12.81,-13)),
    "eastdoor":((-1.4,6.61,22.686),(6.1,7.175,19.31)),
    "leap":((-5,12.6,-8),(12,11.8,-8)),
    "gap":((7.5,15,2),(7.5,10,-8)),
    "landing":((15,12.55,-8),(29,11.75,1)),
    "east":((29.6,12.6,1),(29.6,11.5,24)),
    "winch":((31.5,12.51,37.5),(19,9.67,37)),
    "watch":((31.5,12.4,50),(5,19,50)),
    "lookout":((0,22.17,52),(.1,2.2,94)),
    "lookout2":((-4.2,22,55),(2,5,89)),
    "bridge":((-2,22.7,51),(-1,24,30)),
    "duel":((-2,23.24,29),(0,23,11)),
    "tower":((-2.1,24.3,4),(-1,27,-26)),
    "chapel":((-1,25.24,-18.3),(0,24.97,-32)),
    "high":((-1,25.1,-28),(-6,24,-33)),
    "arena":((0,25.46,-40.3),(0,25.4,-55)),
    "arena2":((8,25.41,-49.3),(-2.2,24.7,-53.8)),
    "altar":((-1,25.33,-54),(0,25,-63)),
    "reverse":((0,26.5,-59.2),(-1,25,-42)),
    "air":((43,76,108),(0,14,9)),
    "north":((33,27,-95),(0,34,-53)),
}


def capture(source,dest,views,size="960x540",render="pbr",fov=56,setup=""):
    source=Path(source).absolute()
    dest=Path(dest).absolute()
    dest.mkdir(parents=True,exist_ok=True)
    rules=source/"look"
    rules.mkdir(exist_ok=True)
    wind=source/"saltwind.ts"
    if wind.is_file():
        (rules/"saltwind.ts").write_bytes(wind.read_bytes())
        setup=" saltwind(w)\n"+setup
    else:
        (rules/"saltwind.ts").unlink(missing_ok=True)
    frames=[VIEWS[i] for i in views]
    rows=[f"1.view {fov}","1.position "+fmt(frames[0][0]),"1.target "+fmt(frames[0][1])]
    body=(source/"castle.world").read_text()
    (source/"survey.world").write_text("\n".join(rows)+"\n"+body+"world.complete\n")
    (rules/"view.ts").write_text(
        "const shots: number[][][] = "+json.dumps(frames)+";\n"+
        "rule('survey', w=>{\n"+
        " const m=shots[Math.min(shots.length-1,w.tick+1)];\n"+
        " const p=m[0],t=m[1];\n"+
        " w.view(1)!.look({x:p[0],y:p[1],z:p[2]},{x:t[0],y:t[1],z:t[2]});\n"+
        setup+"\n});\n")
    started=time.perf_counter()
    sub=dest/("native_"+str(time.time_ns()))
    args=[os.environ["AUTEUR_ENGINE"],"film","survey.world","--rules","look","--out",str(sub),
          "--ticks",str(max(1,len(frames)-1)),"--size",size,"--render",render]
    subprocess.run(args,cwd=source,check=True)
    for i,tag in enumerate(views):
        p=sub/f"tick_{i:06}.png"
        d=dest/(tag+".png")
        d.unlink(missing_ok=True)
        os.link(p,d)
    print(f"{len(frames)} compositions in {time.perf_counter()-started:.2f} s")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("dest")
    parser.add_argument("views",nargs="+",choices=VIEWS.keys())
    parser.add_argument("--size",default="960x540")
    parser.add_argument("--render",default="pbr")
    parser.add_argument("--fov",type=int,default=56)
    opts=parser.parse_args()
    capture(**vars(opts))
