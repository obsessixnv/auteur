"""A player guide travels with the native release, outside the editable project."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from . import delivery
from .project import ROOT, Project, create, digest, inventory, read
from .release import release
from .trace import fingerprint


def fixture_build(game,out,*args,**kwargs):
    """Keep the real ZIP paths without repeatedly packaging the engine binary."""
    (out/"windows").mkdir(parents=True)
    (out/"windows/game.exe").write_bytes(b"fixture")


class PlayerGuide(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        create(self.root/"small game","empty")
        self.project=Project(self.root/"small game")
        self.guide=self.root/"private draft.md"
        self.out=self.root/"for players"

    def test_cli_preserves_exact_bytes_at_limit(self):
        header="# Café\r\n\r\nPress → to move.  \r\n".encode("utf-8-sig")
        data=header+b"x"*(65536-len(header))
        self.guide.write_bytes(data)
        before=inventory(self.project.root)
        command=[ROOT/"auteur","release",self.project.root,self.out,"--guide",self.guide,"--cases","smoke"]
        report=json.loads(subprocess.check_output(command,text=True,timeout=120))
        self.assertTrue(report["passed"])
        self.assertEqual(report,read(self.out/"report.json"))
        self.assertEqual(report["guide_sha256"],hashlib.sha256(data).hexdigest())
        self.assertEqual(inventory(self.project.root),before)
        with zipfile.ZipFile(self.out/"source.zip") as source:
            self.assertEqual(set(source.namelist()),{"source/"+n for n in before})
        platform=report["platform"]
        with zipfile.ZipFile(self.out/(platform+".zip")) as native:
            self.assertEqual(native.read(platform+"/PLAYER.md"),data)
            readme=native.read(platform+"/README.md").decode()
            self.assertRegex(readme,r"\[[^\]]+\]\((?:\./)?PLAYER\.md\)")
            self.assertNotIn(self.guide.name,readme)

    def test_optional_one_byte_guide_does_not_change_source_zip(self):
        self.guide.write_bytes(b"X")
        plain=self.root/"plain"
        def verify(project,*args,**kwargs):
            return dict(passed=True,source=fingerprint(inventory(project.root)))
        with patch.object(delivery,"build",fixture_build),patch.object(delivery,"verify",verify):
            old=release(self.project,plain)
            new=release(self.project,self.out,guide=self.guide)
        self.assertNotIn("guide_sha256",old)
        self.assertEqual(new["guide_sha256"],digest(self.guide))
        self.assertEqual(digest(plain/"source.zip"),digest(self.out/"source.zip"))
        with zipfile.ZipFile(plain/"windows.zip") as native:
            self.assertNotIn("windows/PLAYER.md",native.namelist())
            self.assertNotIn(b"PLAYER.md",native.read("windows/README.md"))
        with zipfile.ZipFile(self.out/"windows.zip") as native:
            self.assertEqual(native.read("windows/PLAYER.md"),b"X")

    def test_change_during_verification_leaves_no_release(self):
        self.guide.write_bytes(b"Hold W")
        def edit(project,runner,*args,**kwargs):
            self.assertEqual((runner.parent/"PLAYER.md").read_bytes(),b"Hold W")
            self.guide.write_bytes(b"Hold S")
            return dict(passed=True,source=fingerprint(inventory(project.root)))
        with patch.object(delivery,"build",fixture_build),patch.object(delivery,"verify",edit):
            with self.assertRaisesRegex(ValueError,"guide changed"):
                release(self.project,self.out,guide=self.guide)
        self.assertFalse(self.out.exists())

    def reject(self,guide):
        with patch.object(delivery,"build",side_effect=AssertionError("built before guide validation")):
            with self.assertRaises(ValueError):
                release(self.project,self.out,guide=guide)
        self.assertFalse(self.out.exists())

    def test_reject_invalid_guide_before_build(self):
        self.reject(self.guide)
        self.reject(self.root)
        for data in (b"", " \t\r\n\u2003".encode("utf-8-sig"), b"Play\x00", b"# Guide\n\xff",
                     "é".encode()*32768+b"!"):
            with self.subTest(length=len(data)):
                self.guide.write_bytes(data)
                self.reject(self.guide)

    def test_reject_symlink_before_build(self):
        real=self.root/"real.md"
        real.write_bytes(b"Read me")
        try:
            self.guide.symlink_to(real)
        except OSError as exc:
            self.skipTest(str(exc))
        self.reject(self.guide)
