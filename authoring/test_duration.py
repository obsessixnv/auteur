"""Vary one hold at a fixed input tick, then promote the exact release."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, create, digest, inventory, read, write_json


class DurationSweep(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root=Path(work.name)
        self.game=root/"two players"
        self.export=root/"holds"
        self.copy=root/"new game"
        create(self.game,"empty")
        # Player one signals for one tick. Player two wins by letting go on it.
        (self.game/"play.keys").write_text("f signal\nenter grab 2\n")
        (self.game/"takes/smoke.log").write_text("7 1 +signal\n8 1 -signal\n")
        (self.game/"rules/main.ts").write_text("""rule("relay",w=>{
  if(w.outcome)return;
  if(w.player(2).released("grab"))
    w.report(w.player(1).held("signal")?"won":"lost",w.tick);
  else if(w.tick===12)w.report("lost");
});""")
        data=read(self.game/"auteur.json")
        data["cases"]["smoke"].update(ticks=60,expect="won")
        write_json(self.game/"auteur.json",data)
        self.args=("sweep","2:grab","--case","smoke","--start","5")
        self.trial=("import-trial",self.export,self.copy,"--case","sample","--at","5")

    def call(self,action,*args,error=None,stdin=None):
        proc=subprocess.run([ROOT/"auteur",action,self.game,*args],text=True,input=stdin,
                            capture_output=True,timeout=90)
        self.assertEqual(proc.returncode,2 if error else 0,proc.stderr)
        if error:
            self.assertIn(error,proc.stderr)
        elif stdin:
            return [json.loads(line)["result"] for line in proc.stdout.splitlines()]
        else:
            return json.loads(proc.stdout)

    def test_exact_release_and_import(self):
        files=inventory(self.game)
        report=self.call(*self.args,"--duration","1","--through-duration","4","--step","1","--out",self.export)
        self.assertEqual(read(self.export/"report.json"),report)
        self.assertEqual((report["axis"],report["start"],report["end"]),("duration",5,5))
        self.assertFalse(report["original_matched"])
        self.assertEqual(report["matches"],[2])
        rows=report["trials"]
        self.assertEqual([r["duration"] for r in rows],[1,2,3,4])
        self.assertEqual([r["result"]["score"] for r in rows],[6,7,8,9])
        for r in rows:
            length=r["duration"]
            self.assertEqual((r["start"],r["first_input"],r["changed_samples"]),(5,5,length))
            self.assertEqual(r["file"],f"duration-{length}.log")
            self.assertEqual(digest(self.export/r["file"]),r["input_sha256"])
        self.call(*self.trial,error="duration")
        self.call(*self.trial[:-1],"2","--duration","2",error="start")
        self.call(*self.trial,"--duration","5",error="duration")
        self.assertFalse(self.copy.exists())
        receipt=self.call(*self.trial,"--duration","2","--keep-checks")
        self.assertEqual((receipt["start"],receipt["duration"]),(5,2))
        self.assertEqual(receipt["states_sha256"],rows[1]["states_sha256"])
        self.assertEqual(read(self.copy/".auteur/trial.json")["duration"],2)
        self.assertEqual((self.copy/"takes/sample.log").read_text(),
                         "5 2 +grab=1\n7 1 +signal=1\n7 2 -grab\n8 1 -signal\n")
        replay=json.loads(subprocess.check_output([ROOT/"auteur","check",self.copy,"--case","sample"],
                                                  text=True,timeout=60))
        self.assertEqual((replay["result"],replay["hash"]),("won",rows[1]["result"]["hash"]))
        self.assertEqual(inventory(self.game),files)

    def test_import_reconstructs_the_selected_length(self):
        report=self.call(*self.args,"--end","5","--duration","2","--through-duration","4",
                         "--step","2","--out",self.export)
        self.call(*self.trial,"--duration","3",error="duration")
        # A neighbouring trial has a valid log, hashes and outcome of its own.
        # Even with matching metadata it cannot stand in for the shorter hold.
        short,long=report["trials"]
        (self.export/short["file"]).write_bytes((self.export/long["file"]).read_bytes())
        report["trials"][0]=dict(long,duration=2,file=short["file"])
        write_json(self.export/"report.json",report)
        self.call(*self.trial,"--duration","2",error="reproduce")
        self.assertFalse(self.copy.exists())

    def test_mcp_steps_over_lengths(self):
        args=dict(case="smoke",control="2:grab",start=5,duration=2,through_duration=7,step=2,
                  goal="lost",min_score=9)
        calls=[dict(id=1,method="tools/list")]
        for i,params in enumerate([args,dict(args,through_duration="7"),dict(args,out=str(self.export))],2):
            calls.append(dict(id=i,method="tools/call",params=dict(name="sweep",arguments=params)))
        listing,answer,bad,write=self.call("mcp",stdin="".join(json.dumps(c)+"\n" for c in calls))
        schema=next(t["inputSchema"] for t in listing["tools"] if t["name"]=="sweep")
        self.assertNotIn("end",schema["required"])
        self.assertEqual(schema["properties"]["through_duration"]["type"],"integer")
        report=json.loads(answer["content"][0]["text"])
        self.assertEqual([r["duration"] for r in report["trials"]],[2,4,6])
        self.assertEqual(report["matches"],[4,6])
        self.assertTrue(bad["isError"] and write["isError"])
        self.assertFalse(self.export.exists())

    def test_bounds_and_modes(self):
        for flags,reason in [
                (("--duration","3","--through-duration","2"),"duration"),
                (("--end","6","--through-duration","4"),"duration"),
                (("--through-duration","33"),"32"),
                (("--through-duration","55","--step","54","--then-value","0","--then-duration","1"),"duration")]:
            with self.subTest(flags=flags):
                self.call(*self.args,*flags,"--out",self.export,error=reason)
                self.assertFalse(self.export.exists())
        self.call(*self.args,"--end","5","--duration","2","--out",self.export)
        self.call(*self.trial,"--duration","2",error="duration")
        self.assertFalse(self.copy.exists())
