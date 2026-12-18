"""An ordinary right-stick turn at a deep T junction must reveal a target."""
import csv
import math
import subprocess
from pathlib import Path
import tempfile
import unittest

from authoring import followcam, project
from authoring.followcam.test_followcam import digits, rays
from authoring.sightline import dot, project as screen, slab, sub, unit


WALLS = [
    ((0, 1.8, 1.55), (13, 3.6, .4)), ((1.61, 1.8, -3), (.4, 3.6, 9)),
    ((-3.68, 1.8, -4.1), (4.54, 3.6, 6)), ((0, 3.76, 0), (12, .32, 12)),
]
RULE = """
rule("find", w => {
    const hero={id:100,position:followVec(),height:1.914,yaw:Math.PI/2}
    const other={id:300,position:followVec(0,0,-3.22),height:1.914}
    const plan=followPlan(w,1,hero,[other],{
        orbit:w.player(1).value("pan")/1000, toggle:w.player(1).pressed("focus")
    },{distance:3.72,fov:46.5,framing:"shoulder"})
    const shot=followCamera(w,plan,hero,[other])
    w.set("found", +shot.visible)
})
"""


class BlindCorner(unittest.TestCase):
    def test_press_and_turn_in_a_shallow_junction(self):
        self.turn(art=False)

    def turn(self, *, art):
        lines=["value.found 0"]
        for i,(p,size) in enumerate(WALLS, 900):
            lines.extend([f"{i}.body static",f"{i}.position {digits(p)}",f"{i}.shape box {digits(size)}"])
            if art:
                lines.append(f"{i}.collision off")
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            project.create(folder/"start", "empty")
            game=followcam.create(folder/"corner", folder/"start")
            world=game.worlds[game.first]
            world.write_text("\n".join(lines)+"\n"+world.read_text())
            script = RULE
            if art:
                from authoring import clearance
                clearance.bake(world, game.root/"rules", include="900:903",
                               minimum=(-6,-.1,-7), maximum=(6,4,2), cell=.04)
                script=script.replace('{distance:3.72', '{occluder:(a,b)=>clearanceProbe(bakedClearance,a,b),distance:3.72')
            (game.root/"rules"/"main.ts").write_text(script)
            game = project.Project(game.root)
            path=game.root/"turn.log"
            path.write_text("18 1 +pan=-800\n62 1 -pan\n80 1 +focus\n81 1 -focus\n")
            game.run("run",["--inputs",path,"--hashes",folder/"audit",
                            "--trace",folder/"trace","--ticks","160"],
                     text=True,stdout=subprocess.PIPE,timeout=30)
            with (folder/"trace").open() as stream:
                rows=list(csv.DictReader(stream,delimiter="\t"))
        self.assertEqual(len(rows),161)
        previous=None
        for t,row in enumerate(rows[1:], 1):
            v=list(map(float,row["view"].split()[1:]))
            eye=v[:3]
            aim=unit(sub(v[3:6],eye))
            angle=v[6]
            points=[(0,1.914*.62,0), *rays(eye,aim,angle)]
            if previous:
                p,f,z=previous
                points.append(p)
                self.assertLess(math.dist(eye,p),.275,t)
                self.assertGreater(dot(aim,f),math.cos(math.radians(4.5)),t)
                self.assertLess(abs(angle-z),2,t)
            for center,size in WALLS:
                for point in points:
                    self.assertIsNone(slab(sub(eye,center),sub(point,eye),size),(t,center,point))
            if t==80:
                self.assertGreater(dot(aim,(0,0,-1)),.90)
            if t>=81:
                state={k:float(v) for k,v in (s.split('=') for s in row['values'].split())}
                self.assertEqual((state['found'],state['fc1_lock']),(1,300),t)
                camera={"position":eye,"target":" ".join(row["view"].split()[4:7]),"fov":angle}
                a=screen(camera,(0,1.28,0))
                b=screen(camera,(0,1.28,-3.22))
                self.assertTrue(a and b and all(.035<u<.965 for u in (*a,*b)),(t,a,b))
                self.assertGreater(math.dist(a,b),.082,(t,a,b))
            previous=eye,aim,angle
