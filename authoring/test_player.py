"""Opt-in native player transport tests. Requires a working PBR renderer."""
from base64 import b64decode
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .player import Player, import_playtest
from .project import ROOT, Project, create, digest, inventory, read, write_json


class Participant(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)/"my game"
        self.out = self.game.parent/"participant"
        create(self.game,"empty")
        (self.game/"rules/main.ts").write_text("""
rule("hidden_rule", w => {
  if(w.button("secret_name","GO",{x:400,y:220,width:90,height:30})) w.report("won",12);
});
""")
        (self.game/".auteur").mkdir()
        (self.game/".auteur/progress.save").write_bytes(b"untouched")

    def test_player_transport(self):
        original = inventory(self.game)
        def call(name,**kwargs):
            return ("tools/call",dict(name=name,arguments=kwargs))
        messages = [
            ("initialize",{}),("tools/list",{}),call("inspect"),call("wait",ticks=True),
            call("click",x=960,y=46,ticks=4),call("wait",ticks=2),
            call("click",x=635,y=350,ticks=5),call("wait",ticks=1),call("finish"),call("wait",ticks=1)]
        stdin = "".join(json.dumps(dict(id=i,jsonrpc="2.0",method=method,params=p))+"\n"
                        for i,(method,p) in enumerate(messages))
        proc = subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--ticks","7"],
                              text=True,input=stdin,capture_output=True,timeout=140)
        self.assertEqual(proc.returncode,0,proc.stderr)
        rows = [json.loads(row)["result"] for row in proc.stdout.splitlines()]
        self.assertEqual(rows[0]["serverInfo"]["name"],"auteur-player")
        self.assertEqual([s["name"] for s in rows[1]["tools"]],["wait","click","finish"])
        for i in [2,3,4,7,9]:
            self.assertTrue(rows[i]["isError"])
        for i,tick in [(5,2),(6,7)]:
            text,image = rows[i]["content"]
            self.assertIn(f"Picture {tick}.",text["text"])
            self.assertEqual(image["mimeType"],"image/png")
            actual = (self.out/f"tick_{tick:06}.png").read_bytes()
            self.assertEqual(b64decode(image["data"]),actual)
            self.assertEqual(int.from_bytes(actual[16:20],"big"),960)
            self.assertEqual(int.from_bytes(actual[20:24],"big"),540)
        report = read(self.out/"report.json")
        page = (self.out/"index.html").read_text()
        payload = page.split('id="record">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(payload),report)
        self.assertEqual(report["states"],8)
        self.assertEqual(report["outcome"],"outcome won 12")
        self.assertEqual(report["inputs"],digest(self.out/"take.log"))
        self.assertEqual(report["hashes"],digest(self.out/"hashes"))
        self.assertEqual(report["actions"][1]["png"],digest(self.out/"tick_000007.png"))
        for private in [report["source"],report["engine"],"secret_name","hidden_rule","outcome won",str(self.game)]:
            self.assertNotIn(private,proc.stdout)
        copied = self.game.parent/"participation"
        added = import_playtest(Project(self.game),self.out,copied,"visitor","won",after=7)
        self.assertTrue(added["passed"])
        self.assertEqual(added["observed_states"],8)
        self.assertEqual(added["result"]["ticks"],14)
        self.assertEqual(added["additional_ticks"],7)
        self.assertEqual(Project(copied).cases["visitor"]["expect"],"won")
        self.assertEqual(digest(copied/"takes/visitor.log"),report["inputs"])
        self.assertEqual(inventory(copied),inventory(copied/".auteur/versions/base/game"))
        self.assertFalse((copied/".auteur/progress.save").exists())
        failed = self.game.parent/"failed"
        for name,after in [("smoke",0),("visitor",601),("../bad",0)]:
            with self.assertRaises(ValueError):
                import_playtest(Project(self.game),self.out,failed,name,"won",after)
        record = self.out/"hashes"
        rows = record.read_text().splitlines()
        rows[3] = "3 0000000000000000"
        record.write_text("\n".join(rows)+"\n")
        with self.assertRaisesRegex(ValueError,"hashes changed"):
            import_playtest(Project(self.game),self.out,failed,"visitor","won")
        write_json(self.out/"report.json",dict(report,hashes=digest(record)))
        with self.assertRaisesRegex(ValueError,"reproduce"):
            import_playtest(Project(self.game),self.out,failed,"visitor","won")
        self.assertFalse(failed.exists())
        self.assertEqual(original,inventory(self.game))
        self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")

    def test_invalid_or_abandoned_trial(self):
        for out,ticks in [(self.game/"session",5),(self.out,0),(self.out,36001),(self.game.parent,8)]:
            with self.assertRaises(ValueError):
                Player(self.game,out,ticks)
        player = Player(self.game,self.out,600)
        try:
            for name,args in [("finish",{}),("wait",dict(ticks=601)),("click",dict(x=0,y=0,ticks=2)),
                              ("wait",dict(ticks=1,extra=3)),("check",dict(case="smoke"))]:
                with self.assertRaises(ValueError):
                    player.call(name,args)
            self.assertIsNone(player.process)
            player.call("wait",dict(ticks=1))
        finally:
            player.close()
        self.assertFalse(self.out.exists())

    def test_change_during_trial(self):
        player = Player(self.game,self.out,600)
        self.addCleanup(player.close)
        player.call("wait",dict(ticks=2))
        (self.game/"PLAY.md").write_text("New revision")
        with self.assertRaisesRegex(ValueError,"could not be verified"):
            player.call("finish",{})
        self.assertFalse(self.out.exists())

    def test_keyboard_transport(self):
        (self.game/"play.keys").write_text("w lean=9\na lean=-1\nw push\nenter lift 2\n")
        (self.game/"rules/main.ts").write_text("""
rule("private", w => {
  const a = w.player(1);
  if (a.held("push") && a.value("lean") === 9 && w.player(2).held("lift"))
      w.report("won",70);
});
""")
        def call(name,**kwargs):
            return ("tools/call",dict(name=name,arguments=kwargs))
        messages = [("tools/list",{})]
        invalid = [[],["w","w"],["w\nfinish"],["pad_up"],["escape"],[2],"w",list("abcdefghijklm")]
        messages += [call("hold",keys=keys,ticks=1) for keys in invalid]
        messages += [call("click",x=90,y=90,ticks=4),call("hold",keys=["w","a","enter"],ticks=2),
                     call("hold",keys=["w"],ticks=2),call("tap",keys=["w"],ticks=3),
                     call("tap",keys=["w"],ticks=4),call("hold",keys=["a"],ticks=1),
                     call("wait",ticks=1),call("finish")]
        stdin = "".join(json.dumps(dict(id=i,jsonrpc="2.0",method=method,params=p))+"\n"
                        for i,(method,p) in enumerate(messages))
        proc = subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--ticks","17","--keyboard"],
                              text=True,input=stdin,capture_output=True,timeout=140)
        self.assertEqual(proc.returncode,0,proc.stderr)
        rows = [json.loads(row)["result"] for row in proc.stdout.splitlines()]
        self.assertEqual([s["name"] for s in rows[0]["tools"]],["wait","click","tap","hold","finish"])
        self.assertTrue(all(row["isError"] for row in rows[1:1+len(invalid)]))
        self.assertTrue(all(not row.get("isError") for row in rows[-8:]))
        self.assertNotIn("lean",proc.stdout)
        self.assertNotIn("lift",proc.stdout)
        report = read(self.out/"report.json")
        self.assertEqual(report["states"],18)
        self.assertEqual(report["outcome"],"outcome won 70")
        self.assertEqual(report["actions"][1]["keys"],["w","a","enter"])
        rows = (self.out/"take.log").read_text().splitlines()
        self.assertIn("4 1 +lean=9 +push",rows)
        self.assertIn("4 2 +lift",rows)
        self.assertIn("6 2 -lift",rows)
        self.assertIn("8 1 -lean -push",rows)
        for t in (9,12):
            self.assertIn(f"{t} 1 +lean=9 +push",rows)
            self.assertIn(f"{t+1} 1 -lean -push",rows)
        self.assertIn("15 1 +lean=-1",rows)
        self.assertIn("16 1 -lean",rows)
        self.assertFalse(any("-pointer_inside" in row for row in rows))

    def test_gamepad_returns_pictures_and_imports_the_actual_rounded_trigger(self):
        (self.game/"play.keys").write_text(
            "pad_axis_x move\npad_axis_y run\npad_view_x look\npad_view_y tilt=-1\n"
            "pad_south evade\npad_r2 strong\npad_rs focus\n")
        player=Player(self.game,self.out,20,pad=True,audio=True)
        self.addCleanup(player.close)
        self.assertNotIn("strong",json.dumps(player.tools))
        sample=dict(lx=317,ly=-802,rx=-151,ry=1000,l2=0,r2=501,buttons=["pad_rs","pad_south"],ticks=7)
        reply=player.call("pad",sample)
        self.assertEqual([v["type"] for v in reply],["text","image","audio"])
        player.call("wait",dict(ticks=1))
        player.call("click",dict(x=635,y=350,ticks=4))
        player.call("finish",{})
        self.assertEqual(b64decode(reply[1]["data"]),(self.out/"tick_000007.png").read_bytes())
        self.assertEqual(b64decode(reply[2]["data"]),(self.out/"tick_000007.wav").read_bytes())
        rows=(self.out/"take.log").read_text().splitlines()
        self.assertEqual(rows[0],"0 1 +evade +focus +look=-151 +move=317 +run=-802 +strong=502 +tilt=-1000")
        self.assertEqual(rows[1],"7 1 -evade -focus -look -move -run -strong -tilt")
        export=import_playtest(Project(self.game),self.out,self.game.parent/"copy","pad","won")
        self.assertTrue(export["passed"])
        self.assertEqual(read(self.out/"report.json")["actions"][0]["r2"],501)
        # A project keeps observation times and digests, with the original
        # request and the media staying in the participant's directory.
        summary=read(self.game.parent/"copy/takes/pad.views.json")["actions"][0]
        self.assertEqual((summary["action"],summary["picture"]),("pad",7))
        self.assertNotIn("r2",summary)

    def test_mouse_replaces_the_pointer_and_click_restores_it(self):
        (self.game/"play.keys").write_text(
            "mouse_dx turn\nmouse_dy look=-1\nmouse_left strike\nw stride\n")
        player=Player(self.game,self.out,15,mouse=True)
        self.addCleanup(player.close)
        self.assertEqual([t["name"] for t in player.tools],
                         ["wait","click","tap","hold","mouse","finish"])
        player.call("click",dict(x=90,y=90,ticks=3))
        update=player.call("mouse",dict(keys=["w"],buttons=["left"],dx=9,dy=-3,ticks=3))
        self.assertEqual([v["type"] for v in update],["text","image"])
        self.assertNotIn("strike",update[0]["text"])
        player.call("hold",dict(keys=["w"],ticks=1))
        player.call("wait",dict(ticks=1))
        player.call("click",dict(x=635,y=350,ticks=4))
        player.call("finish",{})
        self.assertEqual(b64decode(update[1]["data"]),(self.out/"tick_000006.png").read_bytes())
        rows=(self.out/"take.log").read_text().splitlines()
        self.assertEqual(set(next(row for row in rows if row.startswith("3 1 ")).split()[2:]),
                         {"-pointer_inside","-pointer_x","-pointer_y","+look","+turn=3","+strike","+stride"})
        self.assertIn("6 1 -look -strike -turn",rows)
        self.assertIn("7 1 -stride",rows)
        self.assertIn("8 1 +pointer_inside +pointer_x=423 +pointer_y=233",rows)
        report=read(self.out/"report.json")
        self.assertEqual(report["outcome"],"outcome won 12")
        self.assertEqual(report["actions"][1]["buttons"],["left"])
        export=import_playtest(Project(self.game),self.out,self.game.parent/"copy","swing","won")
        self.assertTrue(export["passed"])
        self.assertEqual(read(self.game.parent/"copy/takes/swing.views.json")["actions"][1]["action"],"mouse")

    def test_handoff(self):
        (self.game/"play.keys").write_text("w push\nenter lift 2\n")
        manifest = self.game/"auteur.json"
        data = read(manifest)
        data["cases"]["smoke"].update(outcomes=["latched"],require=["irrelevant original event"])
        write_json(manifest,data)
        world = self.game/"scene.world"
        world.write_text("value.latched 0\n"+world.read_text())
        (self.game/"rules/main.ts").write_text("""
rule("secret_name", w => {
  if(w.tick===5 && w.player(1).held("push") && w.player(2).held("lift")) w.set("latched",1);
});
""")
        take = self.game/"takes/smoke.log"
        take.write_text("0 1 +push\n0 2 +lift\n4 1 -push\n4 2 -lift\n5 1 +skip\n")
        for case,at in [(None,4),("smoke",None),("other",4),("smoke",-1),("smoke",8)]:
            with self.assertRaises(ValueError):
                Player(self.game,self.out,8,case=case,at=at)
        with self.assertRaises(ValueError):
            Player(self.game,self.out,36000,case="smoke",at=35999)
        def call(name,**kwargs):
            return ("tools/call",dict(name=name,arguments=kwargs))
        messages = [("tools/list",{}),call("inspect"),call("wait",ticks=1),call("observe"),
                    call("observe"),call("finish"),call("hold",keys=["w","enter"],ticks=2),
                    call("wait",ticks=1),call("finish")]
        stdin = "".join(json.dumps(dict(id=i,jsonrpc="2.0",method=method,params=p))+"\n"
                        for i,(method,p) in enumerate(messages))
        proc = subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--case","smoke",
                               "--at","4","--ticks","8","--keyboard"],
                              text=True,input=stdin,capture_output=True,timeout=140)
        self.assertEqual(proc.returncode,0,proc.stderr)
        rows = [json.loads(row)["result"] for row in proc.stdout.splitlines()]
        self.assertEqual([s["name"] for s in rows[0]["tools"]],["observe","wait","click","tap","hold","finish"])
        self.assertEqual([i for i,row in enumerate(rows) if row.get("isError")],[1,2,4,5],proc.stderr)
        visible = json.dumps([part for row in rows for part in row.get("content",[]) if part["type"]=="text"])
        for private in ["smoke","push","lift","skip","secret_name","latched",str(self.game)]:
            self.assertNotIn(private,visible)
        text,image = rows[3]["content"]
        self.assertIn("Picture 4. 4 ticks",text["text"])
        first = self.out/"tick_000004.png"
        self.assertEqual(b64decode(image["data"]),first.read_bytes())
        report = read(self.out/"report.json")
        self.assertEqual(report["handoff"],dict(case="smoke",picture=4,inputs=digest(take)))
        self.assertEqual(report["actions"][0],dict(action="observe",picture=4,png=digest(first)))
        self.assertEqual(report["states"],8)
        self.assertEqual((self.out/"take.log").read_text(),"0 1 +push\n0 2 +lift\n6 1 -push\n6 2 -lift\n")
        original = self.out.parent/"prefix"
        Project(self.game).run("run",["--inputs",take,"--ticks","4","--hashes",original],capture_output=True)
        self.assertEqual((self.out/"hashes").read_text().splitlines()[:5],original.read_text().splitlines())

        copied = self.game.parent/"fork"
        imported = import_playtest(Project(self.game),self.out,copied,"visitor","latched")
        self.assertTrue(imported["passed"])
        self.assertEqual(imported["handoff"],report["handoff"])
        self.assertNotIn("require",Project(copied).cases["visitor"])
        report["handoff"]["picture"] = 6
        write_json(self.out/"report.json",report)
        with self.assertRaisesRegex(ValueError,"diverges before the handoff"):
            import_playtest(Project(self.game),self.out,self.game.parent/"bad","visitor","latched")

    def test_pause_at_exit(self):
        (self.game/"game.levels").write_text(
            "levels 1\nlevel scene scene.world\ncheckpoint scene mark\n"
            "exit scene again scene\nlevels.complete\n")
        world = self.game/"scene.world"
        world.write_text("value.again 0\nvalue.mark 0\n"+world.read_text())
        (self.game/"play.keys").write_text("w forward\n")
        (self.game/"rules/main.ts").write_text("""
rule("again", w => {
  if(w.tick===2)w.set("mark",1);
  if(w.tick===5)w.set("again",1);
});
""")
        player = Player(self.game,self.out,60,keyboard=True,pause_at_exit=True,audio=True)
        self.addCleanup(player.close)
        self.assertIn("Stops early",player.tools[0]["description"])
        text,_,_ = player.call("hold",dict(keys=["w"],ticks=45))
        self.assertIn("Stopped after 6 of 45",text["text"])
        self.assertNotIn("scene",text["text"])
        self.assertEqual(player.now,6)
        player.call("wait",dict(ticks=5))
        # The exit at 12 falls during a tap. It still sends press and release.
        player.call("tap",dict(keys=["w"],ticks=36))
        self.assertEqual(player.now,14)
        player.call("wait",dict(ticks=4))
        player.call("finish",{})
        record = read(self.out/"report.json")
        self.assertTrue(record["pause_at_exit"])
        self.assertEqual([(a["ticks"],a.get("requested")) for a in record["actions"]],
                         [(6,45),(5,None),(3,36),(4,None)])
        dest = self.out.parent/"saved"
        report = import_playtest(Project(self.game),self.out,dest,"loop","unfinished",after=7)
        self.assertTrue(report["passed"])
        from .trace import trace
        actual = trace(Project(dest),"loop",at=12)["playtest"]
        self.assertEqual(actual["shortened_moves"],[dict(picture=6,requested=45,ticks=6),
                                                    dict(picture=14,requested=36,ticks=3)])
        self.assertEqual(actual["audio"],dict(first=0,last=18,clips=4))
        # Claiming the next wait ran short with no exit must still be rejected.
        record["actions"][1]["requested"]=7
        write_json(self.out/"report.json",record)
        with self.assertRaisesRegex(ValueError,"pause differs"):
            import_playtest(Project(self.game),self.out,self.out.parent/"bad","loop","unfinished")
        self.assertFalse((self.out.parent/"bad").exists())

    def test_record_and_reproduce_window(self):
        from .recording import import_recording
        (self.game/"play.keys").write_text("w push\nenter lift 2\n")
        (self.game/"takes/smoke.log").write_text("0 1 +push\n5 2 +lift\n")
        for action,args,count in [("play",["--fresh"],5),
                                  ("takeover",["--case","smoke","--at","4","--player","1"],9)]:
            with self.subTest(action=action):
                log = self.game.parent/f"{action}.log"
                hashes = log.with_suffix(".states")
                subprocess.run([ROOT/"auteur",action,self.game,*args,"--record",log,"--hashes",hashes,
                                "--audio","off","--for","4","--size","320x180"],
                               check=True,capture_output=True,timeout=140)
                report = import_recording(Project(self.game),log,self.game.parent/action,"guest",hashes=hashes)
                self.assertEqual((report["matched_states"],report["replayed_states"]),(count,count))
                self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")

    def test_stage_window_has_its_own_start(self):
        # The campaign has a separate opening, and a deliberately invalid save.
        # Neither should affect a capture from scene.levels.
        (self.game/"play.keys").write_text("w push\n")
        (self.game/"scene.levels").write_bytes((self.game/"game.levels").read_bytes())
        (self.game/"opening.world").write_text("1.view 32\n1.position 0 0 7\n1.target 0 0 0\nworld.complete\n")
        (self.game/"game.levels").write_text(
            "levels 1\nlevel opening opening.world\nlevel scene scene.world\nlevels.complete\n")
        cmd = [ROOT/"auteur","play",self.game,"--capture",self.out,"--audio","off","--for","7","--size","320x180"]
        for stage in ["unknown","opening"]:
            refused = subprocess.run([*cmd,"--stage",stage],capture_output=True,timeout=10)
            self.assertEqual(refused.returncode,2)
            self.assertFalse(self.out.exists())
        proc = subprocess.run([*cmd,"--stage","scene"],text=True,capture_output=True,timeout=140)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["matched_states"],8)
        self.assertEqual(Project(self.out/"project").cases["visitor"]["stage"],"scene")
        self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")

    def test_editable_window_capture(self):
        (self.game/"play.keys").write_text("w push\n")
        (self.game/"takes/visitor.log").write_text("# existing file\n")
        files = inventory(self.game)
        proc = subprocess.run([ROOT/"auteur","play",self.game,"--fresh","--capture",self.out,
                               "--audio","off","--for","7","--size","320x180"],
                              text=True,capture_output=True,timeout=140)
        self.assertEqual(proc.returncode,0,proc.stderr)
        case = "visitor-2"
        self.assertIn(f"./game compare base --case {case}",proc.stdout)
        self.assertEqual(files,inventory(self.game))
        self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")
        project = Project(self.out/"project")
        self.assertEqual(project.cases[case]["ticks"],7)
        data = read(project.root/".auteur/recording.json")
        self.assertEqual(data["matched_states"],8)
        self.assertEqual(data["window"],{k:data["result"][k] for k in ("ticks","hash","score","result")})
        self.assertEqual(data["recording"],digest(self.out/"take.log"))
        self.assertEqual(data["hashes"],digest(self.out/"take.states"))
        self.assertTrue((project.root/".auteur/versions/base/lock.json").is_file())

    def test_takeover_can_simulate_the_remaining_inputs(self):
        (self.game/"play.keys").write_text("w push\n")
        (self.game/"takes/smoke.log").write_text("0 1 +push\n8 1 -push\n")
        cmd = [ROOT/"auteur","takeover",self.game,"--case","smoke","--player","1","--at","2","--capture",self.out,
               "--audio","off","--for","4","--size","320x180"]
        summary = json.loads(subprocess.check_output(cmd,text=True,timeout=140))
        self.assertEqual(summary["simulate_rest"],"./game splice --case smoke --other visitor")
        project = Path(summary["project"])
        # Temporary captures live outside the checkout. Use the same CLI that made the capture.
        replay = subprocess.check_output(summary["simulate_rest"].split(),cwd=project,text=True,timeout=60,
                                         env={**os.environ,"AUTEUR":str(ROOT/"auteur")})
        proof = json.loads(replay)
        self.assertEqual(proof["edit"]["resume_tick"],6)
        self.assertEqual(proof["edit"]["matched_other_states"],summary["matched_states"])
        self.assertEqual(proof["verified_ticks"],Project(project).cases["smoke"]["ticks"])

    def test_window_replaces_all_controls(self):
        # Both replay seats hold through 4 and press again at 6. No physical
        # keys are down in the test window. The projected prefix must survive.
        (self.game/"play.keys").write_text("w push\nenter lift 2\n")
        (self.game/"takes/smoke.log").write_text(
            "0 1 +push\n0 2 +lift\n5 1 -push\n5 2 -lift\n6 1 +push\n6 2 +lift\n")
        for seat in ("all","1"):
            record = self.game.parent/f"live-{seat}.log"
            subprocess.run([ROOT/"auteur","takeover",self.game,"--case","smoke","--at","4",
                            "--player",seat,"--record",record,"--audio","off","--for","4",
                            "--size","320x180"],check=True,capture_output=True,timeout=140)
            rows = [r for r in record.read_text().splitlines() if not r.startswith("#")]
            self.assertEqual(rows[:2],["0 1 +push","0 2 +lift"])
            # A real window can report a pointer alongside the key changes.
            push = [(r.split()[0],key) for r in rows[2:] if r.split()[1]=="1"
                    for key in r.split()[2:] if key in ("+push","-push")]
            self.assertEqual(push,[("4","-push")])
            second = [r for r in rows[2:] if r.split()[1]=="2"]
            self.assertEqual(second,["4 2 -lift"] if seat=="all" else ["5 2 -lift","6 2 +lift"])
            self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")

    def test_live_ticks_return_to_recorded_holds(self):
        from .evidence import frames
        from .trace import actions, recorded
        (self.game/"play.keys").write_text("w push\na lean\ns skip\nenter lift 2\nb brace 2\n")
        # Both seats hold across the live interval. A tap inside it ends
        # before the return, lean survives it and brace ends exactly at it.
        (self.game/"takes/smoke.log").write_text(
            "0 1 +push\n0 2 +lift +brace\n4 1 +lean=9 +skip\n5 1 -skip\n"
            "6 2 -brace\n7 1 -lean\n8 1 -push\n9 2 -lift\n")
        manifest = self.game/"auteur.json"
        data = read(manifest)
        data["cases"]["smoke"]["ticks"] = 10
        write_json(manifest,data)
        for seat,start in [("all",3),("2",5)]:
            with self.subTest(player=seat):
                proc = subprocess.run([ROOT/"auteur","takeover",self.game,"--case","smoke",
                                       "--player",seat,"--at",str(start),"--live-ticks",str(6-start),
                                       "--capture",self.out/seat,"--audio","off","--size","320x180"],
                                      text=True,capture_output=True,timeout=140)
                self.assertEqual(proc.returncode,0,proc.stderr)
                summary = json.loads(proc.stdout)
                self.assertEqual(summary["matched_states"],11)
                self.assertNotIn("simulate_rest",summary)
                captured = Project(Path(summary["project"]))
                with recorded(captured,summary["case"]) as (_,stream,_):
                    samples = [actions(row["raw"]) for row in frames(stream,{}) if row["tick"]]
                both = {"1:push":1,"2:lift":1}
                prefix = both | {"2:brace":1}
                expected = [prefix]*4 + [prefix | {"1:lean":9,"1:skip":1},prefix | {"1:lean":9}]
                expected += [both | {"1:lean":9},both,{"2:lift":1},{}]
                for tick in range(start,6):
                    # Permit cursor position while live, but never a click.
                    if seat=="all":
                        for key in ("1:pointer_x","1:pointer_y","1:pointer_inside"):
                            samples[tick].pop(key,None)
                    expected[tick] = {} if seat=="all" else {"1:push":1,"1:lean":9}
                self.assertEqual(samples,expected)
                self.assertEqual((self.game/".auteur/progress.save").read_bytes(),b"untouched")

    def test_one_seat(self):
        (self.game/"play.keys").write_text("w push\nenter lift 2\n")
        take = self.game/"takes/smoke.log"
        take.write_text("0 1 +push\n0 2 +lift\n4 1 -push\n6 1 +push\n6 2 -lift\n")
        manifest = self.game/"auteur.json"
        data = read(manifest)
        data["cases"]["smoke"]["ticks"] = 8
        write_json(manifest,data)
        for seat,at in [(0,4),(2,8),(3,4),(True,1)]:
            with self.assertRaises(ValueError):
                Player(self.game,self.out,60,case="smoke",at=at,player=seat)
        with self.assertRaises(ValueError):
            Player(self.game,self.out,60,player=1)

        for seat in (2,1):
            with self.subTest(player=seat):
                out = self.game.parent/f"seat-{seat}"
                player = Player(self.game,out,60,case="smoke",at=4,player=seat)
                self.addCleanup(player.close)
                self.assertEqual(player.limit,8)
                self.assertEqual("click" in [tool["name"] for tool in player.tools],seat==1)
                player.call("observe",{})
                if seat==2:
                    with self.assertRaises(ValueError):
                        player.call("click",dict(x=0,y=0,ticks=3))
                player.call("hold",dict(keys=["w","enter"],ticks=1))
                player.call("wait",dict(ticks=3))
                player.call("finish",{})
                partner = "4 1 -push\n5 2 -lift\n6 1 +push\n" if seat==2 else "5 1 -push\n6 2 -lift\n"
                self.assertEqual((out/"take.log").read_text(),"0 1 +push\n0 2 +lift\n"+partner)
                result = import_playtest(Project(self.game),out,self.game.parent/f"copy-{seat}",
                                         "partner","unfinished",after=2)
                self.assertTrue(result["passed"])
                self.assertEqual(result["handoff"]["player"],seat)
                # Same hashes, changed assertion of who was recorded.
                meta = read(out/"report.json")
                meta["handoff"]["player"] = 3-seat
                write_json(out/"report.json",meta)
                with self.assertRaisesRegex(ValueError,"Recorded partner changed"):
                    import_playtest(Project(self.game),out,self.game.parent/"wrong","bad","unfinished")

    def test_event_windows(self):
        from .observations import windows
        times=[3,9,15,20]
        events=[0,1,3,4,5,7,8,11,12,13,14,15,16,17,18,19,20,21,24]
        short=windows(events,times,3,20,2)
        self.assertEqual((short["count"],short["outside"],short["unseen"]),(5,2,1))
        self.assertTrue(short["truncated"])
        self.assertEqual(short["intervals"][1],dict(start=3,end=5,shown=[3],previous=None,next=9))
        all_rows=windows(events,times,3,20,5)
        self.assertFalse(all_rows["truncated"])
        self.assertEqual(all_rows["intervals"][2],dict(start=7,end=8,shown=[],previous=3,next=9))
        self.assertEqual(all_rows["intervals"][3]["shown"],[15,20])
        self.assertEqual(windows([],times,3,20,5)["count"],0)

    def test_observation_intervals(self):
        from .screens import screens
        from .trace import trace
        player = Player(self.game,self.out,12,case="smoke",at=3)
        self.addCleanup(player.close)
        player.call("observe",{})
        player.call("wait",dict(ticks=6))
        player.call("finish",{})
        folder = self.game.parent/"review"
        import_playtest(Project(self.game),self.out,folder,"visitor","unfinished",after=2)
        game = Project(folder)
        report = trace(game,"visitor",at=4,radius=7)
        self.assertEqual(report["playtest"],dict(count=2,first=3,last=9,same_inputs=True,
                                                  same_engine=True,same_states=True))
        items = [row["observation"] for row in report["pictures"]]
        self.assertEqual(items[1],dict(status="before_handoff",next=3))
        self.assertEqual(items[3]["status"],"shown")
        self.assertEqual(items[4],dict(status="between",action="wait",start=3,end=9))
        self.assertEqual(items[10],dict(status="after_finish",previous=9))
        views = screens(game,"visitor","3,4,9")
        self.assertEqual([row["observation"].get("same_png") for row in views["pictures"]],[True,None,True])
        self.assertNotIn("playtest",trace(game,"smoke",at=3))
        (folder/"rules/main.ts").write_text('''rule("cue",w=>{
  if(w.tick>=3 && w.tick<7) w.button("warning","STOP",{x:10,y:15,width:120,height:24});
});''')
        warning=trace(Project(folder),"visitor",event="control:warning",limit=1)
        self.assertTrue(warning["truncated"])
        coverage=warning["playtest"]["event_windows"]
        self.assertEqual(coverage["unseen"],1)
        self.assertEqual(coverage["intervals"],[dict(start=4,end=7,shown=[],previous=3,next=9)])
        (folder/"takes/visitor.log").write_text("1 1 +forward\n")
        changed = trace(game,"visitor",at=4)
        self.assertFalse(changed["playtest"]["same_inputs"])
        self.assertNotIn("observation",changed["pictures"][0])
        (folder/"takes/visitor.views.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"Observation file changed"):
            trace(game,"visitor",at=4)
        (self.out/"tick_000009.png").write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError,"picture 9 changed"):
            import_playtest(Project(self.game),self.out,self.game.parent/"bad","visitor","unfinished")

    def test_import_held_finish(self):
        # Projects can store their existing input logs outside takes/.
        (self.game/"takes").rename(self.game/"replays")
        manifest = self.game/"auteur.json"
        data = read(manifest)
        data["cases"]["smoke"]["inputs"] = "replays/smoke.log"
        write_json(manifest,data)
        (self.game/"play.keys").write_text("w push\nenter lift 2\n")
        (self.game/"rules/main.ts").write_text("""
rule("observe", w => {
    if (w.tick === 2) w.report(w.player(1).held("push") && w.player(2).held("lift") ? "held" : "released");
});
""")
        player = Player(self.game,self.out,2,keyboard=True)
        self.addCleanup(player.close)
        player.call("hold",dict(keys=["enter","w"],ticks=2))
        player.call("finish",{})
        copy = self.game.parent/"held"
        report = import_playtest(Project(self.game),self.out,copy,"visitor","held",after=1)
        self.assertTrue(report["passed"])
        self.assertEqual(report["observed_states"],3)
        self.assertEqual(report["additional_ticks"],1)
        self.assertFalse((self.game/"takes").exists())
        # A recomputed checksum does not make an extra release an observed action.
        take = self.out/"take.log"
        take.write_text(take.read_text()+"2 1 -push\n")
        meta = self.out/"report.json"
        write_json(meta,dict(read(meta),inputs=digest(take)))
        rejected = self.game.parent/"extra"
        with self.assertRaisesRegex(ValueError,"outside the observed ticks"):
            import_playtest(Project(self.game),self.out,rejected,"visitor","released",after=1)
        self.assertFalse(rejected.exists())
