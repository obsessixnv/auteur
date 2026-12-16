"""An agent can drive by selected state. That evidence stays distinct from a visual test."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .player import Player, import_playtest
from .project import ROOT, Project, create, digest, inventory, read, write_json


class Telemetry(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.game = self.root/"new vehicle"
        self.out = self.root/"record"
        create(self.game,"empty")
        (self.game/"game.levels").write_text(
            "levels 1\nlevel scene scene.world\nexit scene again scene\nlevels.complete\n")
        (self.game/"play.keys").write_text("w forward\nr reset\n")
        world = self.game/"scene.world"
        world.write_text("world.gravity 0 0 0\nvalue.again 0\nvalue.counter 0\nvalue.private 12345\n"
                         "2.body dynamic\n2.shape ball .2\n2.position 0 0 0\n"+world.read_text())
        (self.game/"rules/main.ts").write_text("""
            rule("test", w => {
                if(w.player(1).held("forward")) {
                    w.body(2)!.push(.25,0,0);
                    w.set("counter",w.value("counter")+1);
                }
                if(w.player(1).pressed("reset")) w.set("again",1);
            });
        """)

    def test_text_tools_without_a_graphics_adapter_and_reimport(self):
        before = inventory(self.game)
        def call(name, **args):
            return dict(jsonrpc="2.0",method="tools/call",id=1,params=dict(name=name,arguments=args))
        commands = [dict(jsonrpc="2.0",method="tools/list",id=0),call("observe"),
                    call("hold",ticks=10,keys=["w"]),call("hold",ticks=8,keys=["r"]),
                    call("wait",ticks=2),call("finish")]
        proc = subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--keyboard",
                               "--pause-at-exit","--watch","counter,body:2,absent","--ticks","24"],
                              input="".join(json.dumps(c)+"\n" for c in commands), text=True, capture_output=True,
                              env=dict(os.environ,DISPLAY="",WAYLAND_DISPLAY="",VK_ICD_FILENAMES=""),
                              check=True,timeout=60)
        results = [json.loads(line)["result"] for line in proc.stdout.splitlines()]
        self.assertIn("Instrumented",results[0]["tools"][0]["description"])
        self.assertNotIn("private",proc.stdout)
        samples = []
        for reply in results[1:-1]:
            self.assertFalse(reply.get("isError"),reply)
            self.assertEqual([b["type"] for b in reply["content"]], ["text"])
            samples.append(json.loads(reply["content"][0]["text"]))
        self.assertEqual([r["picture"] for r in samples],[0,10,11,13])
        self.assertEqual([r["local"] for r in samples],[0,10,0,2])
        self.assertEqual(samples[2]["advanced"],1)
        self.assertEqual(set(samples[1]["readings"]),{"counter","body:2","absent"})
        self.assertEqual(samples[1]["readings"]["counter"],10)
        self.assertIsNone(samples[1]["readings"]["absent"])
        self.assertGreater(samples[1]["readings"]["body:2"]["position"][0],.2)
        self.assertEqual(samples[2]["readings"]["body:2"]["position"],[0,0,0])
        self.assertFalse(results[-1].get("isError"),results[-1])
        self.assertEqual(list(self.out.glob("*.png")),[])
        self.assertEqual(len((self.out/"samples.tsv").read_text().splitlines()),5)
        self.assertIn("Instrumented run",(self.out/"index.html").read_text())
        metadata = read(self.out/"report.json")
        dest = self.root/"export"
        report = import_playtest(Project(self.game),self.out,dest,"counter","unfinished",after=2)
        self.assertEqual(report["instrumented"],metadata["instrumented"])
        self.assertNotIn("observations",Project(dest).cases["counter"])
        self.assertEqual(inventory(self.game),before)
        # A modified reading paired with the right gameplay hash still fails.
        metadata["actions"][1]["sample"]["readings"]["counter"] = 20
        path = self.out/"samples.tsv"
        path.write_text(path.read_text().replace("counter=10","counter=20"))
        metadata["instrumented"]["sha256"] = digest(path)
        write_json(self.out/"report.json",metadata)
        with self.assertRaisesRegex(ValueError,"differs from replay at picture 10"):
            import_playtest(Project(self.game),self.out,self.root/"changed","again","unfinished")
        self.assertFalse((self.root/"changed").exists())

    def test_handoff_audio_and_long_control_sequence(self):
        (self.game/"takes/smoke.log").write_text("0 1 +forward\n")
        player = Player(self.game,self.out,220,keyboard=True,case="smoke",at=7,
                        audio=True,watch="counter")
        self.addCleanup(player.close)
        with self.assertRaisesRegex(ValueError,"observe"):
            player.call("wait",dict(ticks=1))
        first = player.call("observe",{})
        self.assertEqual(json.loads(first[0]["text"])["readings"]["counter"],7)
        for i in range(125):
            reply = player.call("hold",dict(keys=["w"],ticks=1))
            self.assertEqual([r["type"] for r in reply],["text","audio"])
            self.assertEqual(json.loads(reply[0]["text"])["readings"]["counter"],8+i)
        player.call("finish",{})
        report = read(self.out/"report.json")
        self.assertTrue(report["audio"])
        self.assertEqual(report["states"],133)
        self.assertEqual(len(report["actions"]),126)
        exported = import_playtest(Project(self.game),self.out,self.root/"again","long","unfinished")
        self.assertTrue(exported["passed"])

    def test_malformed_selection_and_missing_reading_fail_closed(self):
        for bad in ("","body:-1","a,,b","x,x","x y",",".join(f"x{i}" for i in range(25))):
            with self.assertRaisesRegex(ValueError,"distinct"):
                Player(self.game,self.out,10,watch=bad)
        driver = Player(self.game,self.out,10,watch="counter")
        self.addCleanup(driver.close)
        driver.call("observe",{})
        driver.call("wait",dict(ticks=3))
        driver.actions[1]["sample"]["readings"]["counter"] = 1
        with self.assertRaisesRegex(ValueError,"could not be verified"):
            driver.call("finish",{})
        self.assertFalse(self.out.exists())
