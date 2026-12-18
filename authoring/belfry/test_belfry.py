"""Bounded geometry, pendulum, trigger and sound checks without a renderer."""
from array import array
import json
from math import hypot
from pathlib import Path
from struct import iter_unpack, unpack_from
import subprocess
import sys
import tempfile
import unittest
import wave

from . import build
from .dimensions import BORE, PIN, SECTION, clearance, contact, mechanism
from .foundry import burnish
from .toll import sound
from ..architecture.materials import _check_png


class Belfry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_hollow_section_and_two_sided_stop(self):
        stop, (r,y) = contact()
        self.assertAlmostEqual(clearance(stop)[0],0.,places=9)
        self.assertTrue(.42 < stop < .45 and .5 < r < .56 and -1.383 < y < -1.34)
        for i in range(50):
            self.assertGreater(clearance(i*stop/50)[0],0)
        self.assertLess(clearance(stop+.01)[0],0)
        self.assertLess(max(hypot(*p) for p in SECTION),1.83)
        m = mechanism()
        self.assertGreater(m["axle"]*m["hammer"]-m["coupling"]**2,0.)

    def check_relief(self, path, part):
        # The backs of the raised casting must stay outside the inner
        # section. Test projected triangles against each linear segment of
        # the bore, including points where an edge crosses a ring height.
        data = path.with_suffix(".bin").read_bytes()
        stop = part["vertices"]*32
        vertices = list(iter_unpack("<8f",data[:stop]))
        ids = unpack_from(f"<{part['triangles']*3}I",data,stop)
        for group in part["ranges"]:
            # The hinge and the last burnished reed sit inside by design.
            if group["source"].startswith(("shell/clevis_", "shell/bush_", "shell/staple",
                                           "shell/lip_3", "shell/mould")):
                continue
            for i in range(group["first"], group["first"]+group["count"]):
                tri = [vertices[j][:3] for j in ids[i*3:i*3+3]]
                x = sum(p[0] for p in tri)
                z = sum(p[2] for p in tri)
                axis = hypot(x,z)
                low,high = min(p[1] for p in tri),max(p[1] for p in tri)
                if low > BORE[0][1] or high < BORE[-1][1]:
                    continue
                radii = [((a*x+c*z)/axis,b) for a,b,c in tri]
                for (u,y),(v,h) in zip(BORE,BORE[1:]):
                    if y <= h or high < h or low > y:
                        continue
                    points = [(a,b) for a,b in radii if h <= b <= y]
                    for (a,b),(c,d) in zip(radii,radii[1:]+radii[:1]):
                        for level in (h,y):
                            if min(b,d) < level < max(b,d):
                                points.append((a+(c-a)*(level-b)/(d-b),level))
                    margin = min(a-u-(v-u)*(b-y)/(h-y) for a,b in points)
                    self.assertGreater(margin,.001,group["source"])

    def test_bake_with_offset_and_distinct_mounts(self):
        report = build(self.root/"unit",anchor=(2,6,-3),base=12000,resolution=32)
        lines = (self.root/"unit"/"belfry.fragment").read_text().splitlines()
        self.assertIn("12000.position 2 6 -3",lines)
        self.assertIn("12000.collision off",lines)
        self.assertEqual(sum(".body " in line for line in lines),1)
        self.assertEqual(sum(".mount " in line for line in lines),len(report["models"])-1)
        self.assertEqual(report["mechanism"]["anchor"],12000)
        self.assertTrue(20_000 < report["triangles"] <= 100_000)
        for part in report["models"]:
            path = self.root/"unit"/part["model"]
            self.assertTrue(path.is_file())
            self.assertTrue(12000 <= part["id"] < 13000)
            self.assertGreater(part["relative_density"][0],0)
            if part["assembly"] == "shell":
                self.check_relief(path,part)
            if part["assembly"] == "clapper":
                _, (low, _), z = part["bounds"]
                self.assertLess(PIN+hypot(low,max(map(abs,z))),1.91)
        with self.assertRaises(ValueError):
            build(self.root/"unit")
        with self.assertRaises(ValueError):
            build(self.root/"unsafe",base=2**32-20)
        with self.assertRaises(ValueError):
            build(self.root/"unsafe",resolution=33)

    def test_burnished_maps_are_stable_and_seeded(self):
        def maps(seed):
            spec = burnish(self.root,seed,64)
            result = {}
            for channel, file in spec["maps"].items():
                raster = (self.root/file).read_bytes()
                _check_png(raster,64,channel)
                result[channel] = raster
            return result
        data = maps(118)
        self.assertEqual(data, maps(118))
        self.assertNotEqual(data["normal"], maps(119)["normal"])

    def test_toll_has_attack_and_a_decaying_tail(self):
        sound(self.root/"toll.wav",65)
        with wave.open(str(self.root/"toll.wav"),"rb") as stream:
            self.assertEqual((stream.getnchannels(),stream.getsampwidth()),(1,2))
            rate = stream.getframerate()
            samples = array("h", stream.readframes(stream.getnframes()))
        if sys.byteorder != "little":
            samples.byteswap()
        self.assertEqual(samples[0],0)
        self.assertTrue(6*rate < len(samples) < 8*rate)
        peak = max(map(abs,samples))
        self.assertTrue(22000 <= peak < 29000)
        self.assertGreater(max(map(abs,samples[:rate//50])),peak*.72)
        self.assertLess(max(map(abs,samples[-rate:])),peak*.053)

    def test_held_pull_equal_to_one_impulse_and_repeated_pulls_are_bounded(self):
        # The checked-in TypeScript solver is the only stepping implementation.
        script = "const belfryStock = "+json.dumps(dict(mechanism(),anchor=99))+"\n"
        script += Path(__file__).with_name("ringing.ts").read_text()
        script += """
function exercise(mode) {
    const values = {}, hits = [], sounds = []
    const w = {
        value:k=>values[k] ?? 0, set:(k,x)=>values[k]=x,
        body:()=>({position:{x:1,y:5,z:9}}),
        soundAt:(_name,point,volume)=>sounds.push({point,volume})
    }
    const angles = []
    for (let t=0;t<2700;t++) {
        values.belfry_toll = Number(mode==="hold" || mode!=="idle" && t===0 ||
                                  mode==="train" && t<720 && t%30===0)
        const {strike,angle} = belfryStep(w,undefined,true)
        const b = w.value("belfry_hammer")
        if (!(Math.abs(angle)<=.54 && Math.abs(angle-b)<=belfryStock.stop+1e-8))
            throw Error("unbounded angle")
        if (strike) hits.push(t)
        angles.push(angle)
    }
    if (angles[angles.length-1] !== 0 || sounds.length !== hits.length)
        throw Error("did not settle")
    return {hits,angles,sounds}
}
const hold=exercise("hold"), pulse=exercise("pulse"), train=exercise("train")
if (JSON.stringify(hold)!==JSON.stringify(pulse) || exercise("idle").angles.some(x=>x))
    throw Error("held control retriggered or idle bell moved")
console.log(JSON.stringify({hold:hold.hits, sounding:train.sounds}))
"""
        proc = subprocess.run(["node","--input-type=commonjs-typescript","-"],input=script,
                              text=True, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode,0,proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(len(result["hold"]),1)
        self.assertTrue(18 < result["hold"][0] < 31)
        self.assertGreater(len(result["sounding"]),2)
        for item in result["sounding"]:
            self.assertTrue(0 < item["volume"] <= 1)
            self.assertAlmostEqual(item["point"]["x"],1.)
