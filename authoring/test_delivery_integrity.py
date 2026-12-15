"""Verify the trusted inputs stay intact while campaign checks are running."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import delivery
from .project import Project, create, inventory
from .release import pack


class DeliveryIntegrity(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        create(self.root/"source","empty")

    def reject_change(self,side,change):
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            folder=Path(temp)
            engine=folder/"engine"
            engine.write_bytes(b"engine")
            runner=folder/"package/game"
            (runner.parent/"data/world").mkdir(parents=True)
            (runner.parent/"data/world/scene.world").write_bytes(b"world")
            runner.write_bytes(b"runner")
            project=Project(self.root/"source",engine=engine)
            def modify(game,binary,case,work,resume):
                target={"original":runner,"relocated":binary,"engine":engine}[side]
                change(target)
                return dict(case=case,passed=True)
            with patch.object(delivery,"test_case",side_effect=modify) as check:
                with self.assertRaises(ValueError):
                    delivery.verify(project,runner,jobs=2)
                check.assert_called_once()

    def test_change_during_verification(self):
        def replace(path):
            path.write_bytes(b"changed")
        def add_review(runner):
            # Editable projects omit review/. Every file under package data counts.
            folder=runner.parent/"data/review"
            folder.mkdir()
            (folder/"revision.txt").write_text("extra package file")
        self.reject_change("engine",replace)
        for side in ("original","relocated"):
            for change in (replace,add_review):
                with self.subTest(side=side,change=change.__name__):
                    self.reject_change(side,change)

    def test_same_bytes_behind_a_link_are_rejected(self):
        for side in ("original","relocated"):
            for name in ("game","data","data/review","data/world/scene.world"):
                with self.subTest(side=side,path=name):
                    def link(runner):
                        path=runner.parent/name
                        if name=="data/review":
                            path.mkdir()
                        saved=runner.parent.parent/"moved"
                        directory=path.is_dir()
                        path.rename(saved)
                        try:
                            path.symlink_to(saved,target_is_directory=directory)
                        except (OSError,NotImplementedError):
                            self.skipTest("Symbolic links unavailable")
                    self.reject_change(side,link)

    def test_nonportable_zip_paths_fail_before_writing(self):
        # Some hosts cannot even create these names. Test the input inventory.
        archive=self.root/"source.zip"
        for names in (("PLAY.md","play.md"),("Art/light.png","art/dark.png"),
                      ("audio/café.wav","audio/cafe\u0301.wav"),("docs/.draft/note",),
                      ("audio","Audio/bell.wav"),("Audio/bell.wav","audio"),
                      ("AUX.txt",),("props/CoM1.gltf",),("docs/Lpt9/file",),("com².txt",),
                      ("scripts/con .ts",),("a./file",),("game ",),("why?.md",)):
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    pack(self.root/"source",dict.fromkeys(names,"0"*64),archive,self.root/"extracted")
                self.assertFalse(archive.exists())

    def test_portable_names_can_share_a_directory(self):
        root=self.root/"source"
        (root/"art").mkdir()
        for name in ("auxiliary.txt","com10.txt","portrait.txt"):
            (root/"art"/name).write_text(name)
        files=inventory(root)
        pack(root,files,self.root/"source.zip",self.root/"extracted")
        self.assertEqual(inventory(self.root/"extracted"),files)
