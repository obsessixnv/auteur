"""Measure foot contact and body continuity from actual native pose traces."""
import csv
import math
from pathlib import Path
import tempfile
import unittest

from authoring.combat import create
from authoring.impact_check import transform

LENGTH = 202
CASES = ["walk", "sprint", "strafe", "back", "turn", "restart", "slope", "cut",
         "return", "chop", "thrust", "evade", "short", "tall"]
HEIGHTS = {"short": 1.57, "tall": 2.15}
STANDARD = """
function practice(w: World): void {
    const t = w.tick % RUN, take = Math.floor(w.tick / RUN)
    const heights = HEIGHTS
    const test = take < 12 ? take : 9
    const attacks: CombatStrike[] = []
    const tip = motionVec(0, 1.073)
    const body = 100
    const edge = {body:body+16, a:motionVec(0,.271), b:tip, radius:.047}
    for (let i=1; i<=4; ++i) attacks.push({
        id:i, kind:"strike", cost:10, windup:i===3 ? 34 : 19, active:i===3 ? 18 : 13,
        recovery:i===3 ? 36 : 24, edges:[edge], advance:i===4 ? .8 : .59,
        damage:30, impulse:60, poise:20, stagger:15
    })
    const actor: CombatActor = {id:body, spawn:motionVec(), yaw:0, speed:5.8, turn:4.7,
        health:100, stamina:100, poise:70, radius:.3, mass:80, height:heights[take],
        moves:[...attacks,{id:5, kind:"evade", cost:10, windup:9, active:13, recovery:13, advance:1.84}],
        hurt:[{body,a:motionVec(),b:motionVec(),radius:.22,material:"leather"}]}
    const distance = test===1 || test===5 ? 1 : .345
    const travel = test<7 && test!==4 && t>=5 && t<127 &&
                   (test!==5 || t<56 || t>74)
    const direction = test===2 ? motionVec(distance) : motionVec(0,0,(test===3 ? 1 : -1)*distance)
    const aim = test===4 && t>=5 && t<104 ? motionVec(.03, 0, 1) : motionVec(0,0,-20)
    const control = (): CombatIntent => ({reset:t===0, action:t===19 && test>=7 ? test-6 : 0,
        aim, move:travel ? direction : motionVec()})
    const ground: MotionGround = p => test===6 ?
        {point:motionVec(p.x,-.194*p.z,p.z), normal:motionUnit(motionVec(0,1,.194))} :
        {point:motionVec(p.x,0,p.z), normal:motionVec(0,1)}
    const strokes: HumanoidStroke[] = ["cut","return","chop","thrust"]
    combatStep(w,[actor],control,f => humanoidPose(w,f,{ground,tip,
        secondGrip:test===9 ? -.15 : undefined,stroke:strokes[test-7]}),{ground})
}
rule("practice", practice)
"""


def rehearsal(folder):
    game = create(folder/"practice", [100])
    world = game.worlds[game.first]
    bones = "".join(f"{n}.body static\n{n}.shape ball .03\n"
                    f"{n}.collision off\n{n}.position 0 1 0\n" for n in range(100, 118))
    world.write_text(bones + world.read_text())
    heights = [HEIGHTS.get(name, 1.84) for name in CASES]
    rule = STANDARD.replace("RUN", str(LENGTH)).replace("HEIGHTS", str(heights))
    (game.root/"rules"/"main.ts").write_text(rule)
    trace = folder/"motion.trace"
    watch = [f"body:{n}" for n in range(100, 118)] + [
        "hm100_lage", "hm100_rage", "cb100_age", "cb100_move", "cb100_x", "cb100_z"]
    cmd = ["--ticks", str(LENGTH * len(CASES)), "--hashes", folder/"motion.hash",
           "--trace", trace, "--watch", ",".join(watch)]
    game.run("run", cmd, timeout=30, capture_output=True)
    frames = []
    with trace.open() as stream:
        for i, row in enumerate(csv.DictReader(stream, delimiter="\t")):
            if not i: continue
            fields = row["poses"].split()
            pose = [tuple(map(float, fields[j+1:j+8])) for j in range(0, len(fields), 8)]
            values = {k:float(v) for k,v in (field.split("=") for field in row["values"].split())}
            frames.append((pose, values))
    return {key:frames[i*LENGTH:(i+1)*LENGTH] for i,key in enumerate(CASES)}


def moved(pose, off):
    return tuple(a+b for a,b in zip(pose[:3], transform(pose[3:], off)))


def angle(a,b):
    qa, qb = a[3:], b[3:]
    dot = sum(x*y for x,y in zip(qa,qb)) / (math.hypot(*qa) * math.hypot(*qb))
    return 2*math.degrees(math.acos(min(1, abs(dot))))


def observe(k, frames):
    feet = {12:"hm100_lage",15:"hm100_rage"}
    slope = .194 if k == "slope" else 0
    size = HEIGHTS.get(k, 1.84) / 1.84
    pivots = (-.151 * size, .126 * size)
    planted, drift, highest, common = [], [], [], []
    def height(p): return p[1] + p[2]*slope
    air, errors = [], []
    for t,(pose,state) in enumerate(frames):
        assert len(pose) == 18 and all(math.isfinite(x) for body in pose for x in body)
        support = 0
        for a,b,length in ((4,5,.317),(7,8,.317),(5,6,.342),(8,9,.342),(10,11,.438),(13,14,.438)):
            errors.append(abs(math.dist(pose[a][:3],pose[b][:3]) - length * size))
        for shin in (11,14):
            ankle = moved(pose[shin+1],(0,.093 * size,.043 * size))
            errors.append(abs(math.dist(pose[shin][:3],ankle) - .427 * size))
        for slot,age in feet.items():
            foot = pose[slot]
            points = [moved(foot,(0,0,z)) for z in pivots]
            gap = min(map(height, points))
            if state[age]<=0:
                planted.append((abs(gap)*1000,slot,t))
                support += gap < .004
            else: highest.append(gap)
            if t and gap < .003:
                last = frames[t-1][0][slot]
                if min(height(moved(last,(0,0,z))) for z in pivots) < .003:
                    pivot = min(pivots,key=lambda z:height(moved(last,(0,0,z))))
                    a,b = (moved(q,(0,0,pivot)) for q in (last,foot))
                    drift.append((math.hypot(a[0]-b[0],a[2]-b[2])*1000,slot,t))
        air.append(support==0)
        if t:
            old = frames[t-1][0]
            common.extend((angle(q,r),i,t) for i,(q,r) in enumerate(zip(pose,old)))
    hip = [p[0] for p,v in frames]
    high = max((math.dist(a[:3],b[:3]),i) for i,(a,b) in enumerate(zip(hip,hip[1:])))
    grip = max((math.dist(p[6][:3],moved(p[16],(0,-.15,0))),i) for i,(p,v) in enumerate(frames))
    return {"sole":max(planted), "slip":max(drift), "lift":max(highest,default=0),
            "air":sum(air), "joint":max(common), "hip":high, "grip":grip,
            "both_feet_mm":sum(i[0] for i in drift), "limbs_mm":max(errors)*1000}


class Grounding(unittest.TestCase):
    def test_native_footprints_and_hands(self):
        with tempfile.TemporaryDirectory() as work:
            takes = rehearsal(Path(work))
        self.assertEqual(len(takes), len(CASES))
        for case, frames in takes.items():
            with self.subTest(case=case):
                self.assertEqual(len(frames), LENGTH)
                stats = observe(case, frames)
                self.assertLess(stats["sole"][0], .2)
                self.assertLess(stats["slip"][0], 1)
                self.assertLess(stats["both_feet_mm"], 3)
                self.assertGreater(stats["lift"], .03)
                self.assertLess(stats["limbs_mm"], .005)
                self.assertLess(stats["hip"][0], .145)
                self.assertLess(stats["joint"][0], 60 if case in CASES[7:] else 40)
                self.assertLess(math.dist(frames[-1][0][0][:3],frames[-20][0][0][:3]), .015)
                for foot in (12,15):
                    self.assertLess(math.dist(frames[-1][0][foot][:3],frames[-20][0][foot][:3]), .001)
                if case == "chop" or case in HEIGHTS:
                    self.assertLess(stats["grip"][0], .0001)
                    self.assertGreater(min(moved(p[16], (0, 1.073, 0))[1] for p, _ in frames), .023)
                self.assertLess(max(math.dist(p[9][:3], p[16][:3]) for p, _ in frames), .00001)
                if case in ("sprint","restart"):
                    self.assertGreater(stats["air"], 18)
                    self.assertGreater(stats["lift"], .16)
                    self.assertLess(frames[-1][1]["cb100_z"], -8)
                elif case != "evade":
                    self.assertEqual(stats["air"], 0)
                if case in ("walk","slope"): self.assertLess(frames[-1][1]["cb100_z"], -3.8)
                if case == "strafe": self.assertGreater(frames[-1][1]["cb100_x"], 3.8)
                if case == "back": self.assertGreater(frames[-1][1]["cb100_z"], 3.8)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        for key,frames in rehearsal(Path(work)).items():
            print(key, observe(key,frames))
