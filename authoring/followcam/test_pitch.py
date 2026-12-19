"""Use the same lens at spawn and in play, including a fight against cover."""
import csv
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring import clearance, followcam, project
from authoring.followcam.test_followcam import digits, rays
from authoring.sightline import dot, project as screen, slab, sub, unit


SCREEN = ((.5, 1.15, 1.9), (3, 2.3, .45))
RULE = """
rule("turn", w => {
    const t=w.tick-80
    const phase=t*.041
    const yard=t>=0
    const hero={id:100, height:1.9, yaw:yard ? -.5 : 0,
        position:yard ? followVec(-.5+.4*Math.sin(phase),0,-.52+.42*Math.cos(phase))
                      : followVec(12,0,0),
        velocity:yard ? followVec(.984*Math.cos(phase),0,-1.0332*Math.sin(phase)) : followVec()}
    const other={id:200,height:1.8,position:followVec(.3,0,-1.98)}
    const actors=yard ? [other] : []
    const lens:FollowOptions={framing:"shoulder",distance:yard ? 3.55 : 4.8,
        fov:yard ? 47 : 53,initialPitch:-.035,lockPitch:.14,PROBE}
    const plan=followPlan(w,1,hero,actors,{
        pitchDelta:w.tick===2 ? .18 : 0, recenter:w.tick===27,
        reset:t===0, toggle:t===12
    },lens)
    if (t>=12 && followDot(followMove(plan,0,1),
                         followUnit(followSub(other.position,hero.position)))<.99999)
        throw Error("Lock changed the movement basis")
    const shot=followCamera(w,plan,hero,actors)
    if (t>=12 && (!shot.visible || shot.lock!==other.id)) throw Error("Lost target at " + w.tick)
})
"""


class Pitch(unittest.TestCase):
    def test_opening(self):
        hero = dict(id=100, height=1.9, yaw=0, position=dict(x=12, y=0, z=0))
        options = dict(framing="shoulder", distance=4.8, fov=53)
        landmark = (13, 13.7, -24)

        def margin(shot):
            view = dict(position=tuple(shot["eye"].values()), fov=shot["fov"],
                        target=digits(shot["target"].values()))
            return screen(view, landmark)[1]

        self.assertLess(margin(followcam.start(hero, options)), 0)
        self.assertGreater(margin(followcam.start(hero, dict(options, initialPitch=-.035))), .06)
        raised = followcam.start(hero, dict(options, initialPitch=-.31, distance=8))
        self.assertGreaterEqual(raised["eye"]["y"], .1*hero["height"]-1e-8)
        for field in ("initialPitch", "lockPitch"):
            for value in (-1, 2, "0"):
                with self.assertRaises(subprocess.CalledProcessError):
                    followcam.start(hero, {field: value})

    def test_pitch_and_cover(self):
        for baked in (False, True):
            with self.subTest(baked=baked), tempfile.TemporaryDirectory() as work:
                root = Path(work)
                project.create(root/"empty", "empty")
                game = followcam.create(root/"play", root/"empty")
                world = game.worlds[game.first]
                center, size = SCREEN
                cover = (f"900.body static\n900.shape box {digits(size)}\n"
                         f"900.position {digits(center)}\n")
                if baked:
                    cover += "900.collision off\n"
                world.write_text(cover+world.read_text())
                rules = game.root/"rules"
                if baked:
                    clearance.bake(world, rules, include="900", minimum=(-4,-1,-4),
                                   maximum=(4,4,4), cell=.04)
                probe = "occluder:(a,b)=>clearanceProbe(bakedClearance,a,b)" if baked else ""
                (rules/"main.ts").write_text(RULE.replace("PROBE", probe))
                game = project.Project(game.root)
                game.run("run", ["--ticks", "320", "--hashes", root/"audit", "--trace", root/"trace"],
                         text=True, stdout=subprocess.PIPE, timeout=30)
                with (root/"trace").open() as stream:
                    self.examine(list(csv.DictReader(stream, delimiter="\t")))

    def examine(self, rows):
        self.assertEqual(len(rows), 321)
        previous = None
        for t, row in enumerate(rows[1:]):
            view = row["view"].split()
            eye = tuple(map(float, view[1:4]))
            sight = unit(sub(tuple(map(float, view[4:7])), eye))
            fov = float(view[7])
            pitch = -math.asin(sight[1])
            if t in (0, 79):
                self.assertAlmostEqual(pitch, -.035, delta=.002)
            if t == 26:
                self.assertAlmostEqual(pitch, .145, delta=.002)
            if t == 80:
                previous = None
            probes = list(rays(eye, sight, fov))
            if previous:
                origin, before, angle = previous
                self.assertLess(math.dist(eye, origin), .275, t)
                self.assertGreater(dot(sight, before), math.cos(math.radians(4.5)), t)
                self.assertLess(abs(fov-angle), 2, t)
                probes.append(origin)
            previous = eye, sight, fov
            state = dict(v.split("=") for v in row["values"].split())
            player = (float(state["fc1_floorx"]), 1.29, float(state["fc1_floorz"]))
            target = (.3, 1.22, -1.98)
            if t >= 92:
                probes.append(target)
            center, size = SCREEN
            for point in (player, *probes):
                self.assertIsNone(slab(sub(eye, center), sub(point, eye), size), (t, eye, point))
            if t < 92:
                continue
            self.assertLess(abs(pitch), math.radians(18), t)
            if t == 319:
                self.assertAlmostEqual(pitch, .14, delta=.003)
            camera = dict(position=eye, target=" ".join(view[4:7]), fov=fov)
            a, b = screen(camera, player), screen(camera, target)
            self.assertTrue(a and b and all(.035 < u < .965 for u in (*a, *b)), (t,a,b))
            self.assertGreater(abs(a[0]-b[0]), .082, t)
