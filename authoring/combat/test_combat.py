"""Combat timing and replay through the public extension resolver and native player."""
import csv
from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring.combat import create
from authoring.project import inventory


RULE = """
function expectCombat(pass: boolean, t: number, message: string): void {
    if (!pass) throw Error("Combat test on step " + t + " " + message)
}

rule("duel", w => {
    const t = w.tick % 32, test = Math.floor(w.tick / 32)
    const crossing = test === 4 || test === 5 || test === 12
    const reset = t === 0
    function actor(id: number, side: number): CombatActor {
        const joint = {body: id, a: motionVec(0, -.2), b: motionVec(0, .2), radius: .12}
        const edge = {...joint, body: id + 1, radius: .04, name: "tip"}
        const attack: CombatStrike = {
            id: 1, kind: "strike", windup: 4, active: 3, recovery: 6, cost: 15,
            edges: [edge], damage: 35, poise: 20, impulse: 45, effectiveMass: 1.15, stagger: 8, stop: 2,
            cancel: {after: 3, into: [2]}
        }
        // Change only timing, reach and damage in a second weapon record.
        const reach = test === 19 ? -.18 : 0
        const tip = {...edge, a: motionVec(0,-.2,reach), b: motionVec(0,.2,reach)}
        const variant: CombatStrike = {...attack, id:5, windup:8, active:2, recovery:11,
                                       edges:[tip], damage:21, cancel:undefined}
        const plate = {...joint, body: id + 2, material: "plate"}
        const physical = test === 10 || test === 11
        const z = (test === 19 || test === 20) && side < 0 ? -1.18 : side
        return {id, spawn: motionVec(0, 0, z), yaw: side < 0 && test !== 7 ? Math.PI : 0,
            radius: .3, height: 1.8, mass: 75, speed: 5, turn: 3, health: test === 12 ? 30 : 100,
            stamina: test === 6 ? 14 : test === 9 ? 18 : 100, poise: test === 1 ? 40 : 20,
            guard: {angle: 2.2, material: "mail", surfaces: physical ? [plate] : undefined},
            moves: [attack, variant, {...attack, id:2, cost:20, advance:.5},
                    {id: 3, kind:"evade", windup: 2, active: 4, recovery: 3, cost: 12},
                    {id: 4, kind:"parry", windup: 2, active: 4, recovery: 3, cost: 9, stagger: 11},
                    {id: 6, kind:"action", windup: 2, active: 4, recovery: 3, cost: 9}],
            hurt: [{...joint, material: "flesh"}]}
    }
    const a = actor(10, 1), b = actor(20, -1)
    function control(self: CombatView): CombatIntent {
        const first = self.actor.id === 10
        if (test === 13) return {reset, move: motionVec(0,0,first ? -1 : 1)}
        if (test === 14) return {reset, move: first ? motionVec(1) : motionVec()}
        if (test === 21) return {reset, action: first && t === 1 ? 6 : 0}
        if (test === 22) return {reset, action: t === 1 ? (first ? 1 : 6) : 0, guard: !first}
        if (test >= 19) return {reset, action: first && t === 1 ? 5 : 0}
        if (first) return {reset, action: t === 1 ? 1 : test === 8 && t === 7 ? 2 : 0}
        if (crossing) return {reset, action: t === 1 ? 1 : 0}
        if (test === 17) return {reset, action: t === 4 ? 3 : 0}
        if (test === 18) return {reset, action: t === 3 ? 3 : 0}
        if (test === 2 || test === 3) return {reset, action: t === 1 ? test + 1 : 0}
        const guard = test === 7 || test === 9 || test === 10 || test === 11 || test === 15
        return {reset, guard}
    }
    function pose(self: CombatView): MotionPart[] {
        const id = self.actor.id, side = id === 10 ? 1 : -1
        const part = (k: number, x: number, z: number) =>
            ({id:id+k, position:motionAdd(self.position,motionVec(x,1,z)), rotation:motionQuat()})
        const delay = test === 5 && side === -1 ? -.62 : 0
        // At the last windup picture both ends are clear. A blade then
        // crosses x=0 on the first active tick, finishing clear again.
        const x = self.active ? 1 + delay : -1
        return [part(0,0,0), part(1,x,-2*side), part(2,test === 11 ? .6 : -.55,0)]
    }
    const obstacles = test === 16 ? [{body:90,material:"stone"}] :
                      test === 14 ? [{body:91,material:"wood"}] : []
    const result = combatStep(w, REVERSE_ORDER ? [b,a] : [a,b], control, pose, {obstacles})
    const [left, right] = result.actors, contacts = result.contacts
    const c = contacts[0]
    const must = (ok: boolean, message: string) => expectCombat(ok, w.tick, message)
    const expected = test === 6 || test === 13 || test === 14 || test === 20 || test === 21 ? 0 :
                     test === 4 || test === 12 ? 2 : 1
    const contactAge = test === 19 || test === 20 ? 9 : 5
    must(contacts.length === (t === contactAge ? expected : 0), "contact count " + contacts.length)
    if (test < 19 && t === 5 && expected) {
        must(c.tick === w.tick + 1 && c.attacker === 10 && c.move === 1 &&
             c.weapon === 11 && c.edgeName === "tip", "event identity")
        const kind = test === 2 || test === 18 ? "evade" : test === 3 ? "parry" : test === 9 ||
                     test === 10 || test === 15 ? "block" : test === 16 ? "wall" : "hit"
        must(c.kind === kind, "expected " + kind + " got " + c.kind)
        if (kind === "hit" && test !== 12) {
            must(c.damage === 35 && c.zone === 20 && c.material === "flesh" &&
                right.health === 65 && c.poise === 20, "hit metadata")
            must(Math.abs(c.time - .42) < .00006 && Math.abs(c.speed - 120) < .001,
                 "clock or edge speed " + c.time + " " + c.speed)
            must(Math.abs(c.energy - 8280) < .01, "edge energy")
            must(Math.abs(motionLength(c.impulse) - 45) < .0001, "impulse")
        }
        if (test === 0) must(c.stagger === 8 && right.freeze === 2, "stagger and hold")
        if (test === 1) must(!c.stagger && right.poise === 20, "poise")
        if (test === 2) must(!c.damage && !left.freeze && !right.freeze, "clear evade")
        if (test === 3) must(left.stagger === 11 && right.health === 100, "parry")
        if (test === 4) must(left.health === 65 && right.health === 65, "simultaneous trade")
        if (test === 5) must(left.health === 100 && right.stagger === 8, "early interruption")
        if (test === 9) must(c.broken && right.health === 65 && right.stagger === 8, "guard break")
        if (test === 10) must(c.material === "plate" && c.zone === 22, "intercepting plate")
        if (test === 11) must(c.zone === 20, "guard too late")
        if (test === 12) must(contacts[1].lethal && c.lethal, "simultaneous lethal blows")
        if (test === 15) must(c.material === "mail" && right.stamina === 80 && !c.broken, "block")
        if (test === 16) must(c.target === 0 && c.zone === 90 && c.material === "stone" &&
                            left.stagger === 6 && right.health === 100, "wall occlusion")
    }
    if (test === 19 && t === 9) must(c.move === 5 && c.damage === 21 &&
                                    right.health === 79, "data-defined reach and timing")
    if (test === 20 && t === 31) must(right.health === 100, "20 mm short")
    if (test === 21 && t >= 1 && t <= 9) {
        must(left.move?.kind === "action" && left.age === t-1 &&
             left.active === (t >= 3 && t < 7) && left.stamina === 91, "action timing and cost")
    }
    if (test === 21 && t === 10) must(!left.move && right.health === 100, "action recovers")
    if (test === 22 && t === 5) must(right.active && !right.guard && c.kind === "hit" &&
        right.health === 65 && right.stagger === 8, "timed action remains vulnerable")
    if (test === 22 && t === 8) must(!right.move && right.stagger === 7, "action interrupted")
    if (test === 0) {
        if (t === 1) must(left.stamina === 85 && left.age === 0, "single stamina debit")
        if (t >= 1 && t <= 4) must(!left.active && left.phase <= 1, "windup")
        if (t === 6 || t === 7) must(left.age === 4 && !left.parts.length, "frozen pose")
        if (t === 8) must(right.velocity.x > 0 && motionLength(right.reaction) > 0, "recoil")
        if (t === 9) must(left.active, "last active step")
        if (t === 10) must(!left.active && left.phase > 2, "first recovery step")
        if (t === 16) must(!left.move && right.stagger === 0, "release after recovery")
    }
    if (test === 6) must(!left.move && left.stamina === 14, "insufficient stamina")
    if (test === 8 && t === 13) must(left.move?.id === 2 && left.age === 0 &&
                                    left.stamina === 65, "buffer across stop and chain")
    if (test === 15 && t === 8) must(!left.move && left.stagger === 5, "intact guard stops swing")
    if (test === 17 && t === 5) must(right.health === 65, "late evade")
    if (test === 18 && t === 5) must(right.health === 100, "first active tick evades")
    if (test === 12 && t === 8) must(left.fallen === 1 && right.fallen === 1, "fall follows hold")
    if (test === 13 && t === 28) must(Math.abs(left.position.z - right.position.z - .6) < .0002,
                                      "body spacing")
    if (test === 14 && t === 31) must(Math.abs(left.position.x - .699) < .0005 &&
                                      Math.abs(left.yaw - Math.PI / 2) < .001, "wall and turn")
    w.set("checked", w.tick + 1)
})
"""


class Timing(unittest.TestCase):
    def world(self):
        parts = ["value.checked 0\n"]
        for owner in (10, 20):
            for i in range(3):
                n = owner + i
                parts.append(f"{n}.body static\n{n}.shape ball .04\n"
                             f"{n}.position 0 1 0\n{n}.collision off\n")
        for n, x, z in [(90, -.67, -1), (91, 1, 1)]:
            parts.append(f"{n}.body static\n{n}.shape box .002 3 .6\n{n}.position {x} 1 {z}\n")
        return "".join(parts)

    def test_combat_order_and_replay(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = create(folder/"duel", [10, 20])
            self.assertEqual(list(game.components), ["motion", "combat", "humanoid"])
            world = game.worlds[game.first]
            world.write_text(self.world() + world.read_text())
            ticks = 23 * 32
            for name in ("normal", "reversed"):
                order = str(name == "reversed").lower()
                (game.root/"rules"/"main.ts").write_text(RULE.replace("REVERSE_ORDER", order))
                trace = folder/(name+".trace")
                args = ["--ticks", str(ticks), "--hashes", folder/name, "--trace", trace,
                        "--watch", "checked,body:11,body:20,body:21"]
                try:
                    game.run("run", args, text=True, capture_output=True, timeout=30)
                except subprocess.CalledProcessError as e:
                    self.fail(e.stderr)
                with trace.open() as stream:
                    rows = list(csv.DictReader(stream, delimiter="\t"))
                self.assertEqual(len(rows), ticks + 1)
                self.assertEqual(rows[-1]["values"], "checked=" + str(ticks))
            self.assertEqual((folder/"normal").read_bytes(), (folder/"reversed").read_bytes())

    def test_copy_and_refuse_collision(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            create(folder/"source", [10,20])
            old = inventory(folder/"source")
            with self.assertRaisesRegex(ValueError, "Name in use"):
                create(folder/"another", [10,20], folder/"source")
            self.assertFalse((folder/"another").exists())
            self.assertEqual(inventory(folder/"source"), old)
