"""Delayed decisions through the native extension resolver, without a camera or skin."""
import csv
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring import combat, project, tactics

LENGTH = 1600
ACTIONS = """24 1 +cut
25 1 -cut
220 1 +block
434 1 -block
455 1 +right
486 1 -right
720 1 +back
838 1 -back
1424 1 +cut
1425 1 -cut
"""
FORK = ACTIONS.replace("24 1 +cut\n25 1 -cut\n", "").replace(
    "720 1 +back", "504 1 +right\n535 1 -right +chop\n536 1 -chop\n720 1 +back")

RULE = """
rule("encounter", w=>{
    const chapter=w.tick>=1400 ? 5 : Math.min(4,Math.floor(w.tick/220))
    const t=w.tick-(chapter===5 ? 1400 : 220*chapter)
    const v=motionVec, x=chapter===2 ? 10 : 0
    const duo=chapter===4
    function actor(id:number, spawn:Vec3):CombatActor {
        const body={body:id,a:v(0,-.24),b:v(0,.24),radius:.21,material:"leather"}
        const edge={body:id+1,a:v(0,0,-.07),b:v(0,0,.07),radius:.08}
        const cut:CombatStrike={kind:"strike",id:1,windup:24,active:8,recovery:27,cost:20,
            edges:[edge],poise:15,damage:12,stagger:28,stop:3,impulse:38,
            guardCost:chapter===5 ? 29 : undefined}
        return {id,spawn,yaw:id===10 ? 0 : Math.PI,team:id===10 ? 1 : 2,
            mass:82,height:1.82,radius:.35,speed:4.7,turn:5.2,health:180,poise:54,
            stamina:chapter===1 && id===10 ? 38 : chapter===5 && id===20 ? 36 : 100,
            guard:id===30 ? undefined : {angle:2.8,material:"plate"},hurt:[body],
            moves:[cut,{...cut,id:2,windup:18,cost:22},
                   {...cut,id:3,windup:32,guardCost:48,cost:31,recovery:40,poise:38},
                   {...cut,id:4,windup:28,recovery:28}]}
    }
    const a=actor(10,v(x,0,1.53))
    const b=actor(20,v(duo ? -1.32 : x,0,chapter===2 ? -6.31 : duo ? -2.04 : -.8))
    const c=actor(30,v(1.46,0,chapter===3 ? -4.13 : -2.42))
    const roster=duo ? [a,b,c] : chapter===3 ? [a,c] : [a,b]
    function control(self:CombatView,team:readonly CombatView[]):CombatIntent {
        if (!t) return {reset:true}
        if (self.actor.id===10) {
            const p=w.player(1)
            return {aim:team[1].position,guard:p.held("block"),
                move:v(p.value("right"),0,p.value("back")),
                action:p.pressed("cut") ? 1 : p.pressed("chop") ? 3 : 0}
        }
        const options:TacticsOptions={role:self.actor.id===20 ? "sentinel" : "pursuer",
            memory:chapter===2 ? 58 : 96,leash:chapter===3 ? 6.5 : 14}
        return tacticsIntent(w,self,REVERSE ? [...team].reverse() : team,team[0],options)
    }
    function pose(self:CombatView) {
        const center=motionAdd(self.position,v(0,1))
        const forward=v(Math.sin(self.yaw),0,-Math.cos(self.yaw))
        const hand=motionAlong(center,forward,self.active ? 2.64 : .74)
        return [{id:self.actor.id,position:center,rotation:motionQuat()},
                {id:self.actor.id+1,position:hand,rotation:motionQuat()}]
    }
    const walls=[{body:91,material:"stone"}]
    const result=combatStep(w,REVERSE ? roster.reverse() : roster,control,pose,{obstacles:walls})
    const hit=result.contacts[0]
    if (hit) {
        w.set("event",w.tick+1)
        w.set("source",hit.attacker)
        w.set("action",hit.move)
        w.set("kind",hit.kind==="block" ? 2 : 1)
        w.set("broken",+hit.broken)
    }
})
"""


def world():
    text = ["value.event 0", "value.source 0", "value.action 0", "value.kind 0", "value.broken 0",
            "91.body static", "91.position 14.4 2 -.5", "91.shape box 8 4 .45"]
    for i in [10, 11, 20, 21, 30, 31]:
        text.extend([f"{i}.body static", f"{i}.shape ball .03", f"{i}.collision off"])
    return "\n".join(text) + "\n"


def record(game, folder, name, actions, reverse=False):
    (game.root/"rules"/"main.ts").write_text(RULE.replace("REVERSE", str(reverse).lower()))
    log = folder / (name+".log")
    log.write_text(actions)
    args = ["--ticks", str(LENGTH), "--inputs", log, "--hashes", folder/name]
    if not reverse:
        args += ["--trace", folder/(name+".tsv")]
    try:
        game.run("run", args, text=True, capture_output=True, timeout=30)
    except subprocess.CalledProcessError as e:
        raise AssertionError(e.stderr) from e


def read(trace):
    with trace.open() as stream:
        return [{k:float(v) for k,v in (s.split("=") for s in row["values"].split())}
                for row in csv.DictReader(stream,delimiter="\t")]


class Decisions(unittest.TestCase):
    def test_decisions_and_input_fork(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            original = combat.create(folder/"cast", [10,20,30])
            stage = original.worlds[original.first]
            stage.write_text(world()+stage.read_text())
            before = project.inventory(original.root)
            game = tactics.create(folder/"trial", original.root, [20,30])
            self.assertEqual(project.inventory(original.root), before)
            record(game, folder, "baseline", ACTIONS)
            record(game, folder, "permuted", ACTIONS, True)
            record(game, folder, "fork", FORK)
            self.assertEqual((folder/"baseline").read_bytes(), (folder/"permuted").read_bytes())
            base = read(folder/"baseline.tsv")
            changed = read(folder/"fork.tsv")
        self.assertEqual(len(base), LENGTH+1)
        self.assertEqual(len(changed), len(base))
        contacts = [(t, r["source"], r["kind"], r["action"], r["broken"])
                    for t,r in enumerate(base) if t and r["event"]==t]
        self.assertEqual(contacts[0][1:], (10,2,1,0))
        self.assertEqual(contacts[1][1:], (20,1,2,0))
        self.assertLess(contacts[1][0], 120)
        self.assertTrue(any(220<t<440 and (a,k,m,b)==(20,2,3,1) for t,a,k,m,b in contacts))

        # Wait for the visible move to travel through the delayed samples.
        # Neither the button nor the fresh pose can change this tick's plan.
        def defender(row):
            return {k:v for k,v in row.items() if k.startswith(("cb20_", "ta20_"))}
        for t in range(25,36):
            # Private pending packets can differ. The action and bearing cannot.
            for field in ("cb20_move", "cb20_guard", "cb20_yaw", "ta20_mode", "ta20_cue"):
                self.assertEqual(base[t][field], changed[t][field], (field,t))
        self.assertTrue(any(r["ta20_mode"]==7 for r in base[36:50]))
        self.assertFalse(any(r["ta20_mode"]==7 for r in changed[36:50]))

        # Fork behind an opaque wall. Even the pending observations agree.
        self.assertGreater(abs(base[577]["cb10_x"]-changed[577]["cb10_x"]), 1)
        for t in range(516,630):
            self.assertFalse(base[t]["ta20_seen"], t)
            self.assertEqual(defender(base[t]), defender(changed[t]), t)
        self.assertTrue(any(r["ta20_mode"]==2 for r in base[472:540]))
        self.assertFalse(base[655]["ta20_memory"])
        self.assertLess(math.dist((base[655]["cb20_x"],base[655]["cb20_z"]), (10,-6.31)), .25)
        self.assertTrue(any(r["ta30_mode"]==3 for r in base[746:880]))
        self.assertLess(math.dist((base[880]["cb30_x"],base[880]["cb30_z"]), (1.46,-4.13)), .3)

        both = base[882:1401]
        self.assertTrue(any(r["ta30_mode"]==5 for r in both))
        self.assertFalse(any(r["cb20_move"] and r["cb30_move"] for r in both))
        self.assertGreater(min(math.hypot(r["cb20_x"]-r["cb30_x"], r["cb20_z"]-r["cb30_z"])
                               for r in both), 1.15)
        turns = [a for t,a,k,m,b in contacts if 880<t<=1400 and a in (20,30)]
        self.assertGreaterEqual(len(turns), 4)
        self.assertEqual(set(turns), {20,30})
        self.assertTrue(all(a!=b for a,b in zip(turns,turns[1:])))

        # The same cut now spends most of the defender's stamina on a
        # successful block. He must give ground before committing again.
        self.assertTrue(any(t>1400 and a==10 and k==2 and not b for t,a,k,m,b in contacts))
        tired = [r for r in base[1450:] if r["ta20_breath"]]
        self.assertGreater(len(tired), 20)
        self.assertFalse(any(r["cb20_move"] for r in tired))
        self.assertLess(min(r["cb20_z"] for r in tired), tired[0]["cb20_z"]-.23)
        self.assertGreater(tired[-1]["cb20_stamina"], tired[0]["cb20_stamina"]+7)

    def test_extension_validation(self):
        for ids in ([], [20,20], [0], [1.25]):
            with self.assertRaises(ValueError):
                tactics.declarations(ids)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            project.create(root/"empty", "empty")
            with self.assertRaisesRegex(ValueError, "Install combat"):
                tactics.create(root/"bare", root/"empty", [20])
            game = combat.create(root/"actors", [10,20])
            with self.assertRaisesRegex(ValueError, "Declare these combat"):
                tactics.create(root/"missing", game.root, [20,30])
            self.assertFalse((root/"missing").exists())
            installed = tactics.create(root/"first", game.root, [20])
            with self.assertRaisesRegex(ValueError, "already installed"):
                tactics.create(root/"again", installed.root, [20])
