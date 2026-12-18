"""Portable clip reader and native samples, including the original motor rig."""
from base64 import b64encode
from copy import deepcopy
import csv
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from authoring import motionclips
from authoring.motionclips import gltf
from authoring.motionclips.bake import bake
from authoring.project import Project, ROOT, inventory
from authoring.templates import generate
from scenes.body.signal.build import gestures


SIGNAL = ROOT/"scenes/body/signal/mara.gltf"


class Performance:
    """Small valid files with edits confined to the malformed-input tests."""

    def __init__(self, nodes):
        self.binary = bytearray()
        self.doc = dict(asset=dict(version="2.0"), nodes=nodes,
                        animations=[], accessors=[], bufferViews=[])

    def action(self, name):
        action = dict(name=name,samplers=[],channels=[])
        self.doc["animations"].append(action)
        return action

    def floats(self, rows, kind):
        count = len(rows)
        data = [v for row in rows for v in row]
        binary = struct.pack("<"+"f"*len(data), *data)
        view = dict(buffer=0,byteOffset=len(self.binary),byteLength=len(binary))
        self.binary.extend(binary)
        views = self.doc["bufferViews"]
        acc = dict(bufferView=len(views),type=kind,count=count,componentType=5126)
        if kind == "SCALAR":
            acc.update(min=[min(data)],max=[max(data)])
        views.append(view)
        self.doc["accessors"].append(acc)
        return len(self.doc["accessors"])-1

    def channel(self, action, node, path, times, values, curve="LINEAR"):
        i = len(action["samplers"])
        action["samplers"].append(dict(
            input=self.floats([(t,) for t in times],"SCALAR"),
            output=self.floats(values,"VEC4" if path=="rotation" else "VEC3"),
            interpolation=curve))
        action["channels"].append(dict(sampler=i,target=dict(node=node,path=path)))

    def save(self, file, kind="inline"):
        doc = deepcopy(self.doc)
        item = dict(byteLength=len(self.binary))
        doc["buffers"] = [item]
        if kind == "glb":
            data = json.dumps(doc).encode()
            data += b" "*(-len(data)%4)
            buf = self.binary+b"\0"*(-len(self.binary)%4)
            file.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(data)+len(buf)) +
                struct.pack("<I4s",len(data),b"JSON")+data+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
        else:
            if kind == "inline":
                item["uri"] = "data:application/octet-stream;base64,"+b64encode(self.binary).decode()
            else:
                item["uri"] = "channel%20data.bin"
                (file.parent/"channel data.bin").write_bytes(self.binary)
            file.write_text(json.dumps(doc))
        return file


def curve_source():
    # Deliberately put the child before the root. The static scale applies
    # to local child offsets and their derivatives, once.
    file = Performance([dict(name="Tool",translation=[0,1,0],children=[2]),
                        dict(name="Base",children=[0],scale=[2,2,2]),
                        dict(name="Tip",translation=[0,0,-.7])])
    action = file.action("Forward")
    file.channel(action,1,"translation",[0,.5,2],[[0,0,0],[0,0,-1],[0,0,-2]])
    file.channel(action,0,"translation",[.25,1.75],[
        [0,0,0],[0,1,0],[0,.5,0],[0,-.25,0],[0,2,0],[0,0,0]],"CUBICSPLINE")
    file.channel(action,0,"rotation",[0,2],[[0,0,0,1],[0,0,-1,0]])
    file.channel(action,2,"translation",[0,.5,1.25],[
        [0,0,-.7],[0,0,-.21],[0,0,-.4]],"STEP")
    file.channel(action,2,"rotation",[0,2],[
        [0,0,0,0],[0,0,0,1],[.3,0,0,0],[-.1,0,0,0],[1,0,0,0],[0,0,0,0]],"CUBICSPLINE")
    file.channel(action,1,"scale",[0,2],[[2,2,2],[2,2,2]])
    return file


def evaluate(clip, script):
    source = "\n".join(helper.read_text() for helper in (motionclips.MOTION,motionclips.CLIPS))
    source += "\nconst clip = "+motionclips.literal(clip)+"\n"+script
    result = subprocess.run(["node","--input-type=commonjs-typescript","-"],input=source,
                            text=True,capture_output=True,timeout=20)
    if result.returncode:
        raise AssertionError(result.stderr[:1700])
    return json.loads(result.stdout)


class Import(unittest.TestCase):
    def test_padding_curves_offsets_and_travel(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            action = curve_source()
            raw = gltf.load(action.save(p/"hand.gltf"))
            other = gltf.load(action.save(p/"binary.glb","glb"))
            external = gltf.load(action.save(p/"external.gltf","external"))
            self.assertEqual(raw,other)
            self.assertEqual(raw,external)
            scaled = gltf.load(p/"external.gltf",scale=.5)
            distances = motionclips.travel(scaled,"Base",4)
            self.assertLess(math.dist(distances,[0,.5,2/3,5/6,1]),1e-12)
        self.assertEqual([x["name"] for x in raw["nodes"]],["Base","Tool","Tip"])
        result = evaluate(raw,"""
        const frames = [-1,0,.25,.49999,.5,1,1.25,1.75,2,3].map(t=>clipSample(clip,t))
        console.log(JSON.stringify(frames))
        """)
        self.assertEqual(result[0],result[1])
        self.assertEqual(result[-2],result[-1])
        self.assertAlmostEqual(result[3]["local"][2]["position"]["z"],-1.4,places=6)
        self.assertAlmostEqual(result[4]["local"][2]["position"]["z"],-.42,places=6)
        self.assertAlmostEqual(result[6]["local"][2]["position"]["z"],-.8,places=6)
        self.assertEqual(result[1]["local"][1]["position"]["y"],2)
        self.assertEqual(result[-1]["local"][1]["position"]["y"],4)
        middle = result[5]
        self.assertAlmostEqual(middle["world"][1]["position"]["y"],3+2*.125*1.5*.75)
        # Exact half-turn uses +Z even when the last quaternion has -Z.
        self.assertAlmostEqual(middle["local"][1]["rotation"]["z"],math.sqrt(.5))
        q = middle["local"][2]["rotation"]
        self.assertAlmostEqual(q["x"],.6/math.hypot(.6,.5))
        self.assertAlmostEqual(q["w"],.5/math.hypot(.6,.5))

    def test_editable_linear_copy(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            source = curve_source().save(folder/"hand.glb","glb")
            original = gltf.load(source)
            old = source.read_bytes()
            path = bake(source,folder/"edit.gltf",ticks=90)
            self.assertEqual(source.read_bytes(),old)
            second = gltf.load(path)
            self.assertEqual(second["duration"],1.5)
            self.assertEqual(second["name"],original["name"])
            for node in second["nodes"]:
                for key in ("translation","orientation"):
                    if key in node:
                        self.assertEqual(node[key]["curve"],"LINEAR")
                        self.assertEqual(len(node[key]["times"]),91)
            comparisons = evaluate(original,"const baked = "+motionclips.literal(second)+"""
const positions = [], rotations = []
for(let t=0;t<=90;++t) {
    const a=clipAt(clip,t,91), b=clipAt(baked,t,91)
    for (let i=0;i<a.world.length;++i) {
        const u=a.world[i],v=b.world[i]
        positions.push(motionLength(motionSub(u.position,v.position)))
        rotations.push(motionLength(motionSpin(u.rotation,v.rotation)))
    }
}
console.log(JSON.stringify([Math.max(...positions),Math.max(...rotations)]))
""")
            self.assertLess(max(comparisons),.00001)
            with self.assertRaisesRegex(ValueError,"new"):
                bake(source,path,ticks=90)
            untouched = folder/"absent.gltf"
            for ticks in (0,-1,1.5,False,36001,50_000):
                with self.assertRaises(ValueError):
                    bake(source,untouched,ticks=ticks)
                self.assertFalse(untouched.exists())
            # The source supplies only rotations for the physical motor.
            legacy = gltf.load(bake(SIGNAL,folder/"legacy.gltf",ticks=159,animation="wave"))
            self.assertEqual(legacy["name"],"wave")
            self.assertFalse(any("translation" in node for node in legacy["nodes"]))

    def test_malformed_tracks(self):
        valid = curve_source()
        d = valid.doc
        channels = d["animations"][0]["channels"]
        samplers = d["animations"][0]["samplers"]
        probes = [
            (d["asset"],"version","2.1"),
            (d["nodes"][0],"children",[1]),
            (d["nodes"][0],"children",[2,2]),
            (d["nodes"][0],"children",[-1]),
            (d["nodes"][0],"name","Base"),
            (d["nodes"][0],"translation",[0,1]),
            (d["nodes"][0],"matrix",[0]*16),
            (d["nodes"][1],"scale",[2,1,2]),
            (d["nodes"][1],"scale",[-2,-2,-2]),
            (d["nodes"][1],"rotation",[0]*4),
            (d["accessors"][0],"count",0),
            (d["accessors"][0],"min",[-1]),
            (d["accessors"][0],"max",[1e50]),
            (d["nodes"][0],"translation",[10**500,0,0]),
            (d["accessors"][1],"type","VEC4"),
            (d["accessors"][1],"componentType",5123),
            (d["accessors"][1],"count",2),
            (d["accessors"][1],"byteOffset",1),
            (d["accessors"][1],"normalized",True),
            (d["accessors"][1],"sparse",{}),
            (d["bufferViews"][1],"byteLength",8),
            (d["bufferViews"][1],"byteOffset",1024),
            (d["bufferViews"][1],"buffer",-1),
            (d["bufferViews"][1],"byteStride",4),
            (d["bufferViews"][1],"byteStride",256),
            (channels[0],"target",channels[1]["target"]),
            (channels[0],"sampler",True),
            (channels[0]["target"],"node",6),
            (channels[0]["target"],"path","weights"),
            (samplers[0],"interpolation","HERMITE"),
            (samplers[1],"output",127),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.gltf"
            for obj,key,value in probes:
                with self.subTest(key=key,value=value):
                    before = obj.copy()
                    obj[key] = value
                    with self.assertRaises(ValueError):
                        gltf.load(valid.save(path))
                    obj.clear()
                    obj.update(before)
            def edit(data, i, j, *values):
                start = data.doc["bufferViews"][i]["byteOffset"]+4*j
                struct.pack_into("<"+"f"*len(values),data.binary,start,*values)
            for i,j,values in ((0,1,[0]), (1,0,[math.nan]), (5,0,[.4]),
                               (9,16,[0,0,0,-1]), (11,3,[4,4,4])):
                with self.subTest(buffer=i,offset=j):
                    wrong = deepcopy(valid)
                    edit(wrong,i,j,*values)
                    if i==9:
                        # Both tangents zero, opposite quaternion values.
                        edit(wrong,9,8,*([0]*8))
                    with self.assertRaises(ValueError):
                        gltf.load(wrong.save(path))

    def test_io_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            source = curve_source()
            base = source.save(p/"test.gltf")
            content = json.loads(base.read_text())
            for uri in ("../other.bin","%2e%2e/out.bin","https://invalid.invalid/clip",
                        "file:///wrong","data:text/plain;base64,QQ=="):
                with self.subTest(uri=uri):
                    content["buffers"][0]["uri"] = uri
                    base.write_text(json.dumps(content))
                    with self.assertRaises(ValueError):
                        gltf.load(base)
            binary = source.save(p/"test.glb","glb")
            raw = binary.read_bytes()
            for data in (raw[:11],raw[:-1],raw[:16]+b"RUST"+raw[20:]):
                binary.write_bytes(data)
                with self.assertRaises(ValueError):
                    gltf.load(binary)
            with self.assertRaisesRegex(ValueError,"identifier"):
                motionclips.create(p/"missing",SIGNAL,"malformed name",animation="wave")
            self.assertFalse((p/"missing").exists())

    def test_native_signal_with_a_project_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            start = p/"empty"
            start.mkdir()
            generate(start,"empty")
            before = inventory(start)
            with self.assertRaisesRegex(ValueError,"Choose one"):
                gltf.load(SIGNAL)
            with self.assertRaisesRegex(ValueError,"Missing animation"):
                motionclips.data(SIGNAL,"reach",animation="missing")
            root = motionclips.create(p/"wave",SIGNAL,"wave",animation="wave",source=start)
            self.assertEqual(inventory(start),before)
            game = Project(root)
            self.assertEqual(list(game.components), ["motion","motionclips"])
            world = game.worlds[game.first]
            world.write_text("10.body static\n10.shape ball .04\n10.collision off\n"
                             "10.position 0 0 0\n"+world.read_text())
            (game.root/"rules"/"main.ts").write_text("""
rule("sample", w => {
    const pose = clipAt(clip_wave,w.tick,160)
    const hand = pose.world[clipIndex(pose,"RightHand")]
    const p = hand.position, q = hand.rotation
    const body = w.body(10)!
    body.place(p.x,p.y,p.z)
    body.turn(q.x,q.y,q.z,q.w)
})
""")
            for name in ("first","again"):
                args = ["--ticks","160","--hashes",p/name,"--trace",p/(name+".tsv"),
                        "--watch","body:10"]
                game.run("run",args,timeout=30,capture_output=True)
            self.assertEqual((p/"first").read_bytes(),(p/"again").read_bytes())
            with (p/"first.tsv").open() as stream:
                frames = list(csv.DictReader(stream,delimiter="\t"))
            self.assertEqual(len(frames),161)
            for t,_,arm,forearm in gestures()["wave"][1]:
                fields = frames[t+1]["poses"].split()
                x,y,z = map(float,fields[1:4])
                expected_y = 1.424-.32*math.cos(arm)-.34*math.cos(arm+forearm)
                expected_z = -.32*math.sin(arm)-.34*math.sin(arm+forearm)
                self.assertLess(math.dist((x,y,z),(.327,expected_y,expected_z)),.000002)
            with self.assertRaisesRegex(ValueError,"already present"):
                motionclips.create(p/"copy",SIGNAL,"wave",animation="wave",source=root)
            self.assertFalse((p/"copy").exists())
