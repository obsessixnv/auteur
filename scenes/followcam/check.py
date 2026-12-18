"""Verify the native --trace of the two-opponent or ossuary camera study."""
import argparse
import csv
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring.project import require
from authoring.sightline import dot, project, sub, unit


def check(trace, ossuary):
    ticks = 1320 if ossuary else 660
    zoom = turn = step = seen = 0
    margins = {100:1., 200:1., 300:1.}
    heights = {100:1.914, 200:1.791, 300:1.791}  # Standing reference rig heights, in metres
    bottom = 0
    switches = []
    previous = 0
    with trace.open() as stream:
        rows = csv.DictReader(stream,delimiter="\t")
        for tick,row in enumerate(rows):
            require(int(row["tick"])==tick,"Read a full trace starting at tick zero")
            view = row["view"].split()
            eye = tuple(map(float,view[1:4]))
            axis = unit(sub(tuple(map(float,view[4:7])),eye))
            fov = float(view[7])
            if tick:
                step = max(step, math.dist(eye,last_eye))
                turn = max(turn, math.degrees(math.acos(max(-1,min(1,dot(axis,last_axis))))))
                zoom = max(zoom, abs(fov-last_fov))
            last_eye,last_axis,last_fov = eye,axis,fov
            if not tick:
                continue
            values = {k:float(v) for k,v in (s.split("=") for s in row["values"].split())}
            lock = int(values["fc1_lock"])
            if lock!=previous:
                switches.append((tick,lock))
                previous = lock
            require(values["clear"]==1,f"Obstructed chest at {tick}")
            require(values["seen"]==bool(lock),f"Lost focus at {tick}")
            seen += int(values["seen"])
            bottom = min(bottom, values["cb100_y"])
            camera = {"position":eye,"target":" ".join(view[4:7]),"fov":fov}
            for actor in ([100,200,300] if lock else [100]):
                x,y,z = [values[f"cb{actor}_{d}"] for d in "xyz"]
                for h in (0, .68, 1):
                    uv = project(camera,(x,y+heights[actor]*h,z))
                    require(uv is not None, f"Subject {actor} crossed the near plane at {tick}")
                    margins[actor] = min(margins[actor],*(min(u,1-u) for u in uv))
        require(tick==ticks,f"Expected {ticks} steps")
    require(step<.275 and turn<4.5 and zoom<2,f"Camera discontinuity {step=} {turn=} {zoom=}")
    require(min(margins.values())>.04,f"Too little room around a subject {margins}")
    if ossuary:
        require(bottom < -3 and values["cb100_y"] > 1.6 and values["station"] >= 13,
                "The route missed the chamber or final landing")
        print(f"Reached station {values['station']:.0f} via {bottom:.2f} m")
    else:
        require(switches==[(19,200),(125,300),(237,200),(336,300),(524,0)],str(switches))
        require(seen==505 and values["contacts"]>=1, "Incomplete exchange")
        print(f"Both opponents in frame for {seen} locked ticks, "
              f"nearest margin {min(margins[200],margins[300]):.1%}")
    print(f"Player margin {margins[100]:.1%}, maximum step {step:.4f} m, "
          f"turn {turn:.3f}°, FOV change {zoom:.3f}°")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace",type=Path)
    parser.add_argument("--ossuary",action="store_true")
    args=parser.parse_args()
    check(args.trace,args.ossuary)
