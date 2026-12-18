"""The public extension, deterministic selection and independently projected native frames."""
import csv
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

from authoring import followcam, project
from authoring.sightline import cross, dot, project as screen, slab, sub, unit


# Enclosure with an open side, a post and part of the ceiling. Test the screen
# corners and the travel of the eye against the boxes outside the TS solver.
WALLS = [
    ((0, 2, 4.7), (25, 4, .4)), ((-2.95, 2, -.6), (.74, 4, 9)),
    ((3.2, 2, 1.5), (.48, 4, 4.8)), ((.8, 2, -1.72), (.81, 4, .88)),
    ((-1, 3.2, 1), (4, .42, 3)),
]
TICKS = 96 + 640 + 760 + 800
RULE = """
rule("follow", w => {
    const now=w.tick
    const v=followVec
    function insist(ok:boolean, what:string) {
        if (!ok) throw Error("Camera tick " + now + " " + what)
    }
    function subject(id:number,x:number,z:number,height=1.84):FollowSubject {
        return {id,height,position:v(x,0,z),yaw:0}
    }
    if (now<96) {
        const post=now>=83
        const hero=post ? subject(1,.8,0) : {...subject(1,15,0),yaw:Math.PI/2}
        const subjects=post ? [subject(200,.8,-3.22)] :
            [subject(200,18,0),{...subject(300,now>=81 ? 12 : 18,0),alive:now!==2}]
        if (REVERSED) subjects.reverse()
        const input={toggle:now===0 || now===3 || now===82,cycle:now===1 ? 1 : 0,
            orbit:now>=5 && now<16 ? -1 : 0, recenter:now===19,reset:now===83,
            lock:now===81 ? 300 : now===83 || now===85 ? 200 : undefined}
        const options={grace:3,ignore:now===85 ? [904] : []}
        const plan=followPlan(w,1,hero,subjects,input,options)
        const shot=followCamera(w,plan,hero,subjects)
        if (now<4) insist(plan.target===[200,300,200,0][now],"tie, cycle, death or release")
        if (now===0) {
            const walk=followMove(plan,1,1)
            insist(Math.abs(walk.x-Math.SQRT1_2)<.00001 &&
                    Math.abs(walk.z-Math.SQRT1_2)<.00001,"move basis or normalization")
        }
        if (now===77) insist(Math.abs(plan.yaw-Math.PI/2)<.002,"recenter after free turn")
        if (now===81) insist(shot.lock===300,"explicit lock behind the player")
        if (post) {
            const held=now>=85 && now<89
            insist(shot.lock===(held ? 200 : 0),"wall acquisition or grace")
            insist(plan.visible===(now===85),"hidden selection")
        }
        return
    }

    const fight=now<736, spin=now>=1496
    const t=now-(fight ? 96 : spin ? 1496 : 736)
    const s=Math.sin(t*(fight ? .018 : .017))
    const [x,z]=fight ? [15+.65*s,1.53] : [(spin ? 1.75 : 2.16)*s,2.1-1.94*Math.cos(t*.017)]
    const p=v(w.value("x"),0,w.value("z"))
    const hero=subject(100,x,z)
    hero.velocity=t ? followOffset(v(),followSub(hero.position,p),60) : v()
    const gap=1.1+3.68*(1+Math.cos(t*.015))
    const roster=spin ? [] : fight ?
        [subject(200,14.29+s*.81,1.53-gap,1.57),subject(300,16.69+s*.74,1.5-gap*.88,2.15)] :
        [subject(200,-.61+1.04*s,-.7),subject(300,1.36+.84*s,-3.22,2.15)]
    if (REVERSED) roster.reverse()
    const input=spin ? {orbit:t>=7&&t<753 ? .88 : 0,recenter:t===756} : fight ?
        {toggle:t===3 || t===580,cycle:[130,242,358,471].includes(t) ? 1 : 0} :
        {toggle:t===1 || t===501,cycle:[155,271,386,579,685].includes(t) ? 1 : 0}
    const plan=followPlan(w,1,hero,roster,{...input,reset:!t})
    if (spin && t) {
        const camera=w.view(1)!
        const heading=followYaw(camera.position,camera.target)
        insist(followDot(followMove(plan,0,1),followAxis(heading))>.993,"forward drift")
    }
    const shot=followCamera(w,plan,hero,roster)
    if (fight && t>=3 && t<580) {
        insist(shot.lock===(t<130 || t>=242 && t<358 || t>=471 ? 200 : 300),"lost or wrong subject")
        insist(shot.visible,"selected subject left frame")
    }
    w.set("x",x)
    w.set("z",z)
    w.set("seen",+shot.visible)
})
"""


def digits(point):
    return " ".join(map(str, point))


def stage():
    rows = ["value.x 0", "value.z 0", "value.seen 0"]
    for i, (p, size) in enumerate([((0, -.2, 0), (60, .4, 60)), *WALLS], 900):
        rows.extend([f"{i}.body static", f"{i}.position {digits(p)}", f"{i}.shape box {digits(size)}"])
    return "\n".join(rows) + "\n"


def rays(eye, sight, fov):
    right = unit(cross(sight, (0, 1, 0)))
    up = cross(right, sight)
    size = math.tan(math.radians(fov / 2))
    for a in [-16 / 9, 16 / 9]:
        for b in [-1, 1]:
            yield tuple(e + .1 * (f + size * (a*r + b*u)) for e, f, r, u in zip(eye, sight, right, up))


class FollowCamera(unittest.TestCase):
    def examine(self, rows):
        self.assertEqual(len(rows), TICKS+1)
        prior = None
        occluded = visible = 0
        for now, row in enumerate(rows[97:], 96):
            marks = {k:float(v) for k,v in (s.split("=") for s in row["values"].split())}
            parts = row["view"].split()
            eye = tuple(map(float, parts[1:4]))
            fov = float(parts[7])
            aim = unit(sub(tuple(map(float, parts[4:7])), eye))
            camera = {"position":eye, "target":" ".join(parts[4:7]), "fov":fov}
            self.assertTrue(44.99 <= fov <= 76.01)
            for h in (0, 1.84):
                uv = screen(camera, (marks["x"], h, marks["z"]))
                self.assertIsNotNone(uv)
                self.assertTrue(all(.02 < u < .98 for u in uv), (now, uv))
            if now in (96, 736, 1496):
                prior = None
            if prior:
                last, axis, zoom = prior
                self.assertLess(math.dist(eye, last), .275, now)
                self.assertGreater(dot(aim, axis), math.cos(math.radians(4.5)), now)
                self.assertLess(abs(fov-zoom), 2, now)
            if now >= 736:
                hero = (marks["x"], 1.84*.62, marks["z"])
                probes = [hero, *rays(eye, aim, fov)]
                if prior:
                    probes.append(prior[0])
                for center, size in WALLS:
                    for p in probes:
                        self.assertIsNone(slab(sub(eye, center), sub(p, eye), size), (now, center, p))
                if now < 1496:
                    occluded += int(marks["fc1_hidden"] > 0)
                    visible += marks["seen"]
            prior = eye, aim, fov
        self.assertGreater(occluded, 30)
        self.assertGreater(visible, 485)

    def test_native_order_reset_occlusion_and_replay(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            project.create(folder/"source", "empty")
            before = project.inventory(folder/"source")
            game = followcam.create(folder/"study", folder/"source")
            self.assertEqual(project.inventory(folder/"source"), before)
            world = game.worlds[game.first]
            world.write_text(stage()+world.read_text())
            for name in ("normal", "reversed"):
                order = str(name == "reversed").lower()
                (game.root/"rules"/"main.ts").write_text(RULE.replace("REVERSED", order))
                args = ["--ticks", str(TICKS), "--hashes", folder/name]
                if name == "normal":
                    args += ["--trace", folder/"trace"]
                try:
                    game.run("run", args, text=True, capture_output=True, timeout=30)
                except subprocess.CalledProcessError as e:
                    self.fail(e.stderr)
            self.assertEqual((folder/"normal").read_bytes(), (folder/"reversed").read_bytes())
            with (folder/"trace").open() as stream:
                self.examine(list(csv.DictReader(stream, delimiter="\t")))

    def test_spawn_and_validation(self):
        hero = {"id":5, "height":1.83, "yaw":math.pi/2, "position":{"x":4,"y":0,"z":1}}
        shot = followcam.start(hero)
        self.assertEqual(shot["fov"], 45)
        self.assertGreater(shot["target"]["x"] - shot["eye"]["x"], 2.8)
        self.assertAlmostEqual(shot["target"]["z"], shot["eye"]["z"], places=5)
        for bad in ([1, 1], [], [-1], [True], [2**53]):
            with self.assertRaises(ValueError):
                followcam.declarations(bad)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            project.create(root/"source", "empty")
            with self.assertRaisesRegex(ValueError, "Declare each view"):
                followcam.create(root/"absent", root/"source", [2])
            self.assertFalse((root/"absent").exists())
            game = followcam.create(root/"first", root/"source")
            with self.assertRaisesRegex(ValueError, "already installed"):
                followcam.create(root/"again", game.root)
            self.assertFalse((root/"again").exists())
