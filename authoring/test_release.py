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
from .release import pack, release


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
