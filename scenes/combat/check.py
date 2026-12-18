"""Reproduce the native sparring study, including a mid-parry restore and an input fork."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from authoring.impact_check import place, segment_distance
from authoring.combat.test_humanoid import angle, moved
from authoring.project import ENGINE, Project, require
from authoring.sightline import project
from scenes.combat import make

TICKS = 620
KINDS = ("block", "parry", "hit", "wall", "evade")
EXPECTED = [(96, "block", 1, 0), (180, "parry", 1, 0), (294, "hit", 1, 47),
            (405, "evade", 1, 0), (507, "hit", 2, 29), (553, "hit", 2, 28)]


def execute(root, *args, name):
    command = [str(x) for x in args]
    result = subprocess.run(command, cwd=root, env=Project.environment(),
                            text=True, capture_output=True, timeout=90)
    (root/(name+".txt")).write_text(result.stdout + result.stderr)
    require(not result.returncode, " ".join(command) + "\n" + result.stderr[-2048:])


def table(file):
    rows = []
    with file.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            state = {k:float(v) for k,v in (s.split("=") for s in row["values"].split())}
            parts = row.get("poses", "").split()
            pose = {int(parts[j]): tuple(map(float, parts[j+1:j+8]))
                    for j in range(0, len(parts), 8)}
            rows.append((int(row["tick"]), state, row.get("sounds",""), pose))
    return rows


def replay(root, name, *extra, ticks=TICKS, log="drill.log", first=0):
    execute(root, ENGINE, "run", "scene.world", "--levels", "game.levels", "--rules", "rules",
            "--inputs", log, "--ticks", ticks, "--hashes", name+".hashes",
            "--trace", name+".tsv", *extra, name=name)
    rows = table(root/(name+".tsv"))
    require([row[0] for row in rows] == list(range(first, first+ticks+1)), "Incomplete trace")
    return rows


def identical(a, b, suffix=0):
    reference, subject = a.read_text().splitlines()[suffix:], b.read_text().splitlines()
    require(len(reference) == len(subject) and reference, "State count mismatch")
    for x,y in zip(reference, subject):
        require(x == y, f"First different states {x} and {y}")


def events(rows):
    result = []
    for before, after in zip(rows, rows[1:]):
        tick, state, sound, _ = after
        count = state["drill_contacts"] - before[1]["drill_contacts"]
        if not count:
            continue
        kinds = [k for k in KINDS if state["drill_"+k] != before[1]["drill_"+k]]
        require(count == 1 and len(kinds) == 1 and state["drill_last"] == tick,
                f"Unexpected contacts on picture {tick}")
        record = {k:state["drill_"+k] for k in make.READINGS}
        result.append((tick, kinds[0], record, sound))
    require(result, "No contact evidence")
    return result


def frame(a,b,t):
    # Independent sampling of the drawn pivot between two recorded pictures.
    position = tuple(x+t*(y-x) for x,y in zip(a[:3], b[:3]))
    u = [x/math.hypot(*a[3:]) for x in a[3:]]
    v = [x/math.hypot(*b[3:]) for x in b[3:]]
    dot = sum(x*y for x,y in zip(u,v))
    if dot < 0:
        v = [-x for x in v]
    angle = math.acos(min(1, abs(dot)))
    s = math.sin((1-t)*angle) if angle > 1e-8 else 1-t
    e = math.sin(t*angle) if angle > 1e-8 else t
    rotation = [s*x+e*y for x,y in zip(u,v)]
    return position + tuple(x/math.hypot(*rotation) for x in rotation)


def kinematics(gear, rows):
    max_grip, max_turn, max_tip, max_hip = 0., 0., 0., 0.
    for a,b in zip(rows, rows[1:]):
        old, fresh = a[3], b[3]
        for actor, suit in gear.items():
            hand = fresh[actor+9]
            weapon = fresh[actor+16]
            max_grip = max(max_grip, math.dist(hand[:3], weapon[:3]))
            if suit["grip"]:
                second = moved(weapon,(0,suit["grip"],0))
                max_grip = max(max_grip, math.dist(fresh[actor+6][:3], second))
            tip = (0,suit["tip"],0)
            end = moved(weapon,tip)
            require(end[1] > .02, f"Buried weapon tip on picture {b[0]}")
            max_hip = max(max_hip, math.dist(old[actor][:3],fresh[actor][:3]))
            max_tip = max(max_tip, 60 * math.dist(end,moved(old[actor+16],tip)))
        max_turn = max(max_turn, max(angle(q, old[key]) for key,q in fresh.items()))
    require(max_grip < .0001 and max_hip < .145 and max_tip < 40 and max_turn < 43,
            f"Discontinuous motion {max_grip} {max_hip} {max_tip} {max_turn}")
    print(f"maximum grip error {max_grip*1000:.4f} mm, tip speed {max_tip:.2f} m/s, "
          f"hip step {max_hip:.4f} m, turn {max_turn:.1f} degrees")


def framing(file, poses, gear):
    margin = 1.
    with file.open() as stream:
        samples = csv.DictReader(stream, delimiter="\t")
        for (tick, _, _, pose), row in zip(poses,samples,strict=True):
            view = row["view"].split()
            camera = {"position":tuple(map(float,view[1:4])),
                      "target":" ".join(view[4:7]), "fov":float(view[7])}
            for actor,suit in gear.items():
                tip = moved(pose[actor+16],(0,suit["tip"],0))
                for point in (tip, pose[actor+12][:3], pose[actor+15][:3]):
                    uv = project(camera, point)
                    require(uv, f"Point behind camera at {tick}")
                    margin = min(margin,*uv,1-max(uv))
    require(margin > .025, f"Unframed boot or tip, worst margin {margin}")
    print(f"worst boot or blade margin at 16 by 9 was {100*margin:.2f}%")


def observe(contacts, poses, impact, trace, expected_contacts=EXPECTED):
    gear = {actor["id"]:actor for actor in make.read_pose()["suits"]}
    kinematics(gear, poses)
    framing(trace, poses, gear)
    require(len(contacts) == len(expected_contacts), "A contact was lost or repeated")
    peak = 0.
    for (tick,kind,c,sound), (expected,action,material,damage) in zip(contacts,expected_contacts):
        require((tick,kind,c["material"],c["damaged"]) == (expected,action,material,damage),
                f"Unexpected interaction at picture {tick} {kind} {c}")
        actor, t = int(c["attacker"]), c["time"]
        suit = gear[actor]
        require(0 < t <= 1 and abs(c["gap"]) <= .0001, f"Bad sub-tick contact {tick}")
        for prefix in ("n","d"):
            vector = [c[prefix+axis] for axis in "xyz"]
            require(abs(math.hypot(*vector)-1) < 1e-6, f"Non-unit {prefix} on {tick}")
        speed = c["speed"]
        require(1 < speed < 50 and abs(.5*suit["effectiveMass"]*speed**2 - c["energy"]) < .001,
                f"Bad kinetic energy at picture {tick}")
        # A point reported on the target should also be on the edge of
        # the moving weapon. Use the actual pinned weapon transform.
        pivot = actor + 16
        pose = frame(poses[tick-1][3][pivot], poses[tick][3][pivot], t)
        a,b,r = place(pose, ((0,suit["edge"],0), (0,suit["tip"],0), suit["radius"]))
        p = tuple(c[k] for k in "xyz")
        error = abs(segment_distance(a,b,p,p) - r)
        peak = max(peak,error)
        require(error <= .0002, f"Off-surface contact on {tick} by {error} m")
        if impact:
            if kind == "evade":
                require("impact_blood" not in sound, "An evade emitted blood")
            elif kind in ("block","parry"):
                require("impact_"+kind in sound and "impact_blood" not in sound, sound)
            elif material == 2:
                require("impact_blood" in sound, f"Missing material cue on {tick}")
        print(f"picture {tick:3} {kind:5} at {t:.4f}, {speed:5.2f} m/s, {c['energy']:6.1f} J")
    print(f"maximum distance from a reported point to the moving edge surface {1000*peak:.4f} mm")


def check(out, *, impact=False, package=False, gate=None, full=False):
    out = Path(out).resolve()
    out.mkdir(parents=True)
    source = out/"source"
    make.make(source, draft=not full, impact=impact, gate=gate)
    # This checkpoint exists only for this test. Never save progress
    # automatically in a developer's movement preview.
    levels = source/"game.levels"
    levels.write_text(levels.read_text().replace("levels.complete",
        "checkpoint scene drill_parry\nlevels.complete"))
    original = replay(source,"first","--progress","restore.save")
    ids = [base+slot for base in (100,200) for slot in (0,2,4,5,6,7,8,9,12,15,16,17)]
    poses = replay(source,"drawn","--watch",",".join(f"body:{n}" for n in ids))
    identical(source/"first.hashes", source/"drawn.hashes")
    contacts = events(original)
    observe(contacts, poses, impact, source/"first.tsv")
    at = next(t for t,k,_,_ in contacts if k == "parry")
    restored = replay(source,"restored","--progress","restore.save",first=at,ticks=TICKS-at)
    identical(source/"first.hashes", source/"restored.hashes", at)
    # A seek includes the checkpoint picture and its recorded sound.
    require(original[at:] == restored, "Mismatch after parry restore")
    print(f"repeated {TICKS+1} states, restored {TICKS-at+1} from the parry")
    if package:
        execute(source, ENGINE,"build","scene.world","--levels","game.levels","--rules","rules",
                "--target","native","--out",out/"build",name="build")
        targets = list((out/"build").iterdir())
        require(len(targets) == 1, "Expected one native package")
        moved = out/"relocated"
        targets[0].rename(moved)
        runner = moved/("game.exe" if sys.platform=="win32" else "game")
        execute(out, runner, "--verify", TICKS, "--inputs", source/"drill.log",
                "--hashes", "shipped.hashes", "--trace", "shipped.tsv", name="shipped")
        identical(source/"first.hashes", out/"shipped.hashes")
        require(table(out/"shipped.tsv") == original, "Package event trace mismatch")
        print("all packaged states, values and audio events match")

    barrier = out/"barrier"
    make.make(barrier, draft=True, wall=True)
    walls = events(replay(barrier,"blocked"))
    require(len(walls) == 5 and all(k == "wall" and not c["damaged"] and c["zone"] == 298
            and c["material"] == 3 for _,k,c,_ in walls), "An edge passed through the barrier")
    print("five wall contacts, no damage")

    live = out/"controls"
    make.make(live, draft=True, live=True)
    common = "14 1 +forward\n31 1 -forward\n"
    for action,move in (("cut",1),("evade",6)):
        log = action+".log"
        (live/log).write_text(common+f"67 1 +{action}\n68 1 -{action}\n")
        rows = replay(live,action,log=log,ticks=133)
        require(rows[15][1]["cb100_z"] < rows[14][1]["cb100_z"], "Movement input lagged")
        require(rows[68][1]["cb100_move"] == move and not rows[67][1]["cb100_move"],
                "Action missed its first simulated picture")
    cut = (live/"cut.hashes").read_text().splitlines()
    evade = (live/"evade.hashes").read_text().splitlines()
    require(cut[:68] == evade[:68] and cut[68] != evade[68], "Incorrect input fork")
    print("pressed on tick 67, both branches changed the first eligible picture at 68")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--impact",action="store_true")
    parser.add_argument("--package",action="store_true")
    parser.add_argument("--gate",type=Path)
    parser.add_argument("--full",action="store_true")
    check(**vars(parser.parse_args()))
