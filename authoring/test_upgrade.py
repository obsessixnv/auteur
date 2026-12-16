"""An existing checkpoint follows a verified prefix, including from a native build."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import upgrade
from .checkpoint import run_slot
from .delivery import build
from .project import ROOT, Project, create, inventory, read, save


class SaveTransfer(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        self.game=self.root/"project"
        self.copy=self.root/"new player"
        create(self.game,"switchback")
        self.project=Project(self.game)
        self.rules=self.game/"rules/post.ts"
        save(self.project,"start")
        self.slot=self.game/".auteur/progress.save"
        take=self.game/"takes/win.log"
        self.expected=run_slot(self.project,self.root,"prefix",248,take,self.slot)
        self.raw=self.slot.read_bytes()

    def cli(self,*args,code=0):
        proc=subprocess.run([ROOT/"auteur","upgrade-save",self.game,self.slot,*args],
                            capture_output=True,text=True,timeout=100)
        self.assertEqual(proc.returncode,code,proc.stderr+proc.stdout[:450])
        if code!=2:
            return json.loads(proc.stdout)
        return proc.stderr

    def change_later_score(self):
        old=self.rules.read_text()
        new=old.replace("mail * 100","mail * 105")
        self.assertNotEqual(old,new)
        self.rules.write_text(new)

    def test_follow_a_real_save(self):
        self.change_later_score()
        files=inventory(self.game)
        args=["--baseline","start"]
        preview=self.cli(*args)
        self.assertTrue(preview["passed"])
        self.assertNotEqual(preview["previous_save"],preview["save"])
        self.assertIsNone(preview["first"])
        self.assertEqual(preview["states"],249)
        self.assertFalse(self.copy.exists())
        report=self.cli(*args,"--previous-engine",self.project.engine,"--out",self.copy)
        self.assertEqual(preview,report)
        restored=Project(self.copy)
        self.assertEqual(inventory(self.copy),files)
        self.assertEqual(read(self.copy/".auteur/upgrade.json"),report)
        upgraded=self.copy/".auteur/progress.save"
        self.assertNotEqual(upgraded.read_bytes(),self.raw)
        empty=self.root/"empty.log"
        empty.write_bytes(b"")
        self.assertEqual(run_slot(restored,self.root,"resume",0,empty,upgraded),self.expected[-1:])
        self.assertEqual(self.slot.read_bytes(),self.raw)
        self.assertEqual(inventory(self.game),files)
        self.assertIn("new directory",self.cli(*args,"--out",self.copy,code=2))

    def test_package_from_another_directory_and_changed_prefix(self):
        build(self.project,self.root/"build","320x180",capture_output=True,timeout=80)
        runner=next(p for p in (self.root/"build").glob("*/game*") if p.is_file())
        args=["--from-build",runner,"--out",self.copy]
        self.change_later_score()
        good=self.cli(*args)
        self.assertTrue(good["passed"])
        self.assertIn("binary",good["original"])
        self.assertFalse((runner.parent/"progress.save").exists())
        self.rules.write_text(self.rules.read_text().replace("bells++;","bells+=2;"))
        dest=self.root/"invalid"
        changed=self.cli(*args[:-1],dest,code=1)
        self.assertLess(changed["first"]["picture"],248)
        self.assertFalse(changed["passed"])
        self.assertFalse(changed["same_checkpoint"])
        self.assertFalse(dest.exists())
        self.assertEqual(self.raw,self.slot.read_bytes())

    def test_event_change_with_matching_endpoint(self):
        graph=self.game/"game.levels"
        graph.write_text(graph.read_text().replace("checkpoint pines stamped\n",""))
        report=self.cli("--baseline","start","--out",self.copy,code=1)
        self.assertFalse(report["passed"])
        self.assertIn("checkpoint",report["event_difference"]["expected"])
        self.assertFalse(self.copy.exists())

    def test_refuse_tampering_and_unsafe_destinations(self):
        args=["--baseline","start","--out",self.copy]
        self.slot.write_bytes(self.raw.replace(b"state ",b"state 0"))
        self.assertIn("exact save",self.cli(*args,code=2))
        self.slot.write_bytes(self.raw.replace(b"tick 248",b"tick 99999"))
        self.assertIn("36,000",self.cli(*args,code=2))
        self.slot.write_bytes(self.raw[:-2])
        self.assertIn("complete",self.cli(*args,code=2))
        self.slot.write_bytes(self.raw)
        with self.assertRaisesRegex(ValueError,"regular"):
            upgrade.read_slot(self.game)
        self.assertIn("new directory",self.cli(*args[:-1],self.game/"nested",code=2))
        wrong=self.root/"wrong"
        shutil.copyfile(self.game/"game.levels",wrong)
        self.assertIn("Engine mismatch",self.cli(*args,"--previous-engine",wrong,code=2))
        self.assertFalse(self.copy.exists())

    def test_live_save_change_cannot_publish(self):
        normal=upgrade.verify_load
        def intervening_player(*args):
            normal(*args)
            if args[-1]=="current-load":
                self.slot.write_bytes(self.raw+b"changed")
        with patch.object(upgrade,"verify_load",intervening_player):
            with self.assertRaisesRegex(ValueError,"changed|complete"):
                upgrade.upgrade(self.project,self.slot,baseline="start",out=self.copy)
        self.assertFalse(self.copy.exists())
        self.assertEqual(self.slot.read_bytes(),self.raw+b"changed")
