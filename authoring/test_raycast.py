"""Verify the same rule-space measurement from an agent and the command line."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .cli import operate
from .project import ROOT, Project, create, digest, inventory, read, save, write_json


WORLD = """world.gravity 0 0 0
1.view 48
1.position 0 6 0
1.target 0 0 0
2.body dynamic
2.shape ball .25
2.position 0 3 0
2.rotation .5 .5 .5 .5
2.velocity 6 0 0
4.body static
4.shape ball .5
4.position 0 5 0
4.collision off
7.body static
7.shape box 8 1 4
7.position 0 -.5 0
world.complete
"""


class Raycast(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.game = Path(work.name)/"test road"
        create(self.game, "empty")
        self.world = self.game/"scene.world"
        self.world.write_text(WORLD)
        data = read(self.game/"auteur.json")
        data["cases"]["smoke"]["ticks"] = 6
        write_json(self.game/"auteur.json", data)

    def test_camera_and_rotated_mount_on_a_saved_take(self):
        before = inventory(self.game)
        args = ["--case","smoke","--at","0","--origin","camera","--target","look"]
        proc = subprocess.run([ROOT/"auteur","raycast",self.game,*args],
                              check=True,capture_output=True,timeout=35)
        d = json.loads(proc.stdout)
        self.assertEqual(d["hit"]["id"],2)
        self.assertEqual(d["hit"]["distance"],2.75)
        self.assertEqual(d["hit"]["normal"],[0,1,0])
        self.assertEqual(d["hit"]["authored"]["lines"]["shape"],6)
        save(Project(self.game), "before")
        self.world.write_text(WORLD.replace("4.collision off","4.collision on"))
        args = dict(case="smoke",at=6,origin="body:2@1,0,0",target="body:2@-4,0,0",
                    ignore="2,4",baseline="before")
        call = dict(id=1,jsonrpc="2.0",method="tools/call",params=dict(name="raycast",arguments=args))
        proc = subprocess.run([ROOT/"auteur","mcp",self.game],text=True,timeout=35,
                              input=json.dumps(call)+"\n",check=True,capture_output=True)
        scan = json.loads(json.loads(proc.stdout)["result"]["content"][0]["text"])
        self.assertEqual((scan["stage"],scan["local"],scan["ignore"]),("scene",6,[2,4]))
        self.assertEqual(scan["stamp"]["source"],d["stamp"]["source"])
        self.assertAlmostEqual(scan["origin"][0],.6,places=5)
        self.assertAlmostEqual(scan["origin"][1],4,places=5)
        self.assertEqual(scan["hit"]["id"],7)
        self.assertAlmostEqual(scan["hit"]["distance"],4,places=5)
        self.assertEqual(scan["hit"]["dimensions"],[8,1,4])
        self.assertEqual(scan["hit"]["authored"]["file"],"scene.world")
        current = operate(self.game,"raycast",case="smoke",at=0,origin="camera",target="look")
        self.assertEqual(current["hit"]["id"],4)
        self.world.write_text(WORLD)
        self.assertEqual(inventory(self.game),before)

    def test_miss_and_refuse_changed_evidence_even_with_a_matching_table_digest(self):
        data = read(self.game/"auteur.json")
        data["cases"]["smoke"]["stage"] = "scene"
        write_json(self.game/"auteur.json", data)
        (self.game/"scene.levels").write_bytes((self.game/"game.levels").read_bytes())
        args = dict(case="smoke",at=1,origin="camera",target="look",ignore="2,7")
        d = operate(self.game, "raycast", **args)
        self.assertIsNone(d["hit"])
        folder = self.game/".auteur"/"observations"
        table, meta = folder/"smoke.tsv", folder/"smoke.json"
        table.write_text(table.read_text().replace(d["hash"], "0000000000000000"))
        write_json(meta, dict(read(meta),sha256=digest(table)))
        with self.assertRaisesRegex(ValueError, "differs from the recorded picture"):
            operate(self.game, "raycast", **args)
        with self.assertRaisesRegex(ValueError, "exceeds the recording"):
            operate(self.game, "raycast", **dict(args,at=7))

    def test_rule_created_body_and_moving_camera(self):
        (self.game/"rules"/"main.ts").write_text("""
            rule("reveal", w => {
                if (w.tick === 0) {
                    w.view(1)!.look({x:2,y:4,z:0},{x:2,y:0,z:0});
                    w.add({id:9, moves:true, position:{x:2,y:1,z:0},
                           shape:{kind:"capsule",radius:.25,length:1}});
                }
                if (w.tick === 1) w.remove(9);
            });
        """)
        args = dict(case="smoke",origin="camera",target="look")
        added = operate(self.game,"raycast",at=1,**args)
        self.assertEqual(added["origin"],[2,4,0])
        self.assertEqual(added["target"],[2,0,0])
        self.assertEqual(added["hit"],dict(id=9,distance=2.25,point=[2,1.75,0],normal=[0,1,0],
                         shape="capsule",kind="dynamic",dimensions=[.25,1],authored=None))
        removed = operate(self.game,"raycast",at=2,**args)
        self.assertEqual(removed["hit"]["id"],7)
