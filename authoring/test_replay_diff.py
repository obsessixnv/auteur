"""Two recordings share a game clock even if their lengths and outcomes differ."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .project import ROOT, Project, create, inventory, read, write_json
from .replay_diff import changes, replay_diff
from .replay_view import page, verify


def fixture(path):
    create(path,"empty")
    (path/"play.keys").write_text("w gas\ns brake\nj bell 2\n")
    (path/"takes/smoke.log").write_text("0 1 +gas\n2 2 +bell\n")
    (path/"takes/save.log").write_text("0 1 +gas\n2 2 +bell\n4 1 -gas +brake\n6 2 -bell\n")
    scene=path/"scene.world"
    scene.write_text("value.wheels 0\nvalue.gauge 1\n"+scene.read_text())
    (path/"rules/main.ts").write_text("""rule("signal", w => {
  const brake=w.player(1).held("brake")
  const wheels=w.value("wheels")+(brake ? -1 : 1)
  w.set("wheels",wheels)
  if(w.tick===7) w.report(wheels===0 ? "won" : "lost",wheels===0 ? 8 : 0)
})""")
    data=read(path/"auteur.json")
    data["title"]="Trial </script><script>window.injected=true</script>"
    data["cases"]=dict(smoke=dict(ticks=10,inputs="takes/smoke.log",expect="lost"),
                       save=dict(ticks=12,inputs="takes/save.log",expect="won"))
    write_json(path/"auteur.json",data)
    return Project(path)


class ReplayDiff(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.game=fixture(self.root/"signal")
        self.out=self.root/"export"
        self.args=dict(case="smoke",other="save",values="wheels,gauge",before=2,after=20)

    def cli(self, action, *args, stdin=None):
        p=subprocess.run([ROOT/"auteur",action,self.game.root,*args],
                         input=stdin,text=True,capture_output=True,timeout=60)
        self.assertEqual(p.returncode,0,p.stderr)
        if stdin:
            return [json.loads(row)["result"] for row in p.stdout.splitlines()]
        return json.loads(p.stdout)

    def test_cli_mcp_and_value_window(self):
        files=inventory(self.game.root)
        report=self.cli("replay-diff","--case","smoke","--other","save",
                        "--before","2","--after","20","--values","wheels,gauge")
        self.assertEqual(report["decision"]["tick"],4)
        self.assertEqual(report["decision"]["left"],{"1:gas":1,"2:bell":1})
        self.assertEqual(report["decision"]["right"],{"1:brake":1,"2:bell":1})
        self.assertEqual(report["players"],[1,2])
        self.assertEqual((report["prefix_states"],report["first_state_change"]),(5,5))
        self.assertEqual((report["start"],report["end"],report["shared_ticks"]),(2,10,10))
        self.assertEqual(report["changed_ticks"],6)
        self.assertEqual(report["later_input_changes"]["samples"][0]["tick"],6)
        self.assertEqual(report["right"]["report_picture"],8)
        self.assertTrue(report["left"]["passed"] and report["right"]["passed"])
        self.assertEqual((report["left"]["result"],report["right"]["score"]),("lost",8))
        self.assertEqual(report["values"]["wheels"]["first_change"],5)
        self.assertEqual(report["values"]["wheels"]["at_change"],dict(left=5,right=3))
        self.assertEqual(report["values"]["wheels"]["right"]["max_at"],4)
        self.assertIsNone(report["values"]["gauge"]["first_change"])
        calls=[dict(id=1,method="tools/list")]
        for n,args in enumerate([self.args,dict(self.args,before=True),dict(self.args,out=str(self.out))],2):
            calls.append(dict(id=n,method="tools/call",params=dict(name="replay-diff",arguments=args)))
        tools,good,bad,write=self.cli("mcp",stdin="".join(json.dumps(c)+"\n" for c in calls))
        schema=next(t["inputSchema"] for t in tools["tools"] if t["name"]=="replay-diff")
        self.assertEqual(schema["properties"]["after"]["type"],"integer")
        self.assertNotIn("out",schema["properties"])
        self.assertEqual(json.loads(good["content"][0]["text"]),report)
        self.assertTrue(bad["isError"] and write["isError"])
        self.assertEqual(inventory(self.game.root),files)
        self.assertFalse(self.out.exists())

    def test_group_repeated_onsets_and_time_the_input_from_sound(self):
        root=self.game.root
        (root/"sounds").mkdir(exist_ok=True)
        (root/"sounds/bell.wav").write_bytes((ROOT/"scenes/story/switchback/sounds/bell.wav").read_bytes())
        scene=root/"scene.world"
        scene.write_text("sound.ring sounds/bell.wav\nsound.warning sounds/bell.wav\n"+scene.read_text())
        with (root/"rules/main.ts").open("a") as script:
            script.write('\nrule("ring",w=>{if(w.tick<4) w.sound("ring"); if(w.tick===2)w.sound("warning")})\n')
        report=replay_diff(Project(root),**self.args)
        cues=report["shared_lead_in_sounds"]["cues"]
        self.assertEqual([item["cue"] for item in cues],["warning","ring"])
        self.assertEqual(cues[0],dict(cue="warning",count=1,first_picture=3,last_picture=3,
                                      last_rule_tick=2,last_pcm_frame=2400,ticks_from_last_onset_to_input=1))
        self.assertEqual(cues[1]["count"],3)
        self.assertEqual(cues[1]["ticks_from_last_onset_to_input"],0)
        summary=self.cli("trace","--event","sound","--case","smoke","--limit","0","--start","2","--end","4")
        self.assertNotIn("pictures",summary)
        self.assertEqual(summary["matches"],3)
        self.assertEqual(summary["sound_index"]["cues"][0]["cue"],"warning")
        self.assertEqual(summary["sound_index"]["distinct"],2)
        named=self.cli("trace","--event","sound:warning","--case","smoke","--values","wheels")
        self.assertEqual(named["markers"],[3])
        self.assertEqual(named["pictures"][0]["pcm_frame"],2400)

    def test_guardrails_and_identical_inputs(self):
        for delta,reason in [({"before":-1},"900"),({"after":0},"900"),({"after":899},"900"),
                             ({"before":False},"900"),({"other":"smoke"},"distinct"),
                             ({"values":"gauge,gauge"},"distinct"),({"values":"ghost"},"Missing value"),
                             ({"out":self.game.root/"bad"},"outside")]:
            with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,reason):
                replay_diff(self.game,**(dict(self.args,out=self.out)|delta))
            self.assertFalse(self.out.exists())
        self.game.local("takes/save.log").write_text("0 1 +gas\n2 2 +bell\n10 1 -gas\n")
        with self.assertRaisesRegex(ValueError,"No input difference"):
            replay_diff(self.game,**self.args,out=self.out)
        self.assertFalse(self.out.exists())

    def test_edit_while_exporting_and_page_escaping(self):
        def draw(game,report,frames,folder):
            self.assertEqual(len(frames),3)
            self.assertEqual(frames[0]["picture"],4)
            self.assertEqual(frames[0]["right"]["controls"],report["decision"]["right"])
            self.assertEqual(frames[-1]["right"]["controls"],{"1:brake":1})
            page(folder,report,frames)
            markup=(folder/"index.html").read_text()
            self.assertNotIn("<script>window.injected",markup)
            self.assertIn(r"\u003c/script>",markup)
            (self.game.root/"PLAY.md").write_text("New rules")
        with patch("authoring.replay_view.export",draw),self.assertRaisesRegex(ValueError,"changed"):
            replay_diff(self.game,**dict(self.args,before=0,after=2),out=self.out)
        self.assertFalse(self.out.exists())

    def test_delayed_or_absent_effects_and_bad_prefix(self):
        def run(a,b):
            def rows(tape,pressed):
                for i,state in enumerate(tape):
                    yield dict(hash=state,tick=i,values={},level="a",local=i,sounds=[],
                               raw="1:gas" if pressed and i==1 else "0 0 0")
            return changes([rows(a,True),rows(b,False)],[a,b],5,2,[])
        report,data=run("abc","abd")
        self.assertEqual((report["decision"]["tick"],report["first_state_change"]),(0,2))
        self.assertEqual(data[0]["left"]["controls"],{"1:gas":1})
        self.assertIsNone(data[-1]["left"]["controls"])
        report,_=run("abc","abc")
        self.assertIsNone(report["first_state_change"])
        self.assertEqual(report["prefix_states"],3)
        with self.assertRaisesRegex(ValueError,"before any input change"):
            run("abc","zbc")

    def test_reject_unverified_filmed_states(self):
        report=dict(source="s",engine="e",left=dict(case="short",inputs="t"))
        clip=dict(source="s",engine="e",pictures=1,shots=[dict(inputs="t")])
        frames=[dict(picture=7,left=dict(state="real"))]
        table=self.root/"frames.tsv"
        table.write_text("frame\tcase\tpicture\tstate\n0\tshort\t7\tinvented\n")
        with self.assertRaisesRegex(ValueError,"picture 7"):
            verify(self.root,report,"left",clip,frames)
