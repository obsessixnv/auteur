"""Releasing the same recordings with different worker counts must yield the same handoff."""
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

from . import delivery
from .cli import error
from .project import ROOT, Project, create, inventory, read, write_json
from .release import release, verify_source


class ParallelDelivery(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        root=self.root/"little game"
        create(root,"empty")
        (root/"game.levels").write_text("levels 1\nlevel scene scene.world\ncheckpoint scene first\n"
                                        "checkpoint scene second\nlevels.complete\n")
        world=root/"scene.world"
        world.write_text("value.first 0\nvalue.second 0\nvalue.count 0\n"+world.read_text())
        (root/"rules/main.ts").write_text("""rule("count",w=>{
  if(w.player(1).held("grab")) w.set("count",w.value("count")+1);
  if(w.tick===1) w.set("first",1);
  if(w.tick===3) w.set("second",1);
});
""")
        config=read(root/"auteur.json")
        config["cases"]={}
        for i,key in enumerate(("early","late")):
            path=f"takes/{key}.log"
            (root/path).write_text(f"{i} 1 +grab\n{6+i} 1 -grab\n")
            config["cases"][key]=dict(inputs=path,ticks=8+i,expect="unfinished")
        write_json(root/"auteur.json",config)
        self.game=Project(root)

    def cli(self,action,project,*args):
        output=subprocess.check_output([ROOT/"auteur",action,project,*args],text=True,timeout=180)
        return json.loads(output)

    def test_archives_and_replays_match_serial_in_selection_order(self):
        before=inventory(self.game.root)
        serial,parallel=self.root/"serial",self.root/"parallel"
        cases="late,early"
        expected=release(self.game,serial,cases=cases,resume="all")
        report=self.cli("release",self.game.root,parallel,"--jobs","2","--cases",cases,"--resume-all")
        self.assertEqual(report,expected)
        self.assertTrue(report["passed"],report)
        self.assertEqual(inventory(parallel),inventory(serial))
        self.assertEqual([row["case"] for row in report["reports"]],["late","early"])
        for row in report["reports"]:
            self.assertEqual([s["picture"] for s in row["resume"]["chain"]],[2,4])
        self.assertNotEqual(*[row["states_sha256"] for row in report["reports"]])

        for archive in report["archives"]:
            with zipfile.ZipFile(parallel/archive) as bundle:
                bundle.extractall(self.root)
        receipt=parallel/"report.json"
        source=Project(self.root/"source")
        checked=verify_source(source,receipt,jobs=2)
        self.assertTrue(checked["passed"],checked)
        self.assertEqual([row["case"] for row in checked["reports"]],["late","early"])
        self.assertEqual(self.cli("verify-source",source.root,receipt,"--jobs","4"),checked)
        runner=self.root/report["platform"]/("game.exe" if report["platform"]=="windows" else "game")
        runner.chmod(0o755)
        verified=delivery.verify(self.game,runner,cases,resume="all",jobs=2)
        self.assertEqual(verified["reports"],report["reports"])
        self.assertEqual(self.cli("verify-build",self.game.root,runner,"--resume-all","--jobs","4",
                                  "--cases",cases),verified)
        self.assertEqual(inventory(self.game.root),before)
        self.assertFalse((source.root/".auteur").exists())

    def test_resume_errors_keep_the_selected_case_and_its_private_save(self):
        # Both packages fail on resume. The longer case starts first, but the
        # caller selected early first and should receive that exception.
        together=threading.Barrier(2,timeout=30)
        slots={}
        failures={k:subprocess.CalledProcessError(19,["game"],stderr=k+" resume failed\n")
                  for k in ("early","late")}
        def build(game,out,size,**kwargs):
            folder=out/"linux"
            (folder/"data").mkdir(parents=True)
            (folder/"data/fixture").write_bytes(b"fixture")
            (folder/"game").write_bytes(b"fixture")
        def shipped(binary,work,ticks,inputs,label,slot=None):
            if label=="resume":
                together.wait()
                key=slots[slot]
                self.assertEqual(slot.read_bytes(),(self.game.root/f"takes/{key}.log").read_bytes())
                self.assertEqual(inputs.parent,work)
                self.assertIn("0 1 +grab",inputs.read_text())
                raise failures[key]
            if slot:
                slots[slot]=inputs.stem
                slot.write_bytes(inputs.read_bytes())
            hashes=[(int(n),h) for n,h in (row.split() for row in (work/"states").read_text().splitlines())]
            events=[f"checkpoint {name} tick {t} local {t}" for t,name in [(2,"first"),(4,"second")] if t<=ticks]
            return hashes[:ticks+1],events

        out=self.root/"failed"
        with patch.object(delivery,"build",build),patch.object(delivery,"shipped",shipped):
            with self.assertRaises(subprocess.CalledProcessError) as caught:
                release(self.game,out,cases="early,late",resume="all",jobs=2)
        self.assertIs(caught.exception,failures["early"])
        message=error(caught.exception)
        self.assertIn("case early, phase resume, resume anchor 2",message)
        self.assertIn("early resume failed",message)
        self.assertIn("exit status 19",message)
        self.assertCountEqual(slots.values(),["early","late"])
        self.assertTrue(all(not path.parent.exists() for path in slots))
        self.assertFalse(out.exists())

    def test_invalid_worker_counts_are_rejected_before_delivery(self):
        out=self.root/"not created"
        for action in (release,delivery.verify,verify_source):
            for jobs in (0,5,True,1.5,"2"):
                with self.subTest(action=action.__name__,jobs=jobs),self.assertRaisesRegex(ValueError,"jobs"):
                    action(self.game,out,jobs=jobs)
        for action in ("release","verify-build","verify-source"):
            result=subprocess.run([ROOT/"auteur",action,self.game.root,out,"--jobs","5"],
                                  capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,2,result.stderr)
            self.assertIn("jobs",result.stderr)
        self.assertFalse(out.exists())
