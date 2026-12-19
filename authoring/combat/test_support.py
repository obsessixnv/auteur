"""An idle rider's contact points in a translating platform's coordinates."""
import csv
import math
from pathlib import Path
import tempfile
import unittest

from authoring.combat import create


RULE = """
function deckAt(t: number) {
    const k=motionSmooth(t,0,120)*motionSmooth(t,269,149)
    return motionVec(1.63*k,-5.27*k,-.73*k)
}
rule("ride",w=>{
    const t=w.tick
    const position=deckAt(t)
    const style={
        ground:(p:Vec3)=>({point:motionVec(p.x,position.y,p.z),normal:motionVec(0,1)}),
        supportDelta:motionSub(position,deckAt(t-1))
    }
    const parts=humanoidPose(w,{
        actor:{id:100,height:1.84}, position, velocity:motionVec(), yaw:0,
        clock:t, fresh:t===0 || t===56, guard:false, age:0, phase:0,
        stagger:0, fallen:0, reaction:motionVec()
    },style)
    for (const part of parts) {
        const {id,position:p,rotation:q}=part
        const joint=w.body(id)!
        joint.place(p.x,p.y,p.z)
        joint.turn(q.x,q.y,q.z,q.w)
    }
    w.body(900)!.place(position.x,position.y,position.z)
})
"""


class Support(unittest.TestCase):
    def test_soles_reverse_and_restart(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = create(folder/"platform", [100])
            world = game.worlds[game.first]
            bones = "".join(f"{n}.body static\n{n}.shape ball .03\n"
                            f"{n}.collision off\n{n}.position 0 1 0\n"
                            for n in [*range(100, 118), 900])
            world.write_text(bones + world.read_text())
            (game.root/"rules"/"main.ts").write_text(RULE)
            cmd = ["--ticks", "286", "--hashes", folder/"hashes", "--trace", folder/"trace",
                   "--watch", "body:112,body:115,body:900,hm100_lage,hm100_rage"]
            game.run("run", cmd, timeout=30, capture_output=True)
            with (folder/"trace").open() as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual(len(rows), 287)
        peak = 0
        for tick, row in enumerate(rows[1:]):
            fields = row["poses"].split()
            pose = {int(fields[j]): tuple(map(float, fields[j+1:j+4]))
                    for j in range(0, len(fields), 8)}
            peak = max(peak, -pose[900][1])
            local = [tuple(a-b for a,b in zip(pose[n], pose[900])) for n in (112,115)]
            if not tick:
                start = local
            for foot, anchor in zip(local, start):
                self.assertLess(math.dist(foot,anchor), .00001, (tick,foot,anchor))
            for field in row["values"].split():
                self.assertLessEqual(float(field.split("=")[1]), 0, tick)
        self.assertAlmostEqual(peak, 5.27)
