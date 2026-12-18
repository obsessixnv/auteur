"""Numerical checks on pose layers, bind transfer, contacts and socket IK."""
import math
from pathlib import Path
import tempfile
import unittest

from authoring import combat, motionclips
from authoring.motionclips.test_clips import curve_source, evaluate, SIGNAL
from authoring.templates import generate


class Retarget(unittest.TestCase):
    def clip(self):
        with tempfile.TemporaryDirectory() as work:
            return motionclips.load(curve_source().save(Path(work)/"test.glb","glb"))

    def test_map_basis_lengths_offsets_and_layers(self):
        report = evaluate(self.clip(), """
const q = (a:number) => motionAxis(motionVec(0,0,1),a)
const target = {nodes:[
    {name:"Origin",source:"Base",parent:-1,offsetScale:1.5,position:motionVec(0,1),rotation:q(.4)},
    {name:"At",source:"Tool",parent:0,position:motionVec(.28,.39,-.06),rotation:q(-.4)},
    {name:"End",source:"Tip",parent:1,position:motionVec(0,-.37),rotation:q(0)},
    {name:"Charm",source:null,parent:2,position:motionVec(0,.15),rotation:q(.24)}
]}
const bind = clipBind(target)
const pose = clipRetarget(clipSample(clip,1),target,motionYaw(Math.PI/2))
const blend = clipBlend(bind,pose,.5,[0,1,0,0])
const world = clipPlace(blend,motionFrame(motionVec(1,2,3),motionYaw(Math.PI)))
const back = clipRelative(world.world[1],world.world[2])
const move = clipRetarget(clipSample(clip,1),{nodes:target.nodes.map((n,i) =>
    ({...n,offsetScale:i===1 ? .75 : 0}))},motionYaw(Math.PI/2))
console.log(JSON.stringify({bind,pose,blend,world,back,move}))
""")
        def position(obj):
            return list(obj["position"].values())
        def rotation(obj):
            return list(obj["rotation"].values())
        def same(a,b):
            self.assertLess(math.dist(a,b),1e-7)
        pose, bind, blend, placed = [report[k] for k in ("pose","bind","blend","world")]
        same(position(pose["world"][0]), [2,1,0])
        same(position(blend["world"][0]), [0,1,0])
        same(position(placed["world"][0]), [1,3,3])
        # +90 around the source Z axis now turns around target -X.
        same(rotation(pose["world"][1]), [-math.sqrt(.5),0,0,math.sqrt(.5)])
        same(rotation(blend["world"][1]), [-math.sin(math.pi/8),0,0,math.cos(math.pi/8)])
        for k in range(1,4):
            same(position(pose["local"][k]),position(bind["local"][k]))
        same(rotation(pose["local"][3]),rotation(bind["local"][3]))
        same(rotation(blend["local"][2]),rotation(bind["local"][2]))
        same(position(report["back"]),position(blend["local"][2]))
        same(rotation(report["back"]),rotation(blend["local"][2]))
        delta = [p-q for p,q in zip(position(report["move"]["world"][1]),position(bind["world"][1]))]
        same(delta,[0,.75*(1+2*.125*1.5*.75),0])

    def test_ik_and_socket_on_new_links(self):
        result = evaluate(self.clip(), """
const errors = [], off = motionFrame(motionVec(.033,.047,-.18),motionYaw(-.39))
const distances = []
for (const [upper,lower] of [[.28,.35],[.4,.4],[.65,.24]]) {
    const node = (name:string, parent:number, p:Vec3) =>
        ({name, parent, position:p, rotation:motionQuat()})
    const arm = {nodes:[node("Base",-1,motionVec(1,.7,-2)),
        node("Arm",0,motionVec(.19,.62,0)),
        node("Hinge",1,motionVec(0,-upper)),
        node("Wrist",2,motionVec(0,-lower)),
        {name:"Tool",parent:3,...off}]}
    const rest = clipPlace(clipBind(arm),motionFrame(motionVec(2,-.26,1),motionYaw(.74)))
    for (let i=0; i<96; ++i) {
        const d = motionUnit(i<2 ? motionVec(i*1e-6,1) :
                       motionVec(Math.cos(i*1.69),Math.sin(i*3.1),Math.sin(i*6.79)))
        const span = motionMix(Math.abs(upper-lower)+.01,upper+lower-.01,(i%31)/30)
        const r = i<2 ? upper+lower : i===2 ? 10 : span
        const reach = motionAlong(rest.world[1].position,d,r)
        const prop = clipSocket(motionFrame(reach,motionYaw(i)),off)
        const goal = clipMount(prop,off)
        const pose = clipReach(rest,"Wrist",goal,motionVec(1),0)
        const [base,a,b,c,tool] = pose.world
        const distance = (x,y) => motionLength(motionSub(x.position,y.position))
        errors.push(Math.abs(distance(a,b)-upper),Math.abs(distance(b,c)-lower))
        errors.push(motionLength(motionSpin(tool.rotation,prop.rotation)))
        if (i===2) distances.push(Math.abs(distance(a,c)-upper-lower))
        else errors.push(distance(tool,prop),distance(c,goal))
    }
}
console.log(JSON.stringify({worst:Math.max(...errors),limits:distances}))
""")
        self.assertLess(result["worst"],2e-8)
        self.assertLess(max(result["limits"]),1e-10)

    def test_invalid_requests_and_travel_contract(self):
        result = evaluate(self.clip(), """
const pose = clipBind(clip), invalid = []
for (const f of [
    () => clipSample(clip,NaN), () => clipAt(clip,1,1),
    () => clipIndex(clip,1.5), () => clipIndex(clip,"Missing"),
    () => clipTravel(clip,"Base",1,motionVec()),
    () => clipRetarget(pose,{nodes:[pose.nodes[1]]}),
    () => clipRetarget(pose,{nodes:[{...pose.nodes[0],source:"Bad"}]}),
    () => clipRetarget(pose,{nodes:[pose.nodes[0],pose.nodes[0]]}),
    () => clipRetarget(pose,{nodes:[{...pose.nodes[0],offsetScale:NaN}]}),
    () => clipBlend(pose,pose,NaN), () => clipBlend(pose,pose,.5,[1]),
    () => clipReach(pose,1,pose.world[0])
]) {
    try {f(); invalid.push(true)} catch {invalid.push(false)}
}
const timing = {kind:"strike",windup:2,active:1,recovery:1}
const distances = [0,-.085,.142,.433,.389]
const bad = [
    {advance:NaN},{advance:0,travel:distances},{travel:[1,0,0,0,0]},
    {travel:[0,0,0,0]},{travel:[0,0,0,0,0,0]}, {travel:[0,NaN,0,0,0]},
    {travel:[0,,0,0,0]}, {travel:[0,Infinity,0,0,0]}
]
const good = [{},{advance:.45},{travel:distances},{travel:[0,0,0,0,0]}]
const move = {...timing,travel:distances}
const shift = motionTravelDelta(move,1.5,3.5)
const clamps = [motionTravel(move,-100),motionTravel(move,7.3)]
console.log(JSON.stringify({invalid,bad:bad.map(v=>motionValidTravel({...timing,...v})),
    good:good.map(v=>motionValidTravel({...timing,...v})),shift,clamps}))
""")
        self.assertFalse(any(result["invalid"]))
        self.assertFalse(any(result["bad"]))
        self.assertTrue(all(result["good"]))
        self.assertAlmostEqual(result["shift"],.5*(.433+.389+.085-.142))
        self.assertEqual(result["clamps"],[0,.389])

    def test_shared_extension_in_both_orders(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            first = root/"start"
            first.mkdir()
            generate(first,"empty")
            wave = motionclips.create(root/"a",SIGNAL,"wave",animation="wave",source=first)
            one = combat.create(root/"ab",[20],source=wave)
            plain = combat.create(root/"b",[20],source=first)
            two = motionclips.create(root/"ba",SIGNAL,"wave",animation="wave",source=plain.root)
            self.assertEqual((one.root/"rules/clip_wave.ts").read_bytes(),
                             (two/"rules/clip_wave.ts").read_bytes())
            self.assertEqual(set(one.components),{"motion","combat","humanoid","motionclips"})
            for folder,reverse in ((root/"rules",True),(root/"later",False)):
                if reverse:
                    combat.rules(folder)
                motionclips.rules(folder,SIGNAL,"wave",animation="wave")
                if not reverse:
                    combat.rules(folder)
                self.assertEqual(len(list(folder.glob("*.ts"))),5)
