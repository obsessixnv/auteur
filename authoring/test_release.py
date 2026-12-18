"""Release qualification through both the CLI and an in-flight source edit."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from . import delivery
from .project import ROOT, Project, create, digest, inventory, read, write_json
from .release import pack, release, verify_source


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"small game"
        self.out = self.root.parent/"release 1"
        create(self.root,"empty")

    def test_zip_ignores_checkout_timestamps(self):
        files = inventory(self.root)
        def snapshot(key):
            folder = self.root.parent/key
            folder.mkdir()
            return pack(self.root,files,folder/"source.zip",folder/"source")
        first = snapshot("first")
        (self.root/"game").chmod(0o644)
        os.utime(self.root/"PLAY.md",(0,0))
        self.assertEqual(snapshot("second"),first)
        self.assertTrue((self.root.parent/"second/source/game").stat().st_mode & 0o111)
        self.assertFalse((self.root/"game").stat().st_mode & 0o111)
        (self.root/"PLAY.md").write_text("Changed")
        with self.assertRaisesRegex(ValueError,"changed"):
            snapshot("third")

    def test_real_archives(self):
        manifest = read(self.root/"auteur.json")
        manifest["cases"]["other"] = manifest["cases"]["smoke"]
        write_json(self.root/"auteur.json",manifest)
        for directory in (".auteur","review",".git","node_modules"):
            file = self.root/directory/"local"
            file.parent.mkdir(exist_ok=True)
            file.write_text("private")
        before = inventory(self.root)
        command = [ROOT/"auteur","release",self.root,self.out,"--cases","smoke","--size","640x360"]
        proc = subprocess.run(command,capture_output=True,text=True,timeout=120)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(read(self.out/"report.json"),report)
        self.assertEqual(inventory(self.root),before)
        self.assertTrue(report["passed"])
        self.assertEqual(report["reports"][0]["states"],61)
        self.assertEqual(report["untested"],["other"])
        sums = {k:v for v,k in (row.split() for row in (self.out/"SHA256SUMS").read_text().splitlines())}
        self.assertEqual(sums,{key:digest(self.out/key) for key in [*report["archives"],"report.json"]})
        for key,proof in report["archives"].items():
            self.assertEqual(proof["sha256"],sums[key])
            with zipfile.ZipFile(self.out/key) as z:
                self.assertIsNone(z.testzip())
                if key=="source.zip":
                    self.assertEqual(set(z.namelist()),{"source/"+n for n in before})
                    self.assertTrue(z.getinfo("source/game").external_attr >> 16 & 0o111)
                else:
                    self.assertIn(report["platform"]+"/README.md",z.namelist())
                    self.assertFalse(any(n.endswith("progress.save") for n in z.namelist()))
        with self.assertRaisesRegex(ValueError,"new folder"):
            release(Project(self.root),self.out)
        self.assertEqual(read(self.out/"report.json"),report)

    def test_physics_evidence_in_source_receipt(self):
        manifest = read(self.root/"auteur.json")
        manifest["cases"]["smoke"]["physics"] = {"speed": 20}
        write_json(self.root/"auteur.json",manifest)
        scene = self.root/"scene.world"
        scene.write_text("2.body dynamic\n2.shape ball .2\n2.position 0 2 0\n" + scene.read_text())
        game = Project(self.root)
        report = release(game,self.out)
        row = report["reports"][0]["physics"]["speed"]
        self.assertTrue(row["passed"])
        self.assertEqual(row["samples"],61)
        path = self.out/"report.json"
        self.assertTrue(verify_source(game,path)["passed"])
        row["samples"] -= 1
        altered = self.out/"altered.json"
        write_json(altered,report)
        checked = verify_source(game,altered)
        self.assertFalse(checked["passed"])
        self.assertEqual(checked["reports"][0]["differences"],["physics"])

    def test_verify_source(self):
        manifest=read(self.root/"auteur.json")
        manifest["cases"]["other"]=manifest["cases"]["smoke"]
        write_json(self.root/"auteur.json",manifest)
        # A recipient uses the trusted CLI, even when the archive has a custom launcher.
        (self.root/"game").write_text("#!/bin/sh\nexit 99\n")
        report=release(Project(self.root),self.out,cases="smoke")
        receipt=self.out/"report.json"
        with zipfile.ZipFile(self.out/"source.zip") as z:
            z.extractall(self.out)
        source=self.out/"source"
        game=Project(source)
        cmd=[ROOT/"auteur","verify-source",source,receipt]
        checked=json.loads(subprocess.check_output(cmd,text=True,timeout=60))
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["receipt"],digest(receipt))
        self.assertEqual(checked["untested"],["other"])
        self.assertEqual(checked["missing_hashes"],[])
        self.assertEqual(checked["reports"][0]["states_sha256"],report["reports"][0]["states_sha256"])
        self.assertFalse((source/".auteur").exists())
        with patch.object(delivery.evidence,"replay",side_effect=AssertionError("unexpected replay")):
            with self.assertRaisesRegex(ValueError,"only cases"):
                verify_source(game,receipt,"*")
            other=self.out/"fake-engine"
            other.write_bytes(b"engine")
            with self.assertRaisesRegex(ValueError,"Engine mismatch"):
                verify_source(Project(source,engine=other),receipt)
            write_json(receipt,dict(report,reports=report["reports"]*2))
            with self.assertRaisesRegex(ValueError,"duplicate"):
                verify_source(game,receipt)
            write_json(receipt,report)
            path=source/"PLAY.md"
            original=path.read_bytes()
            path.write_bytes(original+b" ")
            with self.assertRaisesRegex(ValueError,"Editable files"):
                verify_source(game,receipt)
            path.write_bytes(original)
        row=report["reports"][0]
        row.update(states_sha256="0"*64,result="won",score=7,required=[{}])
        write_json(receipt,report)
        proc=subprocess.run([*cmd,"--cases","sm*"],capture_output=True,text=True,timeout=60)
        self.assertEqual(proc.returncode,1,proc.stderr)
        self.assertCountEqual(json.loads(proc.stdout)["reports"][0]["differences"],
                              ["states_sha256","result","score","required"])
        del row["states_sha256"]
        write_json(receipt,report)
        legacy=verify_source(game,receipt)
        self.assertFalse(legacy["passed"])
        self.assertEqual(legacy["missing_hashes"],["smoke"])

    def runner_fixture(self):
        runner = self.root.parent/"game"
        runner.write_bytes(b"fixture")
        (runner.parent/"data").mkdir()
        return runner

    def test_source_error_keeps_evidence(self):
        (self.root/"rules/main.ts").write_text(
            'rule("main",w=>{if(w.tick===4)throw new Error("release probe");});\n')
        proc = subprocess.run([ROOT/"auteur","verify-build",self.root,self.runner_fixture()],
                              capture_output=True,text=True,timeout=120)
        self.assertEqual(proc.returncode,2,proc.stderr)
        self.assertIn("case smoke, phase source",proc.stderr)
        self.assertIn("last observed source picture 4 (stage scene, local 4)",proc.stderr)
        self.assertIn("exit status 1",proc.stderr)
        self.assertIn('rule "main": release probe',proc.stderr)
        self.assertFalse((self.root/".auteur").exists())

    def test_runner_launch_error(self):
        from .cli import error
        runner = self.runner_fixture()
        with self.assertRaises(OSError) as caught:
            delivery.verify(Project(self.root),runner)
        text = error(caught.exception)
        self.assertIn("case smoke, phase full",text)
        self.assertIn(str(caught.exception),text)
        self.assertNotIn("source picture",text)

    def test_verification_subprocess_context(self):
        from .cli import error
        runner = self.runner_fixture()
        game = Project(self.root)
        folders = []

        def replay(project,case,work,*,for_delivery=False):
            self.assertTrue(for_delivery)
            folders.append(work)
            (work/"trace").write_text("tick\tlevel\tlocal\tevent\traw\tvalues\tsounds\n"
                "0\tscene\t0\t\t0 0 0\t\t\n1\tscene\t1\tcheckpoint save\t0 0 0\t\t\n"
                "2\tscene\t2\t\t0 0 0\t\t\n"+("3\tscene\t" if phase=="source" else
                "".join(f"{n}\tscene\t{n}\t\t0 0 0\t\t\n" for n in range(3,61))))
            if phase=="source":
                raise failure
            (work/"states").write_text("".join(f"{n} hash\n" for n in range(61)))
            return dict(passed=True,result="unfinished",score=None,events=["checkpoint save tick 1 local 1"]),["hash"]*61,None

        def shipped(binary,work,ticks,inputs,label,slot=None):
            if label==phase:
                raise failure
            if slot:
                slot.write_bytes(b"save")
            return [(t,"hash") for t in range(ticks+1)],["checkpoint save tick 1 local 1"]

        with patch.object(delivery.evidence,"replay",replay), patch.object(delivery,"shipped",shipped):
            for phase in ("source","full","prefix","resume"):
                for failure in (subprocess.CalledProcessError(19,["game"],stderr="native message\n"),
                                subprocess.TimeoutExpired(["game"],300,stderr=b"native message\n")):
                    with self.subTest(phase=phase,failure=type(failure)):
                        stderr = failure.stderr
                        with self.assertRaises(type(failure)) as caught:
                            delivery.verify(game,runner,resume=True)
                        self.assertIs(caught.exception,failure)
                        self.assertEqual(failure.stderr,stderr)
                        text = error(failure)
                        self.assertIn(f"case smoke, phase {phase}",text)
                        self.assertIn("native message\n",text)
                        self.assertIn("exit status 19" if isinstance(stderr,str) else "timed out after 300",text)
                        self.assertEqual("resume anchor 1" in text,phase in ("prefix","resume"))
                        self.assertEqual("last observed source picture 2" in text,phase=="source")
                        self.assertFalse(folders[-1].exists())

    def test_restart_chain_requires_complete_matching_evidence(self):
        from io import StringIO
        def trace(n,stops):
            rows = ["tick\tlevel\tlocal\tevent\traw\tvalues\tsounds\n"]
            for t in range(n+1):
                event = "checkpoint saved" if t in stops else ""
                rows.append(f"{t}\tscene\t{t}\t{event}\t2:grab 1:up=120\t\t\n")
            return StringIO("".join(rows))
        events = [f"checkpoint saved tick {t} local {t}" for t in (1,3,4)]
        def split(stream):
            return list(delivery.continuations(stream,4,True,self.root,events))
        with self.assertRaisesRegex(ValueError,"Incomplete campaign trace"):
            split(trace(2,[1]))
        with self.assertRaisesRegex(ValueError,"save events disagree"):
            split(trace(4,[1,4]))
        with self.assertRaisesRegex(ValueError,"32 restarts"):
            list(delivery.continuations(trace(34,range(1,34)),34,True,self.root,[]))
        chain = split(trace(4,[1,3,4]))
        self.assertEqual([(a,b) for a,_,b,_ in chain],[(1,3),(3,4)])
        for _,_,_,path in chain:
            self.assertCountEqual(path.read_text().splitlines(),["0 1 +up=120","0 2 +grab=1"])

    def test_unreliable_trace_does_not_guess_a_picture(self):
        trace = self.root.parent/"trace"
        for row in (None,b"4\tscene\t3",b"4\tunknown\t3\n",b"4\tscene\t9\n",
                    b"4\t\xff\t3\n",b"4\tscene\t3\n"+b"x"*(1<<20)):
            if row is not None:
                trace.write_bytes(b"tick\tlevel\tlocal\n"+row)
            self.assertEqual(delivery._last_picture(trace,{"scene"},60),"")

    def test_failed_checks_leave_no_output(self):
        manifest = read(self.root/"auteur.json")
        manifest["cases"]["smoke"]["expect"] = "won"
        write_json(self.root/"auteur.json",manifest)
        report = release(Project(self.root),self.out)
        self.assertFalse(report["passed"])
        self.assertFalse(report["reports"][0]["source_passed"])
        self.assertFalse(self.out.exists())

    def test_edit_during_verification(self):
        verify = delivery.verify
        def edit(*args):
            (self.root/"PLAY.md").write_text("Edited while running")
            return verify(*args)
        with patch.object(delivery,"verify",edit), self.assertRaisesRegex(ValueError,"changed"):
            release(Project(self.root),self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual((self.root/"PLAY.md").read_text(),"Edited while running")

    def test_failed_inventory_scan(self):
        missing = self.root/"rules"
        scan = os.scandir
        def unreadable(path):
            if Path(path)==missing:
                raise PermissionError("Unable to read game rules")
            return scan(path)
        with patch.object(os,"scandir",unreadable), self.assertRaises(PermissionError):
            release(Project(self.root),self.out)
        self.assertFalse(self.out.exists())

    def test_invalid_export(self):
        game = Project(self.root)
        with self.assertRaisesRegex(ValueError,"outside"):
            release(game,self.root/"out")
        with self.assertRaisesRegex(ValueError,"No cases"):
            release(game,self.out,cases="missing")
        launcher = self.root/"game"
        launcher.write_text("custom")
        launcher.chmod(0o644)
        with self.assertRaisesRegex(ValueError,"custom game launcher"):
            release(game,self.out)
        (self.root/".env").write_text("local")
        with self.assertRaisesRegex(ValueError,"hidden"):
            release(game,self.out)
        self.assertFalse(self.out.exists())
