"""An upstage threat must clear the foreground actor without a target lock."""
import csv
from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring import followcam, project
from authoring.followcam.test_followcam import digits
from authoring.sightline import project as screen


RULE = """
rule("shoulder", w=>{
    const a=followClamp((w.tick-20)/45)
    const hero={id:100,height:1.89,yaw:0,position:followVec()}
    const foe={id:200,height:1.815,position:followVec(-.715,0,-3)}
    const options={framing:"shoulder",distance:4.19,fov:52,initialPitch:.11,
        shoulderAngle:.157-.478*a} as const
    const plan=followPlan(w,1,hero,[foe],{},options)
    if (plan.target || Math.abs(plan.forward.x)>.0001) throw Error("Aim moved at "+w.tick)
    followCamera(w,plan,hero,[foe])
})
"""


class Shoulder(unittest.TestCase):
    def test_sides(self):
        hero = dict(id=100, height=1.89, yaw=0, position=dict(x=0, y=0, z=0))
        options = dict(framing="shoulder", distance=4.19, fov=52, initialPitch=.11)
        for side in (-1, 1):
            shot = followcam.start(hero, dict(options, shoulderAngle=side*.321))
            camera = dict(position=tuple(shot["eye"].values()), fov=shot["fov"],
                          target=digits(shot["target"].values()))
            player = screen(camera, (0, 1.3, 0))[0]
            threat = screen(camera, (side*.715, 1.3, -3))[0]
            self.assertTrue(.25 < player < .75)
            self.assertGreater((threat-player)*side, .13)
        self.assertEqual(followcam.start(hero, options),
                         followcam.start(hero, dict(options, shoulderAngle=.157)))
        for angle in (-.43, .43, "0"):
            with self.assertRaises(subprocess.CalledProcessError):
                followcam.start(hero, dict(options, shoulderAngle=angle))

    def test_crossing(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            project.create(root/"empty", "empty")
            game = followcam.create(root/"play", root/"empty")
            (game.root/"rules"/"main.ts").write_text(RULE)
            project.Project(game.root).run("run", ["--ticks", "144", "--trace", root/"trace",
                                                     "--hashes", root/"audit"],
                                           text=True, stdout=subprocess.PIPE, timeout=30)
            with (root/"trace").open() as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual(len(rows), 145)
        before = None
        for tick, row in enumerate(rows[1:]):
            view = row["view"].split()
            camera = dict(position=tuple(map(float, view[1:4])), target=" ".join(view[4:7]),
                          fov=float(view[7]))
            u = screen(camera, (0, 1.3, 0))[0]
            v = screen(camera, (-.715, 1.3, -3))[0]
            self.assertTrue(.24 < u < .76)
            if before is not None:
                self.assertLess(abs(u-before), .018, tick)
            before = u
            if tick == 18:
                self.assertLess(abs(u-v), .03)
            if tick >= 90:
                self.assertGreater(u-v, .13)
