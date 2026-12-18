"""Measure the glTF point against its stationary control in native traces."""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))

from authoring import motionclips
from authoring.combat.test_humanoid import angle, moved
from authoring.project import require
from scenes.combat import action, check, make

TICKS = 210


def examine(root, name, impact=False):
    step = name == "Step"
    progress = []
    if step:
        levels = root/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete",
            "checkpoint scene drill_hit\nlevels.complete"))
        progress = ["--progress","restore.save"]
    original = check.replay(root,"event",*progress,ticks=TICKS)
    ids = list(range(100,118))+[200,206,209,212,215,216]
    watch = ",".join(f"body:{i}" for i in ids)
    poses = check.replay(root,"body","--watch",watch,ticks=TICKS)
    check.identical(root/"event.hashes",root/"body.hashes")
    contacts = check.events(original) if step else []
    require(original[-1][1]["drill_contacts"] == int(step), "Unexpected number of contacts")
    expected = [(112,"hit",2,34)] if step else []
    check.observe(contacts,poses,impact,root/"event.tsv",expected)
    state = [v for _,v,_,_ in original]
    body = [p for _,_,_,p in poses]
    begin = next(t for t,v in enumerate(state) if v["cb100_move"]) - 1
    point = 107
    clip = motionclips.load(root/"point.gltf",name)
    travel = motionclips.travel(clip,"Travel",action.INTERVALS)
    if step:
        require(min(travel)<-.05 and max(travel)>.71 and .58<travel[-1]<.60, "Flat lunge")
        require(abs(travel[35]-.558)<1e-6 and abs(travel[14]+.064)<1e-6,
                "The clip clock and keyed displacement disagree")
    else:
        require(not any(travel),"The stationary take advances")
    stop = contacts[0][0] if step else begin+action.INTERVALS
    for t in range(begin+1,stop+1):
        gap = state[begin]["cb100_z"] - state[t]["cb100_z"] - travel[t-begin]
        require(abs(gap) < 1e-7, f"Root diverged on {t} by {gap} m")
    require(state[point]["cb100_age"]==34 and point-begin==35, "The release picture moved")

    size = 1.914/1.84
    heel = (0,0,.126*size)
    if step:
        require(state[point-1]["hm100_rage"]>0 and state[point]["hm100_rage"]==0,
                "The heel did not land at release")
        # Measure the actual back edge of the sole, including its initial
        # roll onto the heel. The nominal centre stays inside the shoe.
        target = ((.178-.126*math.sin(.019))*size,0,
                  state[begin]["cb100_z"]-.558+(-.548+.126*math.cos(.019))*size)
        error = max(math.dist(moved(body[t][115],heel),target) for t in range(point,stop+1))
        require(error < .00001,f"Planted heel discrepancy {error} m")
        print(f"pitched heel reached the authored mark within {1000*error:.5f} mm")
        resumed = check.replay(root,"resumed",*progress,first=stop,ticks=TICKS-stop)
        check.identical(root/"event.hashes", root/"resumed.hashes",stop)
        require(original[stop:]==resumed,"The imported action changed after restore")
        for t in range(stop+1,stop+6):
            require(body[t]==body[stop] and state[t]["cb100_age"]==state[stop]["cb100_age"],
                    "A sampled pose advanced during hitstop")
        print(f"all {TICKS+1} states repeated, {TICKS+1-stop} restored from contact")
    else:
        for foot in (112,115):
            # A heel may still be rolling down from the preceding walk.
            before = moved(body[begin][foot],heel)
            slip = max(math.dist(moved(p[foot],heel),before) for p in body[begin:])
            require(slip < .00001,f"Stationary heel drifted {slip} m")
        print("stationary take held both soles and missed the target")
    # Keep one sample per clip age so contact freeze cannot shift the comparison.
    records = {int(v["cb100_age"])+1:p[116] for v,p in zip(state,body) if v["cb100_move"]==4}
    require(sorted(records)==list(range(1,action.INTERVALS+1)), "Skipped an authored sample")
    return records


def compare_export(out, source, occlusion):
    """Check a control returned unchanged from an external animation tool."""
    root = out/"returned"
    make.make(root,lunge_source=source,draft=True,occlusion=occlusion)
    original = check.events(check.table(out/"step"/"event.tsv"))
    events = check.events(check.replay(root,"event",ticks=TICKS))
    for before,after in zip(original,events,strict=True):
        require(before[:2] == after[:2], "The export changed contact timing")
        for field in ("material","zone","damaged"):
            require(before[2][field] == after[2][field], f"The export changed {field}")
        require(abs(before[2]["time"]-after[2]["time"])<.001,"Sub-tick contact changed")
    old = check.table(out/"step"/"body.tsv")
    new = check.replay(root,"body","--watch","body:116",ticks=TICKS)
    def tip(row):
        return moved(row[3][116],(0,1.162,0))
    gap = max(math.dist(tip(a),tip(b)) for a,b in zip(old,new,strict=True))
    require(gap<.00001,f"Control export moved the point by {gap} m")
    print(f"maximum tip difference after the control export {gap*1000:.6f} mm")


def verify(out, *, impact=False, gate=None, full=False, occlusion=True, roundtrip=None):
    out = Path(out).resolve()
    out.mkdir(parents=True)
    records = []
    for name in ("Step","Hold"):
        root = out/name.lower()
        make.make(root,lunge=name,draft=not full,impact=impact,gate=gate,occlusion=occlusion)
        records.append(examine(root,name,impact))
    a,b = records
    error = max(angle(a[t],b[t]) for t in a)
    require(error < .001, f"Changing the step also rotated the point by {error} degrees")
    # The independent authoring sheet is in XYZ degrees. Only the weapon
    # orientation needs no reach or foot correction at these authored keys.
    for t,_,angles in action.STEEL:
        if t>=6:
            q = action.sword(angles)
            require(angle(a[t],(0,0,0,*q)) < .001, f"Missed the source point at {t}")
    print(f"matched {len(a)} blade orientations, maximum difference {error:.6f} degrees")
    if roundtrip:
        compare_export(out,roundtrip,occlusion)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--roundtrip",type=Path,help="unedited Step returned through an external tool")
    parser.add_argument("--full",action="store_true")
    parser.add_argument("--impact",action="store_true")
    parser.add_argument("--gate",type=Path)
    parser.add_argument("--no-ao",action="store_false",dest="occlusion")
    verify(**vars(parser.parse_args()))
