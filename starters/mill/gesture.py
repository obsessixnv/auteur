"""Generate a synthetic 30 Hz wrist performance for player two at Willow Mill."""
import argparse
import json
from pathlib import Path


def performance(variant):
    # Three one-second lifts. The first can start one video frame later.
    starts = (44 if variant=="late" else 43, 160, 237)
    frames = []
    for frame in range(283):
        height = -.04
        for start in starts:
            # Rise and fall by 4% of the image per frame, crossing the
            # press threshold at start and the release threshold at start+30.
            age = frame-start
            height = max(height,min(.11+.04*age, .17, .03+.04*(30-age)))
        weak = variant=="dropout" and 55<=frame<75
        joints = dict(shoulder=[.42,.5,.98],wrist=[.68,round(.5-height,3),.25 if weak else .98])
        frames.append(dict(ms=frame*1000//30,joints=joints))
    return dict(format=1,controls={"2:grab":dict(point="wrist",above="shoulder")},frames=frames)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,help="New pose JSON file")
    parser.add_argument("--variant",choices=("steady","late","dropout"),default="steady")
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Choose a new file")
    with args.out.open("x",encoding="utf-8",newline="\n") as output:
        json.dump(performance(args.variant),output,separators=(",",":"))
        output.write("\n")
