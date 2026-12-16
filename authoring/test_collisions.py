"""One real impact, a distant control, a disabled shape and a protected prop."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .cli import operate
from .project import ROOT, Project, inventory, read, save, write_json


SCENE = """world.gravity 0 0 0
1.view 48
1.position 0 4 8
1.target 0 0 0
2.body dynamic
2.shape box .5 .5 .5
2.velocity 5 0 0
2.position 0 0 0
3.body static
3.shape ball .2
3.position 0.6 .24 0
3.collision on # explicit
4.body static
4.shape box 1 1 1
4.position 5 1 0
5.body static
5.shape capsule .3 .4
5.position 0 0 0
5.collision off
6.body static
6.shape ball .2
6.position 3 0 0
world.complete
"""


class Collisions(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name)/"test level"
        subprocess.run([ROOT/"auteur","new",self.path,"--template","empty"],
                       check=True,capture_output=True,timeout=20)
        self.world = self.path/"scene.world"
        self.world.write_text(SCENE)
        self.world.with_suffix(".director").write_text("11.fixed 6.collision\n")
        path = self.path/"auteur.json"
        data = read(path)
        data["cases"]["smoke"].update(ticks=6,physics={"spin":1})
        write_json(path,data)

    def test_isolate_one_collision_and_keep_the_controls(self):
        initial = inventory(self.path)
        result = subprocess.run([ROOT/"auteur","collisions",self.path,"--case","smoke"],
                                check=True,capture_output=True,timeout=45)
        d = json.loads(result.stdout)
        self.assertEqual(inventory(self.path),initial)
        props = {o["id"]:o for o in operate(self.path,"scene")["objects"]}
        self.assertEqual(props["5"]["collision"],"off")
        self.assertEqual(props["3"]["collision"],"on")
        self.assertEqual(d["world"]["skipped"],dict(disabled=1,fixed=1))
        self.assertEqual(d["metric"],"spin")
        self.assertFalse(d["control"]["passed"])
        self.assertEqual(d["breach"]["tick"],3)
        hit,control = d["trials"]
        self.assertEqual(hit["disabled"]["body"],3)
        self.assertEqual(hit["first"],3)
        self.assertEqual(hit["divergence"],"at_breach")
        self.assertTrue(hit["restored_check"])
        self.assertTrue(hit["result"]["passed"])
        self.assertEqual(hit["at_breach"]["sample"]["value"],0)
        self.assertEqual(control["disabled"]["body"],4)
        self.assertIsNone(control["first"])
        self.assertEqual(control["divergence"],"none")
        self.assertEqual(control["changed_peaks"],{})
        self.assertEqual(control["different_states"],0)
        self.assertFalse(control["restored_check"])
        self.assertEqual(control["result"]["physics"],d["control"]["physics"])

    def test_colliders_keep_explicit_and_implicit_visibility(self):
        self.world.write_text(SCENE.replace("5.position 0 0 0\n","").replace("3.collision on","3.collision off"))
        out=self.path.parent/"shapes.html"
        subprocess.run([ROOT/"auteur","studio",self.path,out,"--view","colliders"],
                       check=True,capture_output=True,timeout=25)
        data=json.loads(out.read_text().split('id="data">',1)[1].split('</script>',1)[0])
        bodies={o["id"]:o for o in data["objects"]+data["preview"]["implicit"]}
        self.assertEqual([k for k in ("3","5") if bodies[k]["collision"]=="off"],["3","5"])
        self.assertTrue(data["preview"]["colliders_only"])
        self.assertNotIn("replay",data)

    def test_divergence_before_and_after(self):
        from .collisions import divergence
        self.assertEqual(divergence("abcd","abxy",3),
                         dict(first=2,different_states=2,divergence="before_breach"))
        self.assertEqual(divergence("abcd","abxd",1),
                         dict(first=2,different_states=1,divergence="after_breach"))
        with self.assertRaises(ValueError):
            divergence("ab","a",1)

    def test_mcp_baseline_and_limits(self):
        save(Project(self.path),"before")
        self.world.write_text(SCENE.replace("3.collision on","3.collision off"))
        self.assertEqual(operate(self.path,"collisions",case="smoke")["trials"],[])
        call = dict(jsonrpc="2.0",id=3,method="tools/call",params=dict(name="collisions",
                    arguments=dict(case="smoke",metric="spin",baseline="before",budget=1)))
        proc = subprocess.run([ROOT/"auteur","mcp",self.path],text=True,timeout=40,
                              input=json.dumps(call)+"\n",check=True,capture_output=True)
        result = json.loads(json.loads(proc.stdout)["result"]["content"][0]["text"])
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["trials"]),1)
        self.assertTrue(result["trials"][0]["restored_check"])
        for bad in (dict(metric="speed"),dict(budget=0),dict(budget=9)):
            with self.assertRaises(ValueError):
                operate(self.path,"collisions",case="smoke",**bad)
