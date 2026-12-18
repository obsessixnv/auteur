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

    def test_relative_mouse_drives_the_game_with_keys_and_survives_an_early_exit(self):
        (self.game/"play.keys").write_text(
            "w forward\nr reset\nmouse_dx pan=-1\nmouse_dy tilt\nmouse_middle focus\n"
            "mouse_left fast\nmouse_right heavy\n")
        scene=self.game/"scene.world"
        scene.write_text("value.yaw 0\nvalue.tilt 0\nvalue.score 0\n"+scene.read_text())
        with (self.game/"rules/main.ts").open("a") as script:
            script.write("""
            rule("turn",w=>{
                const p=w.player(1);
                w.set("yaw",w.value("yaw")+p.value("pan"));
                w.set("tilt",w.value("tilt")+p.value("tilt"));
                if(p.held("forward") && p.held("fast") && p.held("heavy") && p.held("focus"))
                    w.set("score",w.value("score")+1);
            });
            """)
        def move(**changes):
            return dict(method="tools/call",id=2,params=dict(name="mouse",arguments=dict(
                dict(dx=17,dy=-3,ticks=7,keys=["w"],buttons=["left","right","middle"]),**changes)))
        def act(name,**args):
            return dict(method="tools/call",id=1,params=dict(name=name,arguments=args))
        invalid=[move(dx=True),move(dy=2**31),move(dx=-(2**31)),move(keys=["mouse_dx"]),
                 move(buttons=["left","left"]),move(keys=["w","w"]),move(keys=["escape"]),
                 move(buttons=["fire"]),move(buttons="right"),move(ticks=0)]
        steps=[dict(method="tools/list",id=0),act("observe"),*invalid,move(),
               move(dx=-10,dy=2,ticks=3,keys=[],buttons=[]),act("wait",ticks=2),
               move(dx=47,dy=-19,ticks=8,keys=["r"],buttons=[]),act("finish")]
        proc=subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--mouse",
                             "--watch","yaw,tilt,score,counter","--ticks","24","--pause-at-exit"],
                            input="".join(json.dumps(dict(s,jsonrpc="2.0"))+"\n" for s in steps),
                            text=True,capture_output=True,timeout=60)
        self.assertEqual(proc.returncode,0,proc.stderr)
        results=[json.loads(line)["result"] for line in proc.stdout.splitlines()]
        self.assertEqual(len(results),len(steps))
        schema=next(c["inputSchema"] for c in results[0]["tools"] if c["name"]=="mouse")
        self.assertEqual(schema["properties"]["keys"]["minItems"],0)
        self.assertNotIn("fast",json.dumps(schema))
        self.assertTrue(all(r.get("isError") for r in results[2:-5]))
        for r in results[-5:]:
            self.assertFalse(r.get("isError"),r)
        a,b,c,d=[json.loads(r["content"][0]["text"]) for r in results[-5:-1]]
        self.assertEqual(a["readings"],dict(yaw=-17,tilt=-3,score=7,counter=7))
        self.assertEqual(b["readings"],dict(yaw=-7,tilt=-1,score=7,counter=7))
        self.assertEqual(c["readings"],b["readings"])
        self.assertEqual(d["advanced"],1)
        self.assertEqual(d["local"],0)
        # A level exit takes the first eighth of the motion, without
        # applying the remaining displacement on the last tick.
        self.assertIn("12 1 +pan=-5 +reset +tilt=-2",(self.out/"take.log").read_text())
        self.assertIn("17, -3",(self.out/"index.html").read_text())
        self.assertIn("5, -2",(self.out/"index.html").read_text())
        self.assertIn("Mouse moved 5, -2 counts",d["notice"])
        last=read(self.out/"report.json")["actions"][-1]
        self.assertEqual((last["requested"],last["travel"],last["dy"]),(8,[5,-2],-19))
        import_playtest(Project(self.game),self.out,self.root/"export","look","unfinished")

    def test_pad_survives_invalid_moves_and_level_change(self):
        (self.game/"play.keys").write_text(
            "pad_axis_y forward\npad_view_x turn=-1\npad_l2 private_charge\npad_south reset\n")
        move=dict(lx=0,ly=-801,rx=412,ry=0,l2=413,r2=0,buttons=["pad_l1"],ticks=5)
        def act(name,args):
            return dict(method="tools/call",id=1,params=dict(name=name,arguments=args))
        invalid=[dict(lx=False),dict(rx=1001),dict(r2=-1),dict(ly=-1001),dict(buttons=["space"]),
                 dict(buttons=["pad_r2"]),dict(buttons=["pad_north"]*2),
                 dict(buttons=["pad_left","pad_right"]),dict(buttons=["pad_down","pad_up"])]
        steps=[dict(method="tools/list",id=0),act("observe",{}),
               *(act("pad",dict(move,**change)) for change in invalid),
               act("pad",move),act("wait",dict(ticks=2)),
               act("pad",dict(move,buttons=["pad_south"])),act("finish",{})]
        proc=subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--pad",
                             "--watch","counter","--ticks","24","--pause-at-exit"],
                            input="".join(json.dumps(dict(s,jsonrpc="2.0"))+"\n" for s in steps),
                            text=True,capture_output=True,timeout=60)
        self.assertEqual(proc.returncode,0,proc.stderr)
        results=[json.loads(line)["result"] for line in proc.stdout.splitlines()]
        self.assertEqual(len(results),len(steps))
        tools=results[0]["tools"]
        self.assertEqual([s["name"] for s in tools],["observe","wait","click","pad","finish"])
        self.assertNotIn("private_charge",json.dumps(tools[3]))
        self.assertTrue(all(r.get("isError") for r in results[2:-4]))
        for result in results[-4:]:
            self.assertFalse(result.get("isError"),result)
        a,b,c=[json.loads(r["content"][0]["text"]) for r in results[-4:-1]]
        self.assertEqual((a["readings"]["counter"],b["readings"]["counter"]),(5,5))
        self.assertEqual((c["advanced"],c["local"],c["picture"]),(1,0,8))
        log=(self.out/"take.log").read_text()
        self.assertIn("0 1 +forward=-801 +private_charge=413 +turn=-412",log)
        self.assertIn("5 1 -forward -private_charge -turn",log)
        self.assertIn("L 0, -801 · R 412, 0",(self.out/"index.html").read_text())
        self.assertTrue(import_playtest(Project(self.game),self.out,self.root/"export","pad","unfinished")["passed"])

    def test_pad_takeover_keeps_the_other_seat_unchanged(self):
        (self.game/"play.keys").write_text(
            "pad_view_x pan 1\npad_view_x pan=-1 2\npad_l1 start 1\npad_l1 lift 2\n")
        (self.game/"takes/smoke.log").write_text("0 1 +forward\n0 2 +lift\n4 1 -forward\n")
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["smoke"]["ticks"]=8
        write_json(manifest,data)
        player=Player(self.game,self.out,60,case="smoke",at=2,player=2,pad=True,watch="counter")
        self.addCleanup(player.close)
        player.call("observe",{})
        reply=player.call("pad",dict(lx=0,ly=0,rx=611,ry=0,l2=0,r2=0,ticks=3,buttons=["pad_l1"]))
        self.assertEqual(json.loads(reply[0]["text"])["readings"]["counter"],4)
        player.call("wait",dict(ticks=3))
        player.call("finish",{})
        self.assertEqual((self.out/"take.log").read_text(),
                         "0 1 +forward\n0 2 +lift\n2 2 +pan=-611\n4 1 -forward\n5 2 -lift -pan\n")
        self.assertTrue(import_playtest(Project(self.game),self.out,self.root/"replay","pad","unfinished")["passed"])

    def test_mouse_can_drive_a_second_seat_without_moving_the_partner(self):
        (self.game/"play.keys").write_text(
            "mouse_dx pan 1\nmouse_dx pan=-1 2\nmouse_left start 1\nmouse_left lift 2\nw push 1\n")
        (self.game/"takes/smoke.log").write_text("0 1 +forward\n0 2 +lift\n4 1 -forward\n")
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["smoke"]["ticks"]=8
        write_json(manifest,data)
        player=Player(self.game,self.out,60,case="smoke",at=2,player=2,mouse=True,watch="counter")
        self.addCleanup(player.close)
        self.assertNotIn("click",[tool["name"] for tool in player.tools])
        player.call("observe",{})
        reply=player.call("mouse",dict(keys=["w"],buttons=["left"],dx=6,dy=-8,ticks=3))
        self.assertEqual(json.loads(reply[0]["text"])["readings"]["counter"],4)
        player.call("wait",dict(ticks=3))
        player.call("finish",{})
        self.assertEqual((self.out/"take.log").read_text(),
                         "0 1 +forward\n0 2 +lift\n2 2 +pan=-2\n4 1 -forward\n5 2 -lift -pan\n")
        result=import_playtest(Project(self.game),self.out,self.root/"replay","mouse","unfinished")
        self.assertTrue(result["passed"])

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
