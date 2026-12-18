"""Measure imported root travel, grip and heel placement in native poses."""
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from authoring import combat, motionclips
from authoring.combat.test_humanoid import angle, moved
from authoring.project import Project
from scenes.combat import action, check, make

SPAN = 130
START = 8
CASES = [(1.57,0,0), (1.914,.63,0), (2.15,-1.23,.145), (1.84,2.52,-.21)]

RULE = """
rule("sample", w => {
    const t = w.tick % SPAN
    const [height,yaw,slope] = CASES[Math.floor(w.tick / SPAN)]
    const actor = {...lungeActor(0), height,yaw,spawn:motionVec()}
    const ground: MotionGround = p => ({
        point:motionVec(p.x,-slope*p.z,p.z), normal:motionUnit(motionVec(0,1,slope))
    })
    const control = () => ({reset:t===0, action:t===START ? 4 : 0})
    combatStep(w,[actor],control,f => {
        const facing = motionRotate(motionYaw(yaw),motionVec(0,0,-3))
        const other = {...f,position:motionAdd(f.position,facing)}
        return lungePose(w,f,[f,other],ground)
    },{ground})
})
"""


def perform(folder,name):
    base = combat.create(folder/"start",[100])
    source = action.write(folder/"source.gltf")
    root = motionclips.create(folder/"actor", source,"lunge",animation=name,
                              source=base.root,root="Travel",ticks=action.INTERVALS)
    for file in ("sparring.ts","lunge.ts"):
        shutil.copyfile(make.HERE/file,root/"rules"/file)
    game = Project(root)
    world = game.worlds[game.first]
    bones = "".join(f"{n}.body static\n{n}.shape ball .03\n{n}.collision off\n"
                    f"{n}.position 0 1 0\n" for n in range(100,118))
    world.write_text(bones+world.read_text())
    rule = RULE.replace("CASES",str([list(row) for row in CASES]))
    (root/"rules"/"main.ts").write_text(rule.replace("SPAN",str(SPAN)).replace("START",str(START)))
    watch = [f"body:{i}" for i in range(100,118)]
    watch += ["cb100_x","cb100_z","cb100_age","cb100_move","hm100_lage","hm100_rage"]
    cmd = ["--ticks",str(SPAN*len(CASES)), "--hashes",folder/"poses.hashes",
           "--trace",folder/"poses.tsv","--watch",",".join(watch)]
    try:
        game.run("run",cmd,timeout=30,capture_output=True,text=True)
    except subprocess.CalledProcessError as e:
        raise AssertionError(e.stderr[-2000:]) from e
    motion = motionclips.travel(motionclips.load(source,name),"Travel",action.INTERVALS)
    return check.table(folder/"poses.tsv")[1:],motion


def distances(case, rows, travel, still):
    height,yaw,slope = case
    size = height/1.84
    values = [row[1] for row in rows]
    body = [row[3] for row in rows]
    start = START-1
    sole,grip,turn,reach,root = [],[],[],[],[]
    for t,p in enumerate(body):
        v = values[t]
        if start < t <= start+action.INTERVALS:
            assert v["cb100_move"]==4 and v["cb100_age"]==t-start-1
            d = travel[t-start]
            root.append(math.dist((v["cb100_x"],v["cb100_z"]),(d*math.sin(yaw),-d*math.cos(yaw))))
        if t:
            turn.extend(angle(value,body[t-1][k]) for k,value in p.items())
        grip.append(math.dist(p[106][:3],moved(p[116],(0,-.143,0))))
        grip.append(math.dist(p[109][:3],p[116][:3]))
        for limb in (104,107):
            reach.append(abs(math.dist(p[limb][:3],p[limb+1][:3])-.317*size))
            reach.append(abs(math.dist(p[limb+1][:3],p[limb+2][:3])-.342*size))
        support = 0
        for boot,key in ((112,"hm100_lage"),(115,"hm100_rage")):
            ankle = moved(p[boot],(0,.093*size,.043*size))
            reach.append(abs(math.dist(p[boot-1][:3],ankle)-.427*size))
            reach.append(abs(math.dist(p[boot-2][:3],p[boot-1][:3])-.438*size))
            if v[key] <= 0:
                support += 1
                points = [moved(p[boot],(0,0,z*size)) for z in (-.151,.126)]
                sole.append(abs(min(y+slope*z for x,y,z in points)))
        assert support > 0
    if still:
        heel = max(math.dist(p[k][:3],body[0][k][:3]) for k in (112,115) for p in body)
    else:
        # Independently reconstruct the right heel on each floor plane.
        c,s = math.cos(yaw),math.sin(yaw)
        x,z = .178*size,-.558-.548*size
        center = (c*x-s*z,s*x+c*z)
        at = (center[0],-slope*center[1],center[1])
        c,s = math.cos(yaw+.019),math.sin(yaw+.019)
        back = (-s,-slope*c,c)
        heel_target = tuple(a+.126*size*b/math.hypot(*back) for a,b in zip(at,back))
        land = start+35
        assert values[land]["hm100_rage"]==0 and values[land-1]["hm100_rage"]>0
        heel = max(math.dist(moved(p[115],(0,0,.126*size)),heel_target)
                   for p in body[land:start+60])
    return dict(heel=heel,root=max(root),reach=max(reach),sole=max(sole),grip=max(grip),turn=max(turn))


class Performance(unittest.TestCase):
    def test_planted_step_and_in_place(self):
        for name in ("Step","Hold"):
            with tempfile.TemporaryDirectory() as work:
                rows,path = perform(Path(work),name)
            self.assertEqual(len(rows),SPAN*len(CASES))
            self.assertEqual(len(path),action.INTERVALS+1)
            if name=="Step":
                self.assertAlmostEqual(path[35],.558,places=6)
                self.assertLess(min(path),-.06)
                self.assertGreater(max(path),path[-1]+.12)
            else:
                self.assertFalse(any(path))
            for i,case in enumerate(CASES):
                with self.subTest(name=name,case=case):
                    result = distances(case,rows[SPAN*i:SPAN*(i+1)],path,name=="Hold")
                    self.assertLess(result["heel"],.00001)
                    self.assertLess(result["sole"],.00001)
                    self.assertLess(result["grip"],.00001)
                    self.assertLess(result["reach"],.00001)
                    self.assertLess(result["root"],1e-8)
                    self.assertLess(result["turn"],30)
