"""Motion between pictures for moving boxes, plus a native combat and replay test."""

import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from authoring.combat import create
from authoring.combat.test_motion import node


class Mechanism(unittest.TestCase):
    def test_swing_about_a_hinge(self):
        result = node("""
const offset = motionVec(1.7)
const pose = t => motionFrame(motionRotate(motionYaw(t),offset),motionYaw(t))
const spin = motionBox(motionVec(1.7,.1,.036),pose(-.7),pose(.7),offset)
const a = motionVec()
const hit = motionImpact(motionSweep({a,b:a,radius:.05},motionFrame(motionVec(3.21))),spin)
const miss = motionImpact(motionSweep({a,b:a,radius:.05},motionFrame(motionVec(3.452))),spin)
const near = motionBoxAt(spin,.5)
const avoid = motionVec(1.81,-.65,.21)
const pushed = []
const centre = motionSlide(avoid,avoid,1.7,.326,[spin],(i,hit,v)=>pushed.push([i,hit.time,v.z]))
const end = motionWindow(spin,1)
const after = motionWitness(motionSweep({a,b:a,radius:.326},motionFrame(motionVec(centre.x,0,centre.z))),end,0)
process.stdout.write(JSON.stringify([hit,!!miss,near.position,centre,pushed,after.gap]))
""")
        hit, miss, middle, centre, pushed, gap = result
        self.assertFalse(miss)
        self.assertAlmostEqual(middle["x"], 1.7, places=10)
        self.assertAlmostEqual(middle["z"], 0, places=10)
        # A perpendicular distance of .086 is the radius plus half thickness.
        from math import asin
        self.assertAlmostEqual(hit["time"], .5-asin(.086/3.21)/1.4, delta=3e-5)
        self.assertGreater(hit["speed"], 266)
        self.assertGreater(centre["z"], 1.4)
        self.assertGreaterEqual(gap, -.0001)
        self.assertTrue(pushed)
        self.assertEqual(pushed[0][0], 0)
        self.assertGreater(pushed[0][2], 145)
        self.assertEqual([x[1] for x in pushed], sorted(x[1] for x in pushed))

    def test_high_speed_box_crossings(self):
        # Intersection at an arbitrary point in each interval, including
        # off-centre rotation and both bodies translating at the same time.
        rng = random.Random(9711)
        data = [[rng.uniform(.01,.99), *(rng.uniform(-1,1) for _ in range(24))]
                for _ in range(1200)]
        result = node("const data=" + json.dumps(data) + """
let count = 0, worst = 0
for (const row of data) {
    const t = row[0]
    const vector = n => motionVec(row[n],row[n+1],row[n+2])
    const pivot = vector(1), travel = vector(4), offset = vector(7)
    const axis = vector(10), theta = row[13]*Math.PI
    function pose(s) {
        const q = motionAxis(axis,s*theta)
        return motionFrame(motionAdd(motionAlong(pivot,travel,s),motionRotate(q,offset)),q)
    }
    const half = motionVec(.016,.004,.003)
    const target = motionBox(half,pose(0),pose(1),offset)
    const edge = {a:vector(14),b:vector(17),radius:.001}
    const speed = vector(20)
    const origin = motionAlong(motionSub(pose(t).position,edge.a),speed,-t)
    const path = motionSweep(edge,motionFrame(origin),motionFrame(motionAdd(origin,speed)))
    const hit = motionImpact(path,target)
    if (!hit || hit.time > t+.0001) continue
    worst = Math.max(worst,motionWitness(path,target,hit.time).gap)
    ++count
}
process.stdout.write(JSON.stringify([count,worst]))
""")
        self.assertEqual(result[0],len(data))
        self.assertLessEqual(result[1],.0001)

    def test_moving_arm_and_blade(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = create(folder/"mill", [10,20])
            world = game.worlds[game.first]
            world.write_text(WORLD + world.read_text())
            for order in ["first","again"]:
                (game.root/"rules"/"main.ts").write_text(RULE.replace("ORDERED",str(order=="first").lower()))
                try:
                    game.run("run", ["--ticks","24","--hashes",folder/order],
                             text=True,capture_output=True,timeout=30)
                except subprocess.CalledProcessError as e:
                    self.fail(e.stderr)
            hashes = (folder/"first").read_text()
            self.assertEqual(len(hashes.splitlines()),25)
            self.assertEqual(hashes,(folder/"again").read_text())


WORLD = """10.body static
10.shape ball .2
10.collision off
11.body static
11.shape ball .02
11.collision off
20.body static
20.shape ball .2
20.collision off
21.body static
21.shape ball .02
21.collision off
80.body static
80.position -1 1 0
80.shape box .1 1 5
81.body static
81.position 8 1 0
81.shape box 1 1 1
"""


RULE = """
rule("saw",w=>{
    const t = w.tick
    const avatar = (id:number,z:number): CombatActor => ({
        id,spawn:motionVec(0,0,z),yaw:0,radius:.26,height:1.75,mass:90,health:100,
        poise:15,stamina:40,speed:2,turn:5,team:id,
        hurt:[{body:id,a:motionVec(),b:motionVec(),radius:.22,material:"iron"}],
        moves:[{kind:"strike",id:1,cost:8,windup:2,active:2,recovery:6,
                edges:[{body:id+1,a:motionVec(),b:motionVec(),radius:.03}],
                damage:30,poise:30,impulse:25,stagger:8}]
    })
    const roster = [avatar(10,1),avatar(20,-1)]
    const arm = {body:80,material:"wood",to:motionFrame(motionVec(t>=3?.46:-1,1))}
    const walls:CombatObstacle[] = [arm,{body:81,material:"stone"}]
    if (!ORDERED) {roster.reverse(); walls.reverse()}
    const state = combatStep(w,roster,
        f=>({action:f.actor.id===10 && t===1 ? 1 : 0}),
        f=>[{id:f.actor.id, position:motionAdd(f.position,motionVec(0,1)), rotation:motionQuat()},
            {id:f.actor.id+1, position:motionVec(-.4,1,f.position.z), rotation:motionQuat()}],
        {obstacles:walls, environment:(frames,pushes)=>{
            if (t!==3) {
                if (pushes.length) throw Error("Stationary beam pushed an actor")
                return []
            }
            if (pushes.length!==2 || pushes[0].target!==10 || pushes[1].target!==20)
                throw Error("One push for each actor")
            return pushes.map(p=>{
                if (p.body!==80 || p.material!=="wood" || Math.abs(p.velocity.x-87.6)>.005 ||
                    Math.abs(p.time-.69/1.46)>.0001) throw Error("Incorrect pressure "+JSON.stringify(p))
                return {target:p.target,point:p.point,impulse:motionVec(16),damage:19,poise:22,stagger:9}
            })
        }})
    if (t===3) {
        const hit = state.contacts[0]
        if (state.contacts.length!==1 || hit.kind!=="wall" || hit.material!=="wood" ||
            Math.abs(hit.time-.52/1.46)>.0001) throw Error("Blade missed a moving wall")
        for (const f of state.actors) {
            if (f.position.x<.7699 || f.position.x>.771 || f.health!==81 || f.stagger!==9)
                throw Error("Bad end pose or reaction")
        }
    }
    if (t===4 && (Math.abs(w.body(80)!.position.x-.46)>.0001 ||
        state.actors.some(f=>f.health!==81 || f.stagger!==8 || f.move)))
        throw Error("The pose and wound must survive one tick")
})
"""
