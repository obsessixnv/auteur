"""Verify reaction experiments through the public entry points."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, create, digest, inventory, read, write_json
from .reaction import cue_test, react


class Reaction(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.game = root/"last call"
        self.export = root/"response times"
        self.copy = root/"selected delay"
        create(self.game, "empty")
        (self.game/"play.keys").write_text("w gas\ns brake\nj bell 2\n")
        # A co-driver rings the bell twice. A hasty driver releases the gas
        # and brakes on the second picture of the first warning.
        (self.game/"takes/smoke.log").write_text(
            "0 1 +gas\n3 2 +bell\n5 1 -gas +brake\n7 2 -bell\n8 1 -brake\n11 2 +bell\n15 2 -bell\n")
        (self.game/"models").mkdir(exist_ok=True)
        atlas = ROOT/"scenes/story/switchback/models/matte.png"
        (self.game/"models/lamp.png").write_bytes(atlas.read_bytes())
        scene = self.game/"scene.world"
        scene.write_text("""world.atlas models/lamp.png
77.panel 40 30 10 5
77.crop 0 0 2 2
77.show bell
value.bell 0
value.ready 0
value.done 0
""" + scene.read_text())
        (self.game/"rules/main.ts").write_text("""rule("signal", w => {
  const call=w.player(2).held("bell"), p=w.player(1)
  w.set("bell",call ? 1 : 0)
  const ready=call && p.held("brake") && !p.held("gas")
  w.set("ready",ready ? 1 : 0)
  if(ready) w.set("done",1)
  if(w.tick===18) w.report(w.value("done") ? "won" : "lost",0)
})""")
        data = read(self.game/"auteur.json")
        data["cases"]["smoke"].update(ticks=24,expect="won")
        write_json(self.game/"auteur.json",data)
        self.options = dict(case="smoke",control="1:brake",cue="panel:77",
                            expect="ready=1",end=3,duration=2)

    def cli(self, *args, stdin=None):
        proc = subprocess.run([ROOT/"auteur",args[0],self.game,*args[1:]],text=True,input=stdin,
                              capture_output=True,timeout=90)
        self.assertEqual(proc.returncode,0,proc.stderr)
        if stdin:
            return [json.loads(row)["result"] for row in proc.stdout.splitlines()]
        return json.loads(proc.stdout)

    def test_trace_aligned_delays_and_held_control(self):
        original = inventory(self.game)
        data = self.cli("react","1:brake","--case","smoke","--cue","panel:77",
                        "--expect","ready=1","--duration","2","--end","3","--out",self.export)
        self.assertEqual(read(self.export/"report.json"),data)
        self.assertEqual(data["cue"]["picture"],4)
        self.assertEqual(data["cue"]["held"],{"1:gas":1})
        self.assertEqual(data["gained"],[0,1])
        self.assertEqual(data["matches"],[0,1])
        self.assertEqual(data["lost"],[])
        self.assertEqual(data["original"]["result"],"won")
        self.assertEqual(data["held"]["result"]["result"],"lost")
        self.assertEqual([r["check"] for r in data["trials"]],[6,7,8,9])
        self.assertEqual([r["first_hit"] for r in data["trials"]],[5,6,7,None])
        self.assertEqual([r["result"]["passed"] for r in data["trials"]],[True,True,True,False])
        for r in [data["held"],*data["trials"]]:
            self.assertEqual(digest(self.export/r["file"]),r["input_sha256"])
            self.assertEqual(digest(self.export/r["hashes"]),r["states_sha256"])
            commands = (self.export/r["file"]).read_text()
            self.assertIn("11 2 +bell=1",commands)
            self.assertIn("7 2 -bell",commands)
        # Reacting a tick late reproduces both original controls exactly
        # through picture seven. The next recorded brake is left intact.
        self.assertIsNone(data["trials"][1]["first_input"])
        last = data["trials"][-1]
        self.assertEqual(last["first_input"],5)
        self.assertEqual(last["first_state"],6)
        self.cli("import-recording",self.export/last["file"],self.copy,"--case","late",
                 "--hashes",self.export/last["hashes"],"--expect","lost")
        self.assertEqual(read(self.copy/"auteur.json")["cases"]["late"]["ticks"],24)
        self.assertEqual(inventory(self.game),original)

    def test_choose_an_onset_through_mcp(self):
        options = dict(self.options,cue="value:bell=1",occurrence=2,start=1,end=3,step=2)
        calls = [dict(id=1,method="tools/list")]
        for n,args in enumerate([options,dict(options,occurrence=True),
                                 dict(options,out=str(self.export))],2):
            calls.append(dict(id=n,method="tools/call",params=dict(name="react",arguments=args)))
        tools,good,bad,write = self.cli("mcp",stdin="".join(json.dumps(c)+"\n" for c in calls))
        schema = next(t["inputSchema"] for t in tools["tools"] if t["name"]=="react")
        self.assertEqual(schema["properties"]["occurrence"]["type"],"integer")
        self.assertNotIn("out",schema["properties"])
        data = json.loads(good["content"][0]["text"])
        self.assertEqual(data["cue"]["picture"],12)
        self.assertEqual(data["matches"],[1])
        self.assertTrue(bad["isError"] and write["isError"])
        self.assertFalse(self.export.exists())

    def test_adjacent_sound_onsets_and_releasing_the_seat(self):
        (self.game/"sounds").mkdir(exist_ok=True)
        (self.game/"sounds/bell.wav").write_bytes((ROOT/"scenes/story/switchback/sounds/bell.wav").read_bytes())
        scene=self.game/"scene.world"
        scene.write_text("sound.ring sounds/bell.wav\n"+scene.read_text())
        with (self.game/"rules/main.ts").open("a") as script:
            script.write('\nrule("ring",w=>{if(w.tick===3 || w.tick===4) w.sound("ring")})\n')
        data=react(Project(self.game), **(self.options | dict(cue="sound:ring",occurrence=2,
                                                           value=0,expect="ready=0")))
        self.assertEqual(data["cue"]["picture"],5)
        self.assertEqual(data["matches"],[0,1,2,3])
        self.assertEqual(data["gained"],[])
        self.assertEqual(data["held"]["check"],10)
        self.assertTrue(all(t["held_matched"] for t in data["trials"]))

    def test_only_drawn_panel_rectangles_count(self):
        visible=cue_test("panel:83")
        for rectangle,opacity,answer in [("0 0 1 1",0,False),("1 1 0 1",1,False),
                                         ("640 0 5 1",1,False),("-3 -1 4 2",.5,True)]:
            row=dict(panels=f"83 {rectangle} 0 0 2 2 {opacity}")
            self.assertEqual(visible(row),answer)

    def test_refuse_missing_evidence_and_unbounded_requests(self):
        game = Project(self.game)
        for changes, text in [
            (dict(cue="panel:79"),"0 occasions"),(dict(occurrence=3),"2 occasions"),
            (dict(step=0),"positive step"),(dict(duration=21),"past the end"),
            (dict(control="3:bell"),"bound"),(dict(expect="missing=1"),"No tested endpoint"),
            (dict(jobs=5),"jobs"),(dict(cue="value:ready=nan"),"NAME=NUMBER"),
            (dict(cue="panel:0.1"),"panel:ID"),(dict(out=self.game/"trial"),"outside")]:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError,text):
                react(game, **(dict(self.options,out=self.export) | changes))
            self.assertFalse(self.export.exists())
        game.cases["smoke"]["ticks"] = 60
        with self.assertRaisesRegex(ValueError,"32 delays"):
            react(game,**dict(self.options,end=32))
