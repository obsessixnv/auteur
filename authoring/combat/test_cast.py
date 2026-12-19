"""Cross the actor's current pose, guard and moving scenery in a single picture."""

from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring.combat import create
from authoring.combat.test_mechanism import WORLD


class Cast(unittest.TestCase):
    def test_interception(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = create(folder/"flight", [10,20])
            world = game.worlds[game.first]
            world.write_text(WORLD+world.read_text())
            for key in ("forward","reverse"):
                source = RULE.replace("REVERSE",str(key=="reverse").lower())
                (game.root/"rules"/"main.ts").write_text(source)
                try:
                    game.run("run", ["--ticks","10","--hashes",folder/key],
                             text=True,capture_output=True,timeout=30)
                except subprocess.CalledProcessError as e:
                    self.fail(e.stderr)
            hashes = (folder/"forward").read_text()
            self.assertEqual(len(hashes.splitlines()),11)
            self.assertEqual(hashes,(folder/"reverse").read_text())


RULE = """
rule("flight",w=>{
    const t = w.tick, o = motionVec()
    function actor(id: number,z: number): CombatActor {
        return {
            id,spawn:motionVec(0,0,z),yaw:0,radius:.26,height:1.75,
            mass:90,health:100,poise:30,stamina:80,speed:2,turn:5,team:id,
            hurt:[{body:id,a:o,b:o,radius:.28,material:"linen",name:"rib",damageScale:.7}],
            guard:{angle:Math.PI*.83,material:"brass",
                surfaces:[{body:id+1,a:o,b:o,radius:.087,material:"iron",name:"disk"}]},
            moves:[
                {kind:"parry",id:1,cost:8,windup:0,active:1,recovery:1,stagger:12},
                {kind:"evade",id:2,cost:6,windup:0,active:1,recovery:1}
            ]
        }
    }
    const actors = [actor(10,0),actor(20,2)]
    // A barrier crosses the shot at z=-1.85 only on step 7.
    const wall = {body:80,material:"wood",
        to:motionFrame(motionVec(t<7 ? -1 : 1,1,-1.85))}
    const walls:CombatObstacle[] = [wall,{body:81,material:"stone"}]
    if (REVERSE) { actors.reverse(); walls.reverse() }
    const result = combatStep(w,actors,
        f=>f.actor.id===10 ? {guard:t===1,action:t===2 ? 1 : t===4 ? 2 : 0} : {},
        f=>{
            const sideways = t===5 && f.actor.id===10 ? .73 : 0
            return [{id:f.actor.id,position:motionVec(sideways,1,f.position.z),rotation:motionQuat()},
                    {id:f.actor.id+1,position:motionVec(0,1,f.position.z-.483),rotation:motionQuat()}]
        },{obstacles:walls,environment:(frames,pushes,cast)=>{
            if (t===0) return []
            const bolt = (from:number,to:number,x=0) => motionSweep({a:o,b:o,radius:.034},
                motionFrame(motionVec(x,1,from)),motionFrame(motionVec(x,1,to)))
            const path = bolt(-3,3)
            if (t===1 || t===2) {
                const disk = cast(path)
                if (!disk || disk.kind!==(t===1 ? "block" : "parry") || disk.zoneName!=="disk" ||
                    disk.material!=="iron" || disk.zone!==11 || disk.target!==10 ||
                    Math.abs(disk.time-(3-.483-.087-.034)/6)>.0001)
                    throw Error("Guard "+JSON.stringify(disk))
                const rear = cast(bolt(1,-2))
                const under = cast(bolt(-3,3,.18))
                for (const rib of [rear,under]) {
                    if (!rib || rib.kind!=="hit" || rib.zoneName!=="rib" || rib.multiplier!==.7)
                        throw Error("Wrong side or missed shield "+JSON.stringify(rib))
                }
                const farther = cast(path,[10])
                if (farther?.target!==20 || cast(path,[10,20])) throw Error("Ignore selected actors")
                if (cast(bolt(-3,3,.341))) throw Error("Over-wide projectile")
            }
            if (t===4 && cast(path)?.kind!=="evade") throw Error("Active evade")
            if (t===5 || t===6) {
                const rib = cast(bolt(-3,3,.365))
                if (rib?.zone!==10 || rib.kind!=="hit") throw Error("Crossing a moving joint")
            }
            if (t===7) {
                const plank = cast(bolt(-3.7,0))
                if (plank?.target!==0 || plank.zone!==80 || plank.material!=="wood" ||
                    plank.kind!=="wall" || Math.abs(plank.time-.458)>.0001)
                    throw Error("Moving barrier "+JSON.stringify(plank))
            }
            if (t===8) {
                const hit = cast(path)
                if (!hit || hit.kind!=="hit" || hit.target!==10) throw Error("Caster")
                return [{target:hit.target,point:hit.point,damage:13,poise:8,stamina:1,
                         stagger:6,impulse:motionMul(hit.direction,16)}]
            }
            return []
        }})
    if (t===8 && result.actors[0].health!==87) throw Error("External loss")
})
"""
