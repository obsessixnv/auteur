"""Between-picture contacts. Run with python3 -B -m unittest authoring.combat.test_motion."""
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from authoring.impact_check import segment_distance
from authoring.project import ENGINE, Project

SOURCE = Path(__file__).with_name("motion.ts").read_text()


def node(script, source=SOURCE):
    result = subprocess.run(["node", "--input-type=commonjs-typescript", "-"],
                            input=source + "\n" + script, text=True, capture_output=True,
                            timeout=20)
    if result.returncode:
        raise AssertionError(result.stderr[:2500])
    return json.loads(result.stdout)


CONTACTS = """
function fastPass() {
    const o = motionVec()
    const dot = {a: o, b: o, radius: .05}
    const from = motionFrame(motionVec(-1)), to = motionFrame(motionVec(1))
    const path = motionSweep(dot, from, to)
    const target = motionSweep(dot, to, from)
    const hit = motionImpact(path, target)
    if (!hit || Math.abs(hit.time - .475) > .00003 || Math.abs(hit.point.x) > .0001 ||
        hit.normal.x !== -1 || hit.direction.x !== 1 || hit.speed !== 240) {
        throw Error("Crossing paths " + JSON.stringify(hit))
    }
    const tangent = motionSweep(dot, motionFrame(motionVec(-.123, .1)))
    const touch = motionImpact(path, tangent)
    if (!touch || Math.abs(touch.time - .4385) > .0001) throw Error("Missed a grazing touch")
    for (const gap of [.0002, .02]) {
        const miss = motionSweep(dot, motionFrame(motionVec(-.123, .1 + gap)))
        if (motionImpact(path, miss)) throw Error("A near miss must remain a miss " + gap)
    }

    const blade = {a: motionVec(0, .74), b: motionVec(0, 1.06), radius: .013}
    const handle = motionFrame(o)
    const near = motionSweep(dot, motionFrame(motionVec(0, .23)))
    const far = motionSweep(dot, motionFrame(motionVec(-1)))
    if (motionImpact(motionSweep(blade, handle), near)) throw Error("Damaging shaft")
    for (const sign of [-1, 1]) {
        const arc = motionSweep(blade, handle, motionFrame(o, motionQuat(0, 0, sign, 0)))
        if (motionImpact(arc, near)) throw Error("Rotation collapsed onto its chord")
        const strike = motionImpact(arc, far)
        const first = Math.acos(.063) / Math.PI
        if (!strike || Math.abs(strike.time - first) > .00004 || strike.separation > .0001)
            throw Error("Wrong angular contact " + JSON.stringify(strike))
    }
    const wall = {frame: motionFrame(motionVec(-.175)), half: motionVec(.001, 3, 5)}
    const scrape = motionImpact(path, wall)
    if (!scrape || Math.abs(scrape.point.x + .176) > 1e-9 ||
        Math.abs(scrape.time - .387) > .000055) throw Error("Missed a thin wall")
    const diagonal = {frame: motionFrame(o, motionYaw(Math.PI / 4)), half: wall.half}
    const oblique = motionImpact(path, diagonal)
    if (!oblique || Math.abs(oblique.normal.x + Math.SQRT1_2) > 1e-9 ||
        Math.abs(oblique.time - (1 - .051*Math.SQRT2)*.5) > .000055)
        throw Error("Missed a rotated wall")
    return hit.time
}
"""


class Contacts(unittest.TestCase):
    def test_native_ccd(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"scene.world").write_text("1.view 50\n1.position 0 0 3\n"
                                              "1.target 0 0 0\nworld.complete\n")
            rules = folder/"rules"
            rules.mkdir()
            (rules/"motion.ts").write_text(SOURCE)
            (rules/"checks.ts").write_text(CONTACTS +
                '\nrule("passes", w => { w.report("clear", fastPass()) })\n')
            for name in ("first", "again"):
                run = subprocess.run([ENGINE, "run", folder/"scene.world", "--rules", rules,
                                      "--ticks", "12", "--hashes", folder/name],
                                     env=Project.environment(), text=True, capture_output=True, timeout=30)
                self.assertEqual(run.returncode, 0, run.stderr)
            hashes = (folder/"first").read_text()
            self.assertEqual(len(hashes.splitlines()), 13)
            self.assertEqual(hashes, (folder/"again").read_text())

    def test_independent_impact_check(self):
        rng = random.Random(562)
        cases = []
        for i in range(1200):
            a, b, c, d = [tuple(rng.uniform(-2, 2) for _ in range(3)) for _ in range(4)]
            if i % 4 == 1: a = b
            if i % 7 == 1: c = d
            if i % 9 == 1: d = tuple(x + y - z for x, y, z in zip(c, b, a))
            cases.append((a, b, c, d))
        values = node("const data=" + json.dumps(cases) + """
            console.log(JSON.stringify(data.map(([a,b,c,d]) => {
                const near = motionClosest({a:motionVec(...a),b:motionVec(...b)},
                                           {a:motionVec(...c),b:motionVec(...d)})
                return motionLength(motionSub(near.a, near.b))
            })))""")
        self.assertEqual(len(values), len(cases))
        for value, segments in zip(values, cases):
            self.assertAlmostEqual(value, segment_distance(*segments), delta=1e-9)

    def test_arbitrary_crossings(self):
        # Put a point of each rotating segment through the same spot at the
        # chosen time. No sample schedule is allowed to see that time.
        rng = random.Random(64473)
        data = [[rng.uniform(.01, .99), *(rng.uniform(-1, 1) for _ in range(40))]
                for _ in range(1800)]
        result = node("const data=" + json.dumps(data) + """
        let total = 0, worst = 0, late = 0
        for (const row of data) {
            const t = row[0]
            function vec(k) { return motionVec(row[k], row[k+1], row[k+2]) }
            function cross(k) {
                const shape = {a: vec(k), b: vec(k+3), radius: .002}
                const delta = vec(k+6), axis = vec(k+9), angle = row[k+12] * Math.PI
                const on = motionBlend(shape.a, shape.b, (row[k+13]+1)*.5)
                const center = motionRotate(motionAxis(axis, angle*t), on)
                const origin = motionAlong(motionMul(center, -1), delta, -t)
                return motionSweep(shape, motionFrame(origin),
                    motionFrame(motionAdd(origin, delta), motionAxis(axis, angle)))
            }
            const hit = motionImpact(cross(1), cross(15))
            if (!hit) continue
            ++total
            worst = Math.max(worst, hit.separation)
            late = Math.max(late, hit.time - t)
            if (Math.abs(motionLength(hit.normal) - 1) > 1e-8 ||
                !Number.isFinite(hit.speed)) throw Error("Bad witness")
        }
        console.log(JSON.stringify({total,worst,late}))
        """)
        self.assertEqual(result["total"], len(data))
        self.assertLessEqual(result["worst"], .0001)
        self.assertEqual(result["late"], 0)
