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

    def test_delivery_projection_matches_all_columns_and_reasserts_held_input(self):
        test = self.game.cases["early"]
        test.update(outcomes=["first"],measure=["first","count","second"],expect="first")
        self.assertEqual(delivery.evidence.report_fields(test),"first,count,second")
        actual = []
        for key,short in [("full",False),("selected",True)]:
            path = self.root/key
            path.mkdir()
            report,states,cues = delivery.evidence.replay(self.game,"early",path,for_delivery=short)
            report.pop("seconds")
            with (path/"trace").open() as stream:
                self.assertEqual("bodies" in stream.readline().split("\t"),not short)
                stops = list(delivery.continuations(stream,8,True,path,delivery.save_events(report["events"])))
            actual.append((report,states,cues,[(a,b,c,p.read_bytes()) for a,b,c,p in stops]))
        self.assertEqual(*actual)
        report,_,_,stops = actual[0]
        self.assertTrue(report["passed"],report)
        self.assertEqual(report["peaks"]["count"],6)
        self.assertEqual([start for start,*_ in stops],[2,4])
        self.assertTrue(all(log.startswith(b"0 1 +grab") for *_,log in stops))

    def test_only_simple_replays_project_fields(self):
        self.assertEqual(delivery.evidence.report_fields({}),"-")
        self.assertIsNone(delivery.evidence.report_fields({"measure":["x"+str(i) for i in range(25)]}))
        self.assertIsNone(delivery.evidence.report_fields({"outcomes":["bad,name"]}))
        path=self.root/"motion"
        path.mkdir()
        delivery.evidence.replay(self.game,"early",path,for_delivery=True,motion_trace=True)
        with (path/"trace").open() as stream:
            self.assertIn("physics",stream.readline().strip().split("\t"))

    def test_projections_fall_back_only_on_a_known_unsupported_option(self):
        for i,message in enumerate(("eng: unknown option --watch",
                                    "eng: --watch cannot be combined with --details or --physics",
                                    "eng: wrong input")):
            path = self.root/f"pinned{i}"
            path.mkdir()
            native = self.game.run
            def reject(action,args,*rest,**kw):
                if "--watch" in args:
                    raise subprocess.CalledProcessError(1, args, stderr=message+"\n")
                return native(action,args,*rest,**kw)
            with patch.object(self.game,"run",side_effect=reject) as run:
                if i==2:
                    with self.assertRaises(subprocess.CalledProcessError):
                        delivery.evidence.replay(self.game,"early",path,for_delivery=True)
                    self.assertEqual(run.call_count,1)
                else:
                    report,_,_=delivery.evidence.replay(self.game,"early",path,for_delivery=True)
                    self.assertTrue(report["passed"])
                    self.assertEqual(run.call_count,2)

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

    def add_short(self):
        manifest=read(self.game.root/"auteur.json")
        # A checkpoint on the final picture has no next step to resume.
        manifest["cases"]["short"]=dict(manifest["cases"]["early"],ticks=2)
        manifest["cases"]["stage"]=dict(manifest["cases"]["early"],stage="scene")
        write_json(self.game.root/"auteur.json",manifest)
        self.game=Project(self.game.root)

    def test_select_restarts_without_dropping_short_campaigns(self):
        self.add_short()
        out=self.root/"handoff"
        report=self.cli("release",self.game.root,out,"--jobs","2","--resume-all","--resume-cases","late,early")
        receipt=out/"report.json"
        self.assertEqual(read(receipt),report)
        self.assertTrue(report["passed"],report)
        self.assertEqual(report["untested"],["stage"])
        self.assertEqual(report["resume_plan"],dict(mode="all",cases=["early","late"]))
        self.assertEqual([r["case"] for r in report["reports"]],["early","late","short"])
        early,late,short=report["reports"]
        for row in (early,late):
            self.assertEqual([s["picture"] for s in row["resume"]["chain"]],[2,4])
        self.assertIsNone(short["resume"])
        self.assertTrue(short["passed"])
        self.assertEqual(short["states"],3)
        self.assertTrue(verify_source(self.game,receipt)["passed"])

        platform=report["platform"]
        with zipfile.ZipFile(out/(platform+".zip")) as package:
            package.extractall(self.root)
        runner=self.root/platform/("game.exe" if platform=="windows" else "game")
        runner.chmod(0o755)
        checked=self.cli("verify-build",self.game.root,runner,"--cases","short,l*,early",
                         "--resume","--resume-cases","early")
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["resume_plan"],dict(mode="first",cases=["early"]))
        self.assertEqual(checked["reports"][:2],[short,dict(late,resume=None)])
        resumed=checked["reports"][2]["resume"]
        self.assertEqual(resumed["picture"],2)
        self.assertNotIn("chain",resumed)

        for scope in (None,"short"):
            with self.subTest(scope=scope),self.assertRaisesRegex(ValueError,"short never reached"):
                delivery.verify(self.game,runner,"short,late",True,resume_cases=scope)

        # A successful receipt cannot claim restarts that are missing, even
        # when verify-source is asked to replay only a different recording.
        save=early["resume"]
        first,second=save["chain"]
        for invalid in (None,dict(save,chain=[]),dict(save,chain=[{}]),dict(save,states=0),
                        dict(save,chain=[dict(first,picture=2.0),second]),
                        dict(save,chain=[first,dict(second,event="")])):
            write_json(receipt,dict(report,reports=[dict(early,resume=invalid),late,short]))
            with self.assertRaisesRegex(ValueError,"resume"):
                verify_source(self.game,receipt,cases="short")

        write_json(receipt,dict(report,reports=[early,late,dict(short,event_difference={"phase":"full"})]))
        with self.assertRaisesRegex(ValueError,"full replay evidence"):
            verify_source(self.game,receipt,cases="early")

        # No restart for the short case, but losing its final save event
        # must still fail the full replay even if every state matches.
        shipped=delivery.shipped
        def lose_event(binary,work,ticks,inputs,label,slot=None):
            states,events=shipped(binary,work,ticks,inputs,label,slot)
            return states,[] if work.name=="case-short" else events
        with patch.object(delivery,"shipped",lose_event):
            bad=delivery.verify(self.game,runner,"short,late",True,resume_cases="late")
        self.assertFalse(bad["passed"])
        self.assertIsNone(bad["reports"][0]["first"])
        self.assertEqual(bad["reports"][0]["event_difference"]["phase"],"full")
        self.assertTrue(bad["reports"][1]["passed"])

    def test_invalid_resume_names_stop_before_build_or_replay(self):
        self.add_short()
        out=self.root/"not created"
        with patch.object(delivery,"build",side_effect=AssertionError("unexpected build")), \
             patch.object(delivery,"relocated_game",side_effect=AssertionError("unexpected replay")):
            for action in (release,delivery.verify):
                for resume,scope in [(False,"late"),(True,""),(True,"early,"),(True,"early,early"),
                                     ("all","missing"),("all","stage"),(True,"short"),(True,"e*")]:
                    with self.subTest(action=action.__name__,scope=scope),self.assertRaisesRegex(ValueError,"resume-cases"):
                        action(self.game,out,cases="early,late",resume=resume,resume_cases=scope)
        self.assertFalse(out.exists())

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
